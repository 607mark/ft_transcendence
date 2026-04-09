import asyncio
from unittest import IsolatedAsyncioTestCase
from unittest.mock import AsyncMock, patch

from channels.routing import URLRouter
from channels.testing import WebsocketCommunicator
from django.contrib.auth import get_user_model
from django.test import SimpleTestCase, TestCase

from apps.game.engine.engine import SERVE_DELAY
from apps.game.engine.physics import CANVAS_WIDTH
from apps.game.engine import GameEngine
from apps.game.routing import websocket_urlpatterns
from apps.game.consumers import (
	DuplicateConnectionError,
	GameRoom,
	InvalidResumeError,
	PlayerSession,
	ROOMS,
	validate_resume_payload,
)
from apps.game.models import Match, MatchParticipant, UserStats
from apps.game.services import create_active_match, finalize_match_result


class GameEngineTests(SimpleTestCase):
	def test_initial_engine_state_is_playing(self) -> None:
		engine = GameEngine()
		state = engine.get_state()

		self.assertEqual(state["status"], "playing")
		self.assertEqual(state["score"], [0, 0])
		self.assertIsNone(state["winner"])
		self.assertEqual(len(state["paddles"]), 2)

	def test_left_paddle_collision_reverses_ball_direction(self) -> None:
		engine = GameEngine()
		engine.ball.x = engine.paddle1.x + engine.paddle1.width + engine.ball.radius - 1
		engine.ball.y = engine.paddle1.y + engine.paddle1.height / 2
		engine.ball.vx = -300
		engine.ball.vy = 0

		engine.update(1 / 60, {"p1": "stop", "p2": "stop"})

		self.assertGreater(engine.ball.vx, 0)
		self.assertEqual(engine.status, "playing")

	def test_scoring_updates_status_and_winner(self) -> None:
		engine = GameEngine()
		engine.score = [10, 0]
		engine.ball.x = CANVAS_WIDTH + engine.ball.radius + 1
		engine.ball.vx = 300
		engine.ball.vy = 0

		engine.update(1 / 60, {"p1": "stop", "p2": "stop"})

		self.assertEqual(engine.score, [11, 0])
		self.assertEqual(engine.status, "finished")
		self.assertEqual(engine.winner, 1)

	def test_non_final_score_enters_scored_then_serves_again(self) -> None:
		engine = GameEngine()
		engine.ball.x = CANVAS_WIDTH + engine.ball.radius + 1
		engine.ball.vx = 300
		engine.ball.vy = 0

		engine.update(1 / 60, {"p1": "stop", "p2": "stop"})

		self.assertEqual(engine.score, [1, 0])
		self.assertEqual(engine.status, "scored")
		self.assertEqual(engine.ball.vx, 0)
		self.assertEqual(engine.ball.vy, 0)

		engine.update(SERVE_DELAY, {"p1": "stop", "p2": "stop"})

		self.assertEqual(engine.status, "playing")
		self.assertNotEqual(engine.ball.vx, 0)

	def test_scored_state_uses_leftover_time_after_serve(self) -> None:
		engine = GameEngine()
		engine.ball.x = CANVAS_WIDTH + engine.ball.radius + 1
		engine.ball.vx = 300
		engine.ball.vy = 0

		engine.update(1 / 60, {"p1": "stop", "p2": "stop"})

		with patch("apps.game.engine.engine.random_serve_velocity", return_value=(100.0, 0.0)):
			engine.update(SERVE_DELAY + 0.2, {"p1": "stop", "p2": "stop"})

		self.assertEqual(engine.status, "playing")
		self.assertAlmostEqual(engine.ball.x, CANVAS_WIDTH / 2 + 20.0)
		self.assertAlmostEqual(engine.ball.y, 300.0)


class FakeConsumer:
	def __init__(self) -> None:
		self.messages: list[dict[str, object]] = []
		self.closed = False
		self.closed_by_replacement = False

	async def send_json(self, payload: dict[str, object]) -> None:
		self.messages.append(payload)

	async def close(self) -> None:
		self.closed = True


class GameRoomTests(IsolatedAsyncioTestCase):
	async def asyncSetUp(self) -> None:
		ROOMS.clear()

	async def asyncTearDown(self) -> None:
		for room in list(ROOMS.values()):
			room._cancel_all_disconnect_timeouts()
			await room.stop_loop()
		ROOMS.clear()

	async def test_leave_finishes_match_for_remaining_player(self) -> None:
		room = GameRoom("room-leave")
		room.start_loop = AsyncMock()
		ROOMS[room.room_id] = room

		player_one = FakeConsumer()
		player_two = FakeConsumer()

		await room.join(player_one, 1, None)
		await room.join(player_two, 2, None)
		room.engine.score = [3, 2]

		await room.remove_player(1, "leave")

		self.assertEqual(room.engine.status, "finished")
		self.assertEqual(room.engine.winner, 2)
		self.assertIn(
			{
				"type": "match_end",
				"winner": 2,
				"final_score": [3, 2],
				"reason": "left_match",
			},
			player_two.messages,
		)

	async def test_disconnect_timeout_finishes_match_for_remaining_player(self) -> None:
		room = GameRoom("room-timeout")
		room.start_loop = AsyncMock()
		ROOMS[room.room_id] = room

		player_one = FakeConsumer()
		player_two = FakeConsumer()

		await room.join(player_one, 1, None)
		await room.join(player_two, 2, None)
		room.engine.score = [4, 4]

		with patch("apps.game.consumers.DISCONNECT_GRACE_PERIOD", 0):
			await room.mark_disconnected(1, "socket_closed")
			await asyncio.sleep(0)
			await asyncio.sleep(0)

		self.assertEqual(room.engine.status, "finished")
		self.assertEqual(room.engine.winner, 2)
		self.assertIn(
			{
				"type": "match_end",
				"winner": 2,
				"final_score": [4, 4],
				"reason": "disconnect_timeout",
			},
			player_two.messages,
		)

	async def test_duplicate_connected_join_requires_resume(self) -> None:
		room = GameRoom("room-duplicate")
		room.start_loop = AsyncMock()

		first_consumer = FakeConsumer()
		second_consumer = FakeConsumer()

		await room.join(first_consumer, 1, None)

		with self.assertRaises(DuplicateConnectionError):
			await room.join(second_consumer, 1, None)

	async def test_resume_without_existing_session_is_rejected(self) -> None:
		room = GameRoom("room-no-session")
		room.start_loop = AsyncMock()

		with self.assertRaises(InvalidResumeError):
			await room.join(
				FakeConsumer(),
				1,
				{"last_tick": 10, "player_number": 1},
			)

	async def test_disconnected_player_must_resume(self) -> None:
		room = GameRoom("room-must-resume")
		room.start_loop = AsyncMock()

		player_one = FakeConsumer()
		await room.join(player_one, 1, None)
		await room.mark_disconnected(1, "socket_closed")

		with self.assertRaises(InvalidResumeError):
			await room.join(FakeConsumer(), 1, None)

	async def test_resume_replaces_existing_socket(self) -> None:
		room = GameRoom("room-resume")
		room.start_loop = AsyncMock()

		old_consumer = FakeConsumer()
		new_consumer = FakeConsumer()

		await room.join(old_consumer, 1, None)
		join_payload = await room.join(
			new_consumer,
			1,
			{"last_tick": 10, "player_number": 1},
		)

		self.assertTrue(old_consumer.closed)
		self.assertTrue(old_consumer.closed_by_replacement)
		self.assertTrue(join_payload["resumed"])
		self.assertIs(room.players[1].consumer, new_consumer)

	async def test_room_cleanup_when_empty(self) -> None:
		room = GameRoom("room-empty")
		room.start_loop = AsyncMock()
		ROOMS[room.room_id] = room

		player = FakeConsumer()
		await room.join(player, 1, None)

		await room.remove_player(1, "leave")

		self.assertNotIn(room.room_id, ROOMS)

	async def test_start_loop_creates_match_record_once(self) -> None:
		room = GameRoom("room-persist-start")
		room.players = {
			1: PlayerSession(user_id=1, player_number=1, consumer=FakeConsumer()),
			2: PlayerSession(user_id=2, player_number=2, consumer=FakeConsumer()),
		}

		with patch("apps.game.consumers.create_match_record", new=AsyncMock(return_value=123)) as create_match:
			await room.start_loop()
			self.assertEqual(room.current_match_id, 123)
			create_match.assert_awaited_once_with([(1, 1), (2, 2)])
			await room.stop_loop()

	async def test_finish_match_persists_result_when_match_record_exists(self) -> None:
		room = GameRoom("room-persist-finish")
		room.current_match_id = 321
		room.engine.score = [11, 7]

		with patch("apps.game.consumers.finalize_match_record", new=AsyncMock()) as finalize_match:
			await room._finish_match(1, "score")

		finalize_match.assert_awaited_once_with(321, [11, 7], 1)
		self.assertIsNone(room.current_match_id)

	async def test_finish_match_broadcasts_even_if_persistence_fails(self) -> None:
		room = GameRoom("room-persist-fail")
		room.current_match_id = 654
		room.engine.score = [11, 9]
		player_one = FakeConsumer()
		player_two = FakeConsumer()
		room.players = {
			1: PlayerSession(user_id=1, player_number=1, consumer=player_one),
			2: PlayerSession(user_id=2, player_number=2, consumer=player_two),
		}

		with (
			patch("apps.game.consumers.finalize_match_record", new=AsyncMock(side_effect=RuntimeError("db down"))),
			patch("apps.game.consumers.logger.exception"),
		):
			await room._finish_match(1, "score")

		self.assertIsNone(room.current_match_id)
		self.assertIn(
			{
				"type": "match_end",
				"winner": 1,
				"final_score": [11, 9],
				"reason": "score",
			},
			player_one.messages,
		)
		self.assertIn(
			{
				"type": "match_end",
				"winner": 1,
				"final_score": [11, 9],
				"reason": "score",
			},
			player_two.messages,
		)


class ResumePayloadValidationTests(SimpleTestCase):
	def test_validate_resume_payload_accepts_none(self) -> None:
		self.assertIsNone(validate_resume_payload(None))

	def test_validate_resume_payload_rejects_non_object(self) -> None:
		with self.assertRaises(InvalidResumeError):
			validate_resume_payload("resume")

	def test_validate_resume_payload_rejects_bad_player_number(self) -> None:
		with self.assertRaises(InvalidResumeError):
			validate_resume_payload({"player_number": 3})


class GameConsumerTests(IsolatedAsyncioTestCase):
	async def asyncTearDown(self) -> None:
		for room in list(ROOMS.values()):
			room._cancel_all_disconnect_timeouts()
			await room.stop_loop()
		ROOMS.clear()

	async def test_handshake_timeout_closes_idle_socket(self) -> None:
		with patch("apps.game.consumers.HANDSHAKE_TIMEOUT_SECONDS", 0.001):
			communicator = WebsocketCommunicator(URLRouter(websocket_urlpatterns), "/ws/game/timeout-room/")
			connected, _ = await communicator.connect()
			self.assertTrue(connected)

			response = await communicator.receive_json_from()
			self.assertEqual(response["code"], "HANDSHAKE_TIMEOUT")

			await communicator.wait()


class GamePersistenceServiceTests(TestCase):
	def setUp(self) -> None:
		self.user_model = get_user_model()
		self.player_one = self.user_model.objects.create_user(
			username="persist_p1",
			email="persist_p1@example.com",
			password="Passw0rd!123",
		)
		self.player_two = self.user_model.objects.create_user(
			username="persist_p2",
			email="persist_p2@example.com",
			password="Passw0rd!123",
		)

	def test_create_active_match_creates_match_and_participants(self) -> None:
		match_id = create_active_match([(1, self.player_one.id), (2, self.player_two.id)])

		match = Match.objects.get(id=match_id)
		participants = list(match.participants.order_by("team"))

		self.assertEqual(match.status, Match.STATUS_ACTIVE)
		self.assertIsNotNone(match.started_at)
		self.assertEqual(len(participants), 2)
		self.assertEqual(participants[0].user_id, self.player_one.id)
		self.assertEqual(participants[0].team, 1)
		self.assertEqual(participants[1].user_id, self.player_two.id)
		self.assertEqual(participants[1].team, 2)

	def test_create_active_match_rejects_invalid_slots(self) -> None:
		with self.assertRaises(ValueError):
			create_active_match([(1, self.player_one.id), (1, self.player_two.id)])

		with self.assertRaises(ValueError):
			create_active_match([(1, self.player_one.id), (2, self.player_one.id)])

	def test_finalize_match_result_updates_scores_winner_and_stats(self) -> None:
		match_id = create_active_match([(1, self.player_one.id), (2, self.player_two.id)])

		finalize_match_result(match_id, [11, 7], 1)

		match = Match.objects.get(id=match_id)
		participants = {
			participant.team: participant
			for participant in MatchParticipant.objects.filter(match=match)
		}
		player_one_stats = UserStats.objects.get(user=self.player_one)
		player_two_stats = UserStats.objects.get(user=self.player_two)

		self.assertEqual(match.status, Match.STATUS_FINISHED)
		self.assertIsNotNone(match.ended_at)
		self.assertEqual(match.winner_participant_id, participants[1].id)
		self.assertEqual(participants[1].score, 11)
		self.assertEqual(participants[1].result, MatchParticipant.RESULT_WIN)
		self.assertEqual(participants[2].score, 7)
		self.assertEqual(participants[2].result, MatchParticipant.RESULT_LOSS)
		self.assertEqual(player_one_stats.wins, 1)
		self.assertEqual(player_one_stats.losses, 0)
		self.assertIsNotNone(player_one_stats.last_match_at)
		self.assertEqual(player_two_stats.wins, 0)
		self.assertEqual(player_two_stats.losses, 1)

	def test_finalize_match_result_is_idempotent_for_finished_match(self) -> None:
		match_id = create_active_match([(1, self.player_one.id), (2, self.player_two.id)])

		finalize_match_result(match_id, [11, 7], 1)
		finalize_match_result(match_id, [11, 7], 1)

		player_one_stats = UserStats.objects.get(user=self.player_one)
		player_two_stats = UserStats.objects.get(user=self.player_two)

		self.assertEqual(player_one_stats.wins, 1)
		self.assertEqual(player_two_stats.losses, 1)
