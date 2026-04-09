import math

from .ball import Ball
from .paddle import Paddle

CANVAS_WIDTH = 800
CANVAS_HEIGHT = 600

MAX_BOUNCE_ANGLE = math.pi / 4
SPEED_FACTOR = 1.05
MAX_SPEED = 700


def move_ball(ball: Ball, dt: float) -> None:
	ball.x += ball.vx * dt
	ball.y += ball.vy * dt


def move_paddle(paddle: Paddle, dt: float) -> None:
	paddle.y += paddle.vy * dt
	paddle.y = max(0, min(CANVAS_HEIGHT - paddle.height, paddle.y))


def bounce_walls(ball: Ball) -> None:
	if ball.y - ball.radius <= 0:
		ball.y = ball.radius
		ball.vy = abs(ball.vy)
	elif ball.y + ball.radius >= CANVAS_HEIGHT:
		ball.y = CANVAS_HEIGHT - ball.radius
		ball.vy = -abs(ball.vy)


def collides_with_paddle(ball: Ball, paddle: Paddle) -> bool:
	return (
		ball.x - ball.radius < paddle.x + paddle.width
		and ball.x + ball.radius > paddle.x
		and ball.y - ball.radius < paddle.y + paddle.height
		and ball.y + ball.radius > paddle.y
	)


def resolve_paddle_collision(ball: Ball, paddle: Paddle, direction: int) -> None:
	relative_hit = (ball.y - (paddle.y + paddle.height / 2)) / (paddle.height / 2)
	clamped_hit = max(-1, min(1, relative_hit))
	bounce_angle = clamped_hit * MAX_BOUNCE_ANGLE

	current_speed = math.hypot(ball.vx, ball.vy)
	new_speed = min(current_speed * SPEED_FACTOR, MAX_SPEED)

	ball.vx = direction * new_speed * math.cos(bounce_angle)
	ball.vy = new_speed * math.sin(bounce_angle)

	if direction == 1:
		ball.x = paddle.x + paddle.width + ball.radius + 1
	else:
		ball.x = paddle.x - ball.radius - 1


def check_score(ball: Ball) -> int:
	if ball.x + ball.radius < 0:
		return 2
	if ball.x - ball.radius > CANVAS_WIDTH:
		return 1
	return 0
