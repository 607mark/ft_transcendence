from dataclasses import dataclass, field
from typing import Literal

PaddleInput = Literal["up", "down", "stop"]


@dataclass
class Paddle:
	id: int
	x: float
	y: float
	width: int = 12
	height: int = 80
	speed: int = 400
	vy: float = 0
	prev_y: float = field(init=False)

	def __post_init__(self) -> None:
		self.prev_y = self.y

	def apply_input(self, input_value: PaddleInput) -> None:
		if input_value == "up":
			self.vy = -self.speed
		elif input_value == "down":
			self.vy = self.speed
		elif input_value == "stop":
			self.vy = 0
		else:
			raise ValueError(f"Unknown paddle input: {input_value}")

	def save_prev(self) -> None:
		self.prev_y = self.y

	def get_state(self) -> dict[str, float | int]:
		return {
			"id": self.id,
			"x": self.x,
			"y": self.y,
			"width": self.width,
			"height": self.height,
		}
