import asyncio
from datetime import timedelta
from unittest import IsolatedAsyncioTestCase
from unittest.mock import AsyncMock, patch

from channels.routing import URLRouter
from channels.testing import WebsocketCommunicator
from django.contrib.auth import get_user_model
from django.test import SimpleTestCase, TestCase, override_settings
from django.utils import timezone
from rest_framework.authtoken.models import Token
from rest_framework.test import APIClient

from apps.game.engine.engine import SERVE_DELAY, START_DELAY
from apps.game.engine.physics import CANVAS_WIDTH
from apps.game.engine import GameEngine
from apps.game.routing import websocket_urlpatterns
from apps.game.consumers import (
	DuplicateConnectionError,
	GameRoom,
	InvalidResumeError,
	PlayerSession,
	validate_resume_payload,
)
from apps.game.models import GameSettings, Match, MatchParticipant, UserStats
from apps.game.registry import (
	FINISHED_ROOM_TTL_SECONDS,
	OPEN_ROOM_TTL_SECONDS,
	ROOM_REGISTRY,
	ROOM_STATE_FINISHED,
	ROOM_STATE_OPEN,
	RoomRegistryEntry,
	normalize_room_code,
)
from apps.game.services import (
	create_active_match,
	default_game_settings,
	finalize_match_result,
	rebuild_user_stats_from_matches,
)
from apps.tournaments.models import Tournament, TournamentEntry


def register_test_room(room: GameRoom, state: str = ROOM_STATE_OPEN) -> RoomRegistryEntry:
	now = timezone.now()
	code = normalize_room_code(room.room_id)
	entry = RoomRegistryEntry(
		code=code,
		created_by_user_id=1,
		state=state,
		created_at=now,
		expires_at=(
			now + timedelta(seconds=OPEN_ROOM_TTL_SECONDS)
			if state == ROOM_STATE_OPEN
			else now + timedelta(seconds=FINISHED_ROOM_TTL_SECONDS)
		),
		settings=default_game_settings(),
		room=room,
	)
	ROOM_REGISTRY[code] = entry
	return entry


class GameEngineTests(SimpleTestCase):
	def test_initial_engine_state_is_starting(self) -> None:
		engine = GameEngine()
		state = engine.get_state()

		self.assertEqual(state["status"], "starting")
		self.assertEqual(state["countdownRemaining"], 3)
		self.assertEqual(state["score"], [0, 0])
		self.assertIsNone(state["winner"])
		self.assertEqual(len(state["paddles"]), 2)

	def test_left_paddle_collision_reverses_ball_direction(self) -> None:
		engine = GameEngine()
		engine.status = "playing"
		engine.ball.x = engine.paddle1.x + engine.paddle1.width + engine.ball.radius - 1
		engine.ball.y = engine.paddle1.y + engine.paddle1.height / 2
		engine.ball.vx = -300
		engine.ball.vy = 0

		engine.update(1 / 60, {"p1": "stop", "p2": "stop"})

		self.assertGreater(engine.ball.vx, 0)
		self.assertEqual(engine.status, "playing")

	def test_scoring_updates_status_and_winner(self) -> None:
		engine = GameEngine()
		engine.status = "playing"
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
		engine.status = "playing"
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
		engine.status = "playing"
		engine.ball.x = CANVAS_WIDTH + engine.ball.radius + 1
		engine.ball.vx = 300
		engine.ball.vy = 0

		engine.update(1 / 60, {"p1": "stop", "p2": "stop"})

		with patch("apps.game.engine.engine.random_serve_velocity", return_value=(100.0, 0.0)):
			engine.update(SERVE_DELAY + 0.2, {"p1": "stop", "p2": "stop"})

		self.assertEqual(engine.status, "playing")
		self.assertAlmostEqual(engine.ball.x, CANVAS_WIDTH / 2 + 20.0)
		self.assertAlmostEqual(engine.ball.y, 300.0)

	def test_custom_settings_change_serve_and_paddle_speed(self) -> None:
		engine = GameEngine(ball_speed=450, paddle_speed=520)

		self.assertEqual(engine.paddle1.speed, 520)
		self.assertEqual(engine.paddle2.speed, 520)
		self.assertEqual(engine.ball_speed, 450)

		# After the starting countdown, serve() is called with the correct speed.
		with patch("apps.game.engine.engine.random_serve_velocity", return_value=(450.0, 0.0)) as serve_mock:
			engine.update(START_DELAY, {"p1": "stop", "p2": "stop"})

		self.assertEqual(engine.ball.vx, 450.0)
		self.assertEqual(serve_mock.call_args.args, (1, 450))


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
		ROOM_REGISTRY.clear()

	async def asyncTearDown(self) -> None:
		for entry in list(ROOM_REGISTRY.values()):
			if entry.room is not None:
				entry.room._cancel_all_disconnect_timeouts()
				await entry.room.stop_loop()
		ROOM_REGISTRY.clear()

	async def test_leave_finishes_match_for_remaining_player(self) -> None:
		room = GameRoom("room-leave")
		room.start_loop = AsyncMock()
		register_test_room(room)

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
		register_test_room(room)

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

	async def test_disconnected_player_can_rejoin_without_resume(self) -> None:
		room = GameRoom("room-auto-resume")
		room.start_loop = AsyncMock()

		player_one = FakeConsumer()
		await room.join(player_one, 1, None)
		await room.mark_disconnected(1, "socket_closed")

		reconnected_consumer = FakeConsumer()
		join_payload = await room.join(reconnected_consumer, 1, None)

		self.assertTrue(join_payload["resumed"])
		self.assertEqual(join_payload["player_number"], 1)
		self.assertIs(room.players[1].consumer, reconnected_consumer)
		self.assertTrue(room.players[1].connected)
		self.assertNotIn(1, room.disconnect_tasks)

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
		register_test_room(room)

		player = FakeConsumer()
		await room.join(player, 1, None)

		await room.remove_player(1, "leave")

		entry = ROOM_REGISTRY.get(room.room_id)
		self.assertIsNotNone(entry)
		self.assertEqual(entry.state, ROOM_STATE_OPEN)
		self.assertIsNone(entry.room)

	async def test_empty_casual_room_with_active_match_is_marked_finished(self) -> None:
		room = GameRoom("room-casual-empty")
		room.current_match_id = 123
		register_test_room(room)

		room._cleanup_if_empty()

		entry = ROOM_REGISTRY.get(room.room_id)
		self.assertIsNotNone(entry)
		self.assertEqual(entry.state, ROOM_STATE_FINISHED)
		self.assertIsNone(entry.room)

	async def test_empty_tournament_room_stays_open_before_match_finishes(self) -> None:
		room = GameRoom("room-tournament-empty", current_match_id=456, fixed_player_slots={1: 1, 2: 2})
		register_test_room(room)

		room._cleanup_if_empty()

		entry = ROOM_REGISTRY.get(room.room_id)
		self.assertIsNotNone(entry)
		self.assertEqual(entry.state, ROOM_STATE_OPEN)
		self.assertIsNone(entry.room)

	async def test_fixed_player_slots_preserve_assigned_player_numbers(self) -> None:
		room = GameRoom("room-fixed", current_match_id=555, fixed_player_slots={10: 2, 20: 1})
		room.start_loop = AsyncMock()

		second_player_join = await room.join(FakeConsumer(), 10, None)
		first_player_join = await room.join(FakeConsumer(), 20, None)

		self.assertEqual(second_player_join["player_number"], 2)
		self.assertEqual(first_player_join["player_number"], 1)

	async def test_bound_room_start_loop_activates_existing_match(self) -> None:
		room = GameRoom("room-bound", current_match_id=777, fixed_player_slots={1: 1, 2: 2})
		register_test_room(room)
		room.players = {
			1: PlayerSession(user_id=1, player_number=1, consumer=FakeConsumer()),
			2: PlayerSession(user_id=2, player_number=2, consumer=FakeConsumer()),
		}

		with (
			patch("apps.game.consumers.activate_match_record", new=AsyncMock(return_value=777)) as activate_match,
			patch("apps.game.consumers.create_match_record", new=AsyncMock()) as create_match,
		):
			await room.start_loop()
			activate_match.assert_awaited_once_with(777, [(1, 1), (2, 2)])
			create_match.assert_not_called()
			await room.stop_loop()

	async def test_start_loop_creates_match_record_once(self) -> None:
		room = GameRoom("room-persist-start")
		register_test_room(room)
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
		register_test_room(room)
		room.current_match_id = 321
		room.engine.score = [11, 7]

		with patch("apps.game.consumers.finalize_match_record", new=AsyncMock()) as finalize_match:
			await room._finish_match(1, "score")

		finalize_match.assert_awaited_once_with(321, [11, 7], 1)
		self.assertIsNone(room.current_match_id)

	async def test_finish_match_broadcasts_even_if_persistence_fails(self) -> None:
		room = GameRoom("room-persist-fail")
		register_test_room(room)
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
		self.assertEqual(ROOM_REGISTRY[room.room_id].state, ROOM_STATE_FINISHED)

	async def test_finished_room_is_retained_when_empty(self) -> None:
		room = GameRoom("room-finished")
		room.start_loop = AsyncMock()
		register_test_room(room)

		player_one = FakeConsumer()
		player_two = FakeConsumer()
		await room.join(player_one, 1, None)
		await room.join(player_two, 2, None)
		room.engine.score = [6, 4]

		await room.remove_player(1, "leave")
		await room.remove_player(2, "leave")

		entry = ROOM_REGISTRY.get(room.room_id)
		self.assertIsNotNone(entry)
		self.assertEqual(entry.state, ROOM_STATE_FINISHED)
		self.assertIsNone(entry.room)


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
		for entry in list(ROOM_REGISTRY.values()):
			if entry.room is not None:
				entry.room._cancel_all_disconnect_timeouts()
				await entry.room.stop_loop()
		ROOM_REGISTRY.clear()

	async def test_handshake_timeout_closes_idle_socket(self) -> None:
		with patch("apps.game.consumers.HANDSHAKE_TIMEOUT_SECONDS", 0.001):
			communicator = WebsocketCommunicator(URLRouter(websocket_urlpatterns), "/ws/game/timeout-room/")
			connected, _ = await communicator.connect()
			self.assertTrue(connected)

			response = await communicator.receive_json_from()
			self.assertEqual(response["code"], "HANDSHAKE_TIMEOUT")

			await communicator.wait()

	async def test_unknown_room_is_rejected(self) -> None:
		communicator = WebsocketCommunicator(URLRouter(websocket_urlpatterns), "/ws/game/MISS/")
		connected, _ = await communicator.connect()
		self.assertTrue(connected)

		with patch("apps.game.consumers.get_user_from_token", new=AsyncMock(return_value=(1, "missing_user"))):
			await communicator.send_json_to({"type": "connect", "token": "valid-token", "resume": None})
			response = await communicator.receive_json_from()

		self.assertEqual(response["code"], "ROOM_NOT_FOUND")
		await communicator.wait()

	async def test_existing_open_room_accepts_first_join(self) -> None:
		now = timezone.now()
		ROOM_REGISTRY["AB12"] = RoomRegistryEntry(
			code="AB12",
			created_by_user_id=1,
			state=ROOM_STATE_OPEN,
			created_at=now,
			expires_at=now + timedelta(seconds=OPEN_ROOM_TTL_SECONDS),
			settings={
				**default_game_settings(),
				"ball_speed": 420,
				"paddle_speed": 610,
				"background_color": "#112233",
			},
			room=None,
		)

		communicator = WebsocketCommunicator(URLRouter(websocket_urlpatterns), "/ws/game/AB12/")
		connected, _ = await communicator.connect()
		self.assertTrue(connected)

		with patch("apps.game.consumers.get_user_from_token", new=AsyncMock(return_value=(1, "alpha"))):
			await communicator.send_json_to({"type": "connect", "token": "valid-token", "resume": None})
			response = await communicator.receive_json_from()

		self.assertEqual(response["type"], "join")
		self.assertEqual(response["room_status"], "waiting")
		self.assertEqual(response["settings"]["ball_speed"], 420)
		self.assertEqual(response["settings"]["background_color"], "#112233")
		self.assertEqual(response["player_names"], {"1": "alpha"})
		self.assertIsNotNone(ROOM_REGISTRY["AB12"].room)
		self.assertEqual(ROOM_REGISTRY["AB12"].room.engine.ball_speed, 420)
		self.assertEqual(ROOM_REGISTRY["AB12"].room.engine.paddle1.speed, 610)
		await communicator.disconnect()

	async def test_state_payload_updates_existing_player_names_when_opponent_joins(self) -> None:
		now = timezone.now()
		ROOM_REGISTRY["AB12"] = RoomRegistryEntry(
			code="AB12",
			created_by_user_id=1,
			state=ROOM_STATE_OPEN,
			created_at=now,
			expires_at=now + timedelta(seconds=OPEN_ROOM_TTL_SECONDS),
			settings=default_game_settings(),
			room=None,
		)

		host = WebsocketCommunicator(URLRouter(websocket_urlpatterns), "/ws/game/AB12/")
		connected, _ = await host.connect()
		self.assertTrue(connected)

		with patch("apps.game.consumers.get_user_from_token", new=AsyncMock(return_value=(1, "alpha"))):
			await host.send_json_to({"type": "connect", "token": "host-token", "resume": None})
			host_join = await host.receive_json_from()

		self.assertEqual(host_join["type"], "join")
		self.assertEqual(host_join["player_names"], {"1": "alpha"})

		opponent = WebsocketCommunicator(URLRouter(websocket_urlpatterns), "/ws/game/AB12/")
		connected, _ = await opponent.connect()
		self.assertTrue(connected)

		with (
			patch("apps.game.consumers.get_user_from_token", new=AsyncMock(return_value=(2, "beta"))),
			patch("apps.game.consumers.create_match_record", new=AsyncMock(return_value=123)),
		):
			await opponent.send_json_to({"type": "connect", "token": "opponent-token", "resume": None})
			opponent_join = await opponent.receive_json_from()

		self.assertEqual(opponent_join["type"], "join")
		self.assertEqual(opponent_join["player_names"], {"1": "alpha", "2": "beta"})

		host_state = await host.receive_json_from()
		self.assertEqual(host_state["type"], "state")
		self.assertEqual(host_state["player_names"], {"1": "alpha", "2": "beta"})

		await opponent.disconnect()
		await host.disconnect()

	async def test_finished_room_is_closed_to_new_connects(self) -> None:
		room = GameRoom("DONE")
		register_test_room(room, state=ROOM_STATE_FINISHED)

		communicator = WebsocketCommunicator(URLRouter(websocket_urlpatterns), "/ws/game/DONE/")
		connected, _ = await communicator.connect()
		self.assertTrue(connected)

		with patch("apps.game.consumers.get_user_from_token", new=AsyncMock(return_value=(1, "done_user"))):
			await communicator.send_json_to({"type": "connect", "token": "valid-token", "resume": None})
			response = await communicator.receive_json_from()

		self.assertEqual(response["code"], "ROOM_CLOSED")
		await communicator.wait()

	async def test_tournament_room_rejects_unassigned_user(self) -> None:
		now = timezone.now()
		ROOM_REGISTRY["TOUR"] = RoomRegistryEntry(
			code="TOUR",
			created_by_user_id=1,
			state=ROOM_STATE_OPEN,
			created_at=now,
			expires_at=now + timedelta(seconds=OPEN_ROOM_TTL_SECONDS),
			settings=default_game_settings(),
			match_id=123,
			allowed_player_slots={1: 1, 2: 2},
			room=None,
		)

		communicator = WebsocketCommunicator(URLRouter(websocket_urlpatterns), "/ws/game/TOUR/")
		connected, _ = await communicator.connect()
		self.assertTrue(connected)

		with patch("apps.game.consumers.get_user_from_token", new=AsyncMock(return_value=(3, "outsider"))):
			await communicator.send_json_to({"type": "connect", "token": "valid-token", "resume": None})
			response = await communicator.receive_json_from()

		self.assertEqual(response["code"], "ROOM_FORBIDDEN")
		await communicator.wait()

	async def test_tournament_room_is_marked_finished_if_match_activation_fails(self) -> None:
		now = timezone.now()
		ROOM_REGISTRY["TOUR"] = RoomRegistryEntry(
			code="TOUR",
			created_by_user_id=1,
			state=ROOM_STATE_OPEN,
			created_at=now,
			expires_at=now + timedelta(seconds=OPEN_ROOM_TTL_SECONDS),
			settings=default_game_settings(),
			match_id=123,
			allowed_player_slots={1: 1, 2: 2},
			room=None,
		)

		communicator_one = WebsocketCommunicator(URLRouter(websocket_urlpatterns), "/ws/game/TOUR/")
		connected, _ = await communicator_one.connect()
		self.assertTrue(connected)

		with (
			patch("apps.game.consumers.get_user_from_token", new=AsyncMock(return_value=(1, "alpha"))),
			patch("apps.game.consumers.activate_match_record", new=AsyncMock(side_effect=ValueError("Tournament match is no longer playable."))),
		):
			await communicator_one.send_json_to({"type": "connect", "token": "valid-token", "resume": None})
			first_response = await communicator_one.receive_json_from()

			self.assertEqual(first_response["type"], "join")
			self.assertEqual(first_response["room_status"], "waiting")

			communicator_two = WebsocketCommunicator(URLRouter(websocket_urlpatterns), "/ws/game/TOUR/")
			connected, _ = await communicator_two.connect()
			self.assertTrue(connected)

			with patch("apps.game.consumers.get_user_from_token", new=AsyncMock(return_value=(2, "beta"))):
				await communicator_two.send_json_to({"type": "connect", "token": "valid-token", "resume": None})
				second_response = await communicator_two.receive_json_from()

		self.assertEqual(second_response["code"], "ROOM_CLOSED")
		self.assertEqual(ROOM_REGISTRY["TOUR"].state, ROOM_STATE_FINISHED)
		self.assertIsNone(ROOM_REGISTRY["TOUR"].room)
		await communicator_two.wait()
		await communicator_one.disconnect()


@override_settings(SECRET_KEY="test-secret-key")
class GameSettingsApiTests(TestCase):
	def setUp(self) -> None:
		self.user_model = get_user_model()
		self.user = self.user_model.objects.create_user(
			username="settings_user",
			email="settings_user@example.com",
			password="Passw0rd!123",
		)
		self.token = Token.objects.create(user=self.user)
		self.client = APIClient()
		self.client.credentials(HTTP_AUTHORIZATION=f"Token {self.token.key}")

	def test_get_returns_defaults_when_user_has_no_saved_settings(self) -> None:
		response = self.client.get("/api/v1/game/settings")

		self.assertEqual(response.status_code, 200)
		self.assertEqual(
			response.data,
			{
				"ball_speed": 300,
				"paddle_speed": 400,
				"background_color": "#0a0a0f",
				"center_line_color": "#1a1a2e",
				"paddle_color": "#e0e0f0",
				"ball_color": "#ffffff",
			},
		)

	def test_get_ignores_unknown_keys_from_stored_json(self) -> None:
		GameSettings.objects.create(
			owner_user=self.user,
			settings_json={
				"ball_speed": 360,
				"debug_only": "ignore-me",
			},
		)

		response = self.client.get("/api/v1/game/settings")

		self.assertEqual(response.status_code, 200)
		self.assertEqual(response.data["ball_speed"], 360)
		self.assertNotIn("debug_only", response.data)

	def test_get_sanitizes_invalid_stored_values_back_to_defaults(self) -> None:
		GameSettings.objects.create(
			owner_user=self.user,
			settings_json={
				"ball_speed": "fast",
				"paddle_speed": 999,
				"background_color": "blue",
				"ball_color": "#123456",
			},
		)

		response = self.client.get("/api/v1/game/settings")

		self.assertEqual(response.status_code, 200)
		self.assertEqual(response.data["ball_speed"], 300)
		self.assertEqual(response.data["paddle_speed"], 400)
		self.assertEqual(response.data["background_color"], "#0a0a0f")
		self.assertEqual(response.data["ball_color"], "#123456")

	def test_get_ignores_non_object_stored_json(self) -> None:
		GameSettings.objects.create(
			owner_user=self.user,
			settings_json=True,
		)

		response = self.client.get("/api/v1/game/settings")

		self.assertEqual(response.status_code, 200)
		self.assertEqual(response.data, default_game_settings())

	def test_put_creates_and_returns_saved_settings(self) -> None:
		response = self.client.put(
			"/api/v1/game/settings",
			{
				"ball_speed": 360,
				"paddle_speed": 420,
				"background_color": "#101820",
			},
			format="json",
		)

		self.assertEqual(response.status_code, 200)
		self.assertEqual(response.data["ball_speed"], 360)
		self.assertEqual(response.data["paddle_speed"], 420)
		self.assertEqual(response.data["background_color"], "#101820")
		self.assertEqual(response.data["center_line_color"], "#1a1a2e")
		self.assertEqual(GameSettings.objects.filter(owner_user=self.user).count(), 1)

	def test_patch_updates_existing_settings_without_creating_new_row(self) -> None:
		self.client.put(
			"/api/v1/game/settings",
			{"ball_speed": 360, "background_color": "#101820"},
			format="json",
		)

		response = self.client.patch(
			"/api/v1/game/settings",
			{"ball_color": "#123456"},
			format="json",
		)

		self.assertEqual(response.status_code, 200)
		self.assertEqual(response.data["ball_speed"], 360)
		self.assertEqual(response.data["background_color"], "#101820")
		self.assertEqual(response.data["ball_color"], "#123456")
		self.assertEqual(GameSettings.objects.filter(owner_user=self.user).count(), 1)

	def test_put_rejects_invalid_color(self) -> None:
		response = self.client.put(
			"/api/v1/game/settings",
			{"ball_color": "blue"},
			format="json",
		)

		self.assertEqual(response.status_code, 400)
		self.assertIn("ball_color", response.data)

	def test_put_rejects_invalid_speed(self) -> None:
		response = self.client.put(
			"/api/v1/game/settings",
			{"ball_speed": 50},
			format="json",
		)

		self.assertEqual(response.status_code, 400)
		self.assertIn("ball_speed", response.data)

	def test_authentication_is_required(self) -> None:
		client = APIClient()
		response = client.get("/api/v1/game/settings")

		self.assertEqual(response.status_code, 401)


@override_settings(SECRET_KEY="test-secret-key")
class GameRoomApiTests(TestCase):
	def setUp(self) -> None:
		self.user_model = get_user_model()
		self.user = self.user_model.objects.create_user(
			username="room_owner",
			email="room_owner@example.com",
			password="Passw0rd!123",
		)
		self.token = Token.objects.create(user=self.user)
		self.client = APIClient()
		self.client.credentials(HTTP_AUTHORIZATION=f"Token {self.token.key}")

	def tearDown(self) -> None:
		ROOM_REGISTRY.clear()

	def test_create_room_registers_open_room_code(self) -> None:
		response = self.client.post("/api/v1/game/rooms")

		self.assertEqual(response.status_code, 201)
		self.assertRegex(response.data["room_code"], r"^[A-Z0-9]{4}$")
		self.assertEqual(response.data["status"], ROOM_STATE_OPEN)

		entry = ROOM_REGISTRY.get(response.data["room_code"])
		self.assertIsNotNone(entry)
		self.assertEqual(entry.created_by_user_id, self.user.id)
		self.assertEqual(entry.state, ROOM_STATE_OPEN)
		self.assertEqual(entry.settings, default_game_settings())
		self.assertIsNone(entry.room)

	def test_create_room_snapshots_owner_settings(self) -> None:
		GameSettings.objects.create(
			owner_user=self.user,
			settings_json={
				"ball_speed": 360,
				"paddle_speed": 470,
				"background_color": "#101820",
			},
		)

		response = self.client.post("/api/v1/game/rooms")

		self.assertEqual(response.status_code, 201)
		entry = ROOM_REGISTRY.get(response.data["room_code"])
		self.assertIsNotNone(entry)
		self.assertEqual(entry.settings["ball_speed"], 360)
		self.assertEqual(entry.settings["paddle_speed"], 470)
		self.assertEqual(entry.settings["background_color"], "#101820")
		self.assertEqual(entry.settings["ball_color"], "#ffffff")

	def test_create_room_reuses_existing_open_room_for_same_user(self) -> None:
		first_response = self.client.post("/api/v1/game/rooms")
		second_response = self.client.post("/api/v1/game/rooms")

		self.assertEqual(first_response.status_code, 201)
		self.assertEqual(second_response.status_code, 200)
		self.assertEqual(first_response.data["room_code"], second_response.data["room_code"])
		self.assertEqual(len(ROOM_REGISTRY), 1)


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

	def test_finalize_match_result_updates_mode_specific_online_stats(self) -> None:
		match_id = create_active_match([(1, self.player_one.id), (2, self.player_two.id)])

		finalize_match_result(match_id, [11, 7], 1)

		player_one_stats = UserStats.objects.get(user=self.player_one)
		player_two_stats = UserStats.objects.get(user=self.player_two)

		self.assertEqual(player_one_stats.online_wins, 1)
		self.assertEqual(player_one_stats.online_losses, 0)
		self.assertIsNotNone(player_one_stats.online_last_match_at)
		self.assertEqual(player_one_stats.tournament_wins, 0)
		self.assertEqual(player_one_stats.tournament_losses, 0)
		self.assertIsNone(player_one_stats.tournament_last_match_at)
		self.assertEqual(player_two_stats.online_wins, 0)
		self.assertEqual(player_two_stats.online_losses, 1)

	def test_finalize_match_result_updates_mode_specific_tournament_stats(self) -> None:
		tournament = Tournament.objects.create(name="Stats Cup", min_players=4, max_players=4)
		match_id = create_active_match([(1, self.player_one.id), (2, self.player_two.id)])
		match = Match.objects.get(id=match_id)
		match.tournament = tournament
		match.tournament_round = 1
		match.save(update_fields=["tournament", "tournament_round"])
		TournamentEntry.objects.create(
			tournament=tournament,
			user=self.player_one,
			seed=1,
			status=TournamentEntry.STATUS_ASSIGNED,
			match=match,
		)
		TournamentEntry.objects.create(
			tournament=tournament,
			user=self.player_two,
			seed=2,
			status=TournamentEntry.STATUS_ASSIGNED,
			match=match,
		)

		finalize_match_result(match_id, [11, 4], 1)

		player_one_stats = UserStats.objects.get(user=self.player_one)
		player_two_stats = UserStats.objects.get(user=self.player_two)

		self.assertEqual(player_one_stats.wins, 1)
		self.assertEqual(player_one_stats.losses, 0)
		self.assertEqual(player_one_stats.tournament_wins, 1)
		self.assertEqual(player_one_stats.tournament_losses, 0)
		self.assertIsNotNone(player_one_stats.tournament_last_match_at)
		self.assertEqual(player_one_stats.online_wins, 0)
		self.assertEqual(player_one_stats.online_losses, 0)
		self.assertIsNone(player_one_stats.online_last_match_at)
		self.assertEqual(player_two_stats.wins, 0)
		self.assertEqual(player_two_stats.losses, 1)
		self.assertEqual(player_two_stats.tournament_wins, 0)
		self.assertEqual(player_two_stats.tournament_losses, 1)

	def test_rebuild_user_stats_from_matches_backfills_split_aggregates(self) -> None:
		first_finished_at = timezone.now() - timedelta(hours=2)
		second_finished_at = timezone.now() - timedelta(hours=1)
		tournament = Tournament.objects.create(name="Backfill Cup", min_players=4, max_players=4)

		online_match = Match.objects.create(
			status=Match.STATUS_FINISHED,
			started_at=first_finished_at - timedelta(minutes=5),
			ended_at=first_finished_at,
		)
		online_p1 = MatchParticipant.objects.create(
			match=online_match,
			user=self.player_one,
			team=1,
			score=11,
			result=MatchParticipant.RESULT_WIN,
		)
		MatchParticipant.objects.create(
			match=online_match,
			user=self.player_two,
			team=2,
			score=7,
			result=MatchParticipant.RESULT_LOSS,
		)
		online_match.winner_participant = online_p1
		online_match.save(update_fields=["winner_participant"])

		tournament_match = Match.objects.create(
			status=Match.STATUS_FINISHED,
			tournament=tournament,
			tournament_round=1,
			started_at=second_finished_at - timedelta(minutes=5),
			ended_at=second_finished_at,
		)
		tournament_p1 = MatchParticipant.objects.create(
			match=tournament_match,
			user=self.player_one,
			team=1,
			score=11,
			result=MatchParticipant.RESULT_WIN,
		)
		MatchParticipant.objects.create(
			match=tournament_match,
			user=self.player_two,
			team=2,
			score=9,
			result=MatchParticipant.RESULT_LOSS,
		)
		tournament_match.winner_participant = tournament_p1
		tournament_match.save(update_fields=["winner_participant"])

		player_one_stats = UserStats.objects.create(
			user=self.player_one,
			wins=99,
			losses=99,
			online_wins=99,
			online_losses=99,
			tournament_wins=99,
			tournament_losses=99,
			last_match_at=None,
			online_last_match_at=None,
			tournament_last_match_at=None,
		)
		player_two_stats = UserStats.objects.create(
			user=self.player_two,
			wins=88,
			losses=88,
			online_wins=88,
			online_losses=88,
			tournament_wins=88,
			tournament_losses=88,
			last_match_at=None,
			online_last_match_at=None,
			tournament_last_match_at=None,
		)

		rebuild_user_stats_from_matches()

		player_one_stats.refresh_from_db()
		player_two_stats.refresh_from_db()

		self.assertEqual(player_one_stats.wins, 2)
		self.assertEqual(player_one_stats.losses, 0)
		self.assertEqual(player_one_stats.online_wins, 1)
		self.assertEqual(player_one_stats.online_losses, 0)
		self.assertEqual(player_one_stats.tournament_wins, 1)
		self.assertEqual(player_one_stats.tournament_losses, 0)
		self.assertEqual(player_one_stats.last_match_at, second_finished_at)
		self.assertEqual(player_one_stats.online_last_match_at, first_finished_at)
		self.assertEqual(player_one_stats.tournament_last_match_at, second_finished_at)

		self.assertEqual(player_two_stats.wins, 0)
		self.assertEqual(player_two_stats.losses, 2)
		self.assertEqual(player_two_stats.online_wins, 0)
		self.assertEqual(player_two_stats.online_losses, 1)
		self.assertEqual(player_two_stats.tournament_wins, 0)
		self.assertEqual(player_two_stats.tournament_losses, 1)
		self.assertEqual(player_two_stats.last_match_at, second_finished_at)
		self.assertEqual(player_two_stats.online_last_match_at, first_finished_at)
		self.assertEqual(player_two_stats.tournament_last_match_at, second_finished_at)


@override_settings(SECRET_KEY="test-secret-key")
class LeaderboardApiTests(TestCase):
	def setUp(self) -> None:
		self.user_model = get_user_model()
		self.alpha = self.user_model.objects.create_user(
			username="alpha",
			email="alpha@example.com",
			password="Passw0rd!123",
		)
		self.beta = self.user_model.objects.create_user(
			username="beta",
			email="beta@example.com",
			password="Passw0rd!123",
		)
		self.gamma = self.user_model.objects.create_user(
			username="gamma",
			email="gamma@example.com",
			password="Passw0rd!123",
		)
		UserStats.objects.create(
			user=self.alpha,
			wins=5,
			losses=2,
			online_wins=4,
			online_losses=1,
			tournament_wins=1,
			tournament_losses=1,
			last_match_at=timezone.now(),
			online_last_match_at=timezone.now(),
			tournament_last_match_at=timezone.now(),
		)
		UserStats.objects.create(
			user=self.beta,
			wins=3,
			losses=1,
			online_wins=1,
			online_losses=1,
			tournament_wins=2,
			tournament_losses=0,
			last_match_at=timezone.now(),
			online_last_match_at=timezone.now(),
			tournament_last_match_at=timezone.now(),
		)
		UserStats.objects.create(
			user=self.gamma,
			wins=1,
			losses=4,
			online_wins=0,
			online_losses=0,
			tournament_wins=1,
			tournament_losses=4,
			last_match_at=timezone.now(),
			tournament_last_match_at=timezone.now(),
		)
		self.client = APIClient()

	def test_leaderboard_returns_all_mode(self) -> None:
		response = self.client.get("/api/v1/stats/leaderboard?mode=all&limit=10")

		self.assertEqual(response.status_code, 200)
		self.assertEqual(response.data["mode"], "all")
		self.assertEqual(response.data["count"], 3)
		self.assertEqual([row["username"] for row in response.data["results"]], ["alpha", "beta", "gamma"])
		self.assertEqual(response.data["results"][0]["wins"], 5)
		self.assertEqual(response.data["results"][0]["losses"], 2)

	def test_leaderboard_returns_online_mode(self) -> None:
		response = self.client.get("/api/v1/stats/leaderboard?mode=online&limit=10")

		self.assertEqual(response.status_code, 200)
		self.assertEqual(response.data["mode"], "online")
		self.assertEqual(response.data["count"], 2)
		self.assertEqual([row["username"] for row in response.data["results"]], ["alpha", "beta"])
		self.assertEqual(response.data["results"][0]["wins"], 4)
		self.assertEqual(response.data["results"][0]["losses"], 1)

	def test_leaderboard_returns_tournament_mode(self) -> None:
		response = self.client.get("/api/v1/stats/leaderboard?mode=tournament&limit=10")

		self.assertEqual(response.status_code, 200)
		self.assertEqual(response.data["mode"], "tournament")
		self.assertEqual(response.data["count"], 3)
		self.assertEqual([row["username"] for row in response.data["results"]], ["beta", "alpha", "gamma"])
		self.assertEqual(response.data["results"][0]["wins"], 2)
		self.assertEqual(response.data["results"][0]["losses"], 0)

	def test_leaderboard_defaults_to_all_mode(self) -> None:
		response = self.client.get("/api/v1/stats/leaderboard")

		self.assertEqual(response.status_code, 200)
		self.assertEqual(response.data["mode"], "all")
		self.assertEqual(response.data["count"], 3)
		self.assertEqual([row["username"] for row in response.data["results"]], ["alpha", "beta", "gamma"])

	def test_leaderboard_rejects_invalid_mode(self) -> None:
		response = self.client.get("/api/v1/stats/leaderboard?mode=local")

		self.assertEqual(response.status_code, 400)
		self.assertIn("mode", response.data)


@override_settings(SECRET_KEY="test-secret-key")
class MatchHistoryApiTests(TestCase):
	def setUp(self) -> None:
		self.user_model = get_user_model()
		self.user = self.user_model.objects.create_user(
			username="history_user",
			email="history_user@example.com",
			password="Passw0rd!123",
		)
		self.online_opponent = self.user_model.objects.create_user(
			username="online_opponent",
			email="online_opponent@example.com",
			password="Passw0rd!123",
		)
		self.tournament_opponent = self.user_model.objects.create_user(
			username="tournament_opponent",
			email="tournament_opponent@example.com",
			password="Passw0rd!123",
		)
		self.token = Token.objects.create(user=self.user)
		self.client = APIClient()
		self.client.credentials(HTTP_AUTHORIZATION=f"Token {self.token.key}")
		self.tournament = Tournament.objects.create(name="History Cup", min_players=4, max_players=4)

		self._create_finished_match(
			ended_at=timezone.now() - timedelta(hours=2),
			opponent=self.online_opponent,
			my_score=11,
			opponent_score=8,
			my_result=MatchParticipant.RESULT_WIN,
			tournament=None,
		)
		self._create_finished_match(
			ended_at=timezone.now() - timedelta(hours=1),
			opponent=self.tournament_opponent,
			my_score=9,
			opponent_score=11,
			my_result=MatchParticipant.RESULT_LOSS,
			tournament=self.tournament,
		)

	def _create_finished_match(
		self,
		*,
		ended_at,
		opponent,
		my_score: int,
		opponent_score: int,
		my_result: str,
		tournament: Tournament | None,
	) -> None:
		match = Match.objects.create(
			status=Match.STATUS_FINISHED,
			tournament=tournament,
			tournament_round=1 if tournament is not None else None,
			started_at=ended_at - timedelta(minutes=5),
			ended_at=ended_at,
		)
		my_participant = MatchParticipant.objects.create(
			match=match,
			user=self.user,
			team=1,
			score=my_score,
			result=my_result,
		)
		opponent_result = MatchParticipant.RESULT_LOSS if my_result == MatchParticipant.RESULT_WIN else MatchParticipant.RESULT_WIN
		opponent_participant = MatchParticipant.objects.create(
			match=match,
			user=opponent,
			team=2,
			score=opponent_score,
			result=opponent_result,
		)
		match.winner_participant = my_participant if my_result == MatchParticipant.RESULT_WIN else opponent_participant
		match.save(update_fields=["winner_participant"])

	def test_history_returns_all_mode(self) -> None:
		response = self.client.get("/api/v1/stats/history?mode=all&limit=10")

		self.assertEqual(response.status_code, 200)
		self.assertEqual(response.data["mode"], "all")
		self.assertEqual(response.data["count"], 2)
		self.assertEqual([row["mode"] for row in response.data["results"]], ["tournament", "online"])
		self.assertEqual(response.data["results"][0]["opponent"]["username"], "tournament_opponent")

	def test_history_returns_online_mode(self) -> None:
		response = self.client.get("/api/v1/stats/history?mode=online&limit=10")

		self.assertEqual(response.status_code, 200)
		self.assertEqual(response.data["mode"], "online")
		self.assertEqual(response.data["count"], 1)
		self.assertEqual(response.data["results"][0]["mode"], "online")
		self.assertEqual(response.data["results"][0]["result"], MatchParticipant.RESULT_WIN)

	def test_history_returns_tournament_mode(self) -> None:
		response = self.client.get("/api/v1/stats/history?mode=tournament&limit=10")

		self.assertEqual(response.status_code, 200)
		self.assertEqual(response.data["mode"], "tournament")
		self.assertEqual(response.data["count"], 1)
		self.assertEqual(response.data["results"][0]["mode"], "tournament")
		self.assertEqual(response.data["results"][0]["result"], MatchParticipant.RESULT_LOSS)

	def test_history_defaults_to_all_mode(self) -> None:
		response = self.client.get("/api/v1/stats/history")

		self.assertEqual(response.status_code, 200)
		self.assertEqual(response.data["mode"], "all")
		self.assertEqual(response.data["count"], 2)

	def test_history_rejects_invalid_mode(self) -> None:
		response = self.client.get("/api/v1/stats/history?mode=local")

		self.assertEqual(response.status_code, 400)
		self.assertIn("mode", response.data)

	def test_history_requires_authentication(self) -> None:
		client = APIClient()
		response = client.get("/api/v1/stats/history")

		self.assertEqual(response.status_code, 401)


@override_settings(SECRET_KEY="test-secret-key")
class StatsSummaryApiTests(TestCase):
	def setUp(self) -> None:
		self.user_model = get_user_model()
		self.user = self.user_model.objects.create_user(
			username="summary_user",
			email="summary_user@example.com",
			password="Passw0rd!123",
		)
		self.token = Token.objects.create(user=self.user)
		self.client = APIClient()
		self.client.credentials(HTTP_AUTHORIZATION=f"Token {self.token.key}")

	def test_summary_returns_counts_progress_and_achievements(self) -> None:
		UserStats.objects.create(
			user=self.user,
			wins=7,
			losses=8,
			online_wins=2,
			online_losses=8,
			tournament_wins=5,
			tournament_losses=0,
		)
		tournament = Tournament.objects.create(name="Winners Cup", min_players=4, max_players=4)
		TournamentEntry.objects.create(
			tournament=tournament,
			user=self.user,
			status=TournamentEntry.STATUS_WON,
		)

		response = self.client.get("/api/v1/stats/summary")

		self.assertEqual(response.status_code, 200)
		self.assertEqual(response.data["wins"], 7)
		self.assertEqual(response.data["losses"], 8)
		self.assertEqual(response.data["total_matches"], 15)
		self.assertEqual(response.data["online_matches"], 10)
		self.assertEqual(response.data["tournament_matches"], 5)
		self.assertEqual(response.data["progress"], {"current": 7, "target": 10})
		self.assertEqual(
			{item["key"]: item["unlocked"] for item in response.data["achievements"]},
			{
				"first_match": True,
				"tournament_debut": True,
				"tournament_winner": True,
				"veteran": True,
			},
		)

	def test_summary_defaults_to_zero_values_without_stats(self) -> None:
		response = self.client.get("/api/v1/stats/summary")

		self.assertEqual(response.status_code, 200)
		self.assertEqual(response.data["wins"], 0)
		self.assertEqual(response.data["losses"], 0)
		self.assertEqual(response.data["total_matches"], 0)
		self.assertEqual(response.data["online_matches"], 0)
		self.assertEqual(response.data["tournament_matches"], 0)
		self.assertEqual(response.data["progress"], {"current": 0, "target": 5})
		self.assertEqual(
			{item["key"]: item["unlocked"] for item in response.data["achievements"]},
			{
				"first_match": False,
				"tournament_debut": False,
				"tournament_winner": False,
				"veteran": False,
			},
		)

	def test_summary_requires_authentication(self) -> None:
		client = APIClient()
		response = client.get("/api/v1/stats/summary")

		self.assertEqual(response.status_code, 401)
