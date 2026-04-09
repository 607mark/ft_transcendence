import asyncio
from unittest import IsolatedAsyncioTestCase
from unittest.mock import AsyncMock, patch

from django.test import SimpleTestCase

from apps.game.engine import GameEngine
from apps.game.engine.engine import SERVE_DELAY
from apps.game.engine.physics import CANVAS_WIDTH
from apps.game.consumers import DuplicateConnectionError, GameRoom, ROOMS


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
