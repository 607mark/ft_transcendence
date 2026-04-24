import math
import random
from typing import Literal, TypedDict

from .ball import Ball
from .paddle import Paddle, PaddleInput
from .physics import (
	CANVAS_HEIGHT,
	CANVAS_WIDTH,
	bounce_walls,
	check_score,
	collides_with_paddle,
	move_ball,
	move_paddle,
	resolve_paddle_collision,
)

GameStatus = Literal["waiting", "starting", "playing", "scored", "finished"]

WIN_SCORE = 11
INITIAL_SPEED = 300
DEFAULT_PADDLE_SPEED = 400
SERVE_DELAY = 1.5
START_DELAY = 3.0


class GameInputs(TypedDict):
	p1: PaddleInput
	p2: PaddleInput


def random_serve_velocity(to_player: int, initial_speed: int = INITIAL_SPEED) -> tuple[float, float]:
	angle = (random.random() * math.pi) / 4 - math.pi / 8
	direction = 1 if to_player == 2 else -1
	vertical_sign = 1 if random.random() < 0.5 else -1
	return (
		direction * initial_speed * math.cos(angle),
		initial_speed * math.sin(angle) * vertical_sign,
	)


class GameEngine:
	def __init__(self, ball_speed: int = INITIAL_SPEED, paddle_speed: int = DEFAULT_PADDLE_SPEED) -> None:
		self.ball_speed = ball_speed
		self.paddle_speed = paddle_speed
		self.ball = Ball(CANVAS_WIDTH / 2, CANVAS_HEIGHT / 2, 0, 0)
		self.paddle1 = Paddle(1, 20, CANVAS_HEIGHT / 2 - 40, speed=paddle_speed)
		self.paddle2 = Paddle(2, CANVAS_WIDTH - 32, CANVAS_HEIGHT / 2 - 40, speed=paddle_speed)
		self.score: list[int] = [0, 0]
		self.status: GameStatus = "starting"
		self.winner: int | None = None
		self.tick = 0
		self.serve_timer = 0.0
		self.start_timer = 0.0
		self.next_serve = 1

	def update(self, dt: float, inputs: GameInputs) -> None:
		if self.status == "finished":
			return

		self.tick += 1

		if self.status == "starting":
			self.start_timer += dt
			if self.start_timer >= START_DELAY:
				self.serve()
			return

		if self.status == "scored":
			remaining_delay = SERVE_DELAY - self.serve_timer
			if dt < remaining_delay:
				self.serve_timer += dt
				return

			dt -= remaining_delay
			self.serve_timer = 0
			self.serve()

			if dt <= 0:
				return

		self.ball.save_prev()
		self.paddle1.save_prev()
		self.paddle2.save_prev()

		self.paddle1.apply_input(inputs["p1"])
		self.paddle2.apply_input(inputs["p2"])

		move_ball(self.ball, dt)
		move_paddle(self.paddle1, dt)
		move_paddle(self.paddle2, dt)

		bounce_walls(self.ball)

		if self.ball.vx < 0 and collides_with_paddle(self.ball, self.paddle1):
			resolve_paddle_collision(self.ball, self.paddle1, 1)
		elif self.ball.vx > 0 and collides_with_paddle(self.ball, self.paddle2):
			resolve_paddle_collision(self.ball, self.paddle2, -1)

		scorer = check_score(self.ball)
		if scorer in (1, 2):
			if scorer == 1:
				self.score[0] += 1
			else:
				self.score[1] += 1

			self.next_serve = 2 if scorer == 1 else 1

			self.ball.vx = 0
			self.ball.vy = 0
			self.ball.x = CANVAS_WIDTH / 2
			self.ball.y = CANVAS_HEIGHT / 2
			self.ball.prev_x = self.ball.x
			self.ball.prev_y = self.ball.y

			if self.score[scorer - 1] >= WIN_SCORE:
				self.status = "finished"
				self.winner = scorer
			else:
				self.status = "scored"
				self.serve_timer = 0

	def get_state(self) -> dict[str, object]:
		countdown = math.ceil(START_DELAY - self.start_timer) if self.status == "starting" else None
		return {
			"tick": self.tick,
			"status": self.status,
			"countdownRemaining": countdown,
			"winner": self.winner,
			"score": [*self.score],
			"ball": {
				"x": self.ball.x,
				"y": self.ball.y,
				"prevX": self.ball.prev_x,
				"prevY": self.ball.prev_y,
				"radius": self.ball.radius,
			},
			"paddles": [
				{
					"id": self.paddle1.id,
					"x": self.paddle1.x,
					"y": self.paddle1.y,
					"prevY": self.paddle1.prev_y,
					"width": self.paddle1.width,
					"height": self.paddle1.height,
				},
				{
					"id": self.paddle2.id,
					"x": self.paddle2.x,
					"y": self.paddle2.y,
					"prevY": self.paddle2.prev_y,
					"width": self.paddle2.width,
					"height": self.paddle2.height,
				},
			],
		}

	def reset(self) -> None:
		self.score = [0, 0]
		self.status = "starting"
		self.winner = None
		self.tick = 0
		self.serve_timer = 0
		self.start_timer = 0.0
		self.next_serve = 1
		self.paddle1.y = CANVAS_HEIGHT / 2 - 40
		self.paddle2.y = CANVAS_HEIGHT / 2 - 40
		self.paddle1.prev_y = self.paddle1.y
		self.paddle2.prev_y = self.paddle2.y

	def serve(self) -> None:
		vx, vy = random_serve_velocity(self.next_serve, self.ball_speed)
		self.ball.x = CANVAS_WIDTH / 2
		self.ball.y = CANVAS_HEIGHT / 2
		self.ball.vx = vx
		self.ball.vy = vy
		self.ball.prev_x = self.ball.x
		self.ball.prev_y = self.ball.y
		self.status = "playing"
