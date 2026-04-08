from dataclasses import dataclass, field


@dataclass
class Ball:
	x: float
	y: float
	vx: float
	vy: float
	radius: int = 8
	prev_x: float = field(init=False)
	prev_y: float = field(init=False)

	def __post_init__(self) -> None:
		self.prev_x = self.x
		self.prev_y = self.y

	def save_prev(self) -> None:
		self.prev_x = self.x
		self.prev_y = self.y

	def get_state(self) -> dict[str, float | int]:
		return {
			"x": self.x,
			"y": self.y,
			"vx": self.vx,
			"vy": self.vy,
			"radius": self.radius,
		}
