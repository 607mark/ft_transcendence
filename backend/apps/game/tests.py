from unittest.mock import patch

from django.test import SimpleTestCase

from apps.game.engine import GameEngine
from apps.game.engine.engine import SERVE_DELAY
from apps.game.engine.physics import CANVAS_WIDTH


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
