/** Input command for a single paddle in one physics step. */
export type PaddleInput = 'up' | 'down' | 'stop';

/** Snapshot of paddle state, safe to serialise. */
export interface PaddleState {
  id: 1 | 2;
  x: number;
  y: number;
  width: number;
  height: number;
}

/**
 * Mutable paddle used by GameEngine.
 *
 * `vy` is set by `applyInput()` each step; physics moves `y` by `vy * dt`.
 * `prevY` holds the Y at the start of the physics step for interpolation.
 */
export class Paddle {
  readonly id: 1 | 2;
  readonly x: number;
  y: number;
  readonly width: number;
  readonly height: number;
  /** Current vertical velocity in px/s. Set by applyInput(). */
  vy: number = 0;
  readonly speed: number;

  /** Y at the beginning of the last physics step (for interpolation). */
  prevY: number;

  constructor(
    id: 1 | 2,
    x: number,
    y: number,
    width = 12,
    height = 80,
    speed = 400,
  ) {
    this.id = id;
    this.x = x;
    this.y = y;
    this.width = width;
    this.height = height;
    this.speed = speed;
    this.prevY = y;
  }

  applyInput(input: PaddleInput): void {
    if (input === 'up') this.vy = -this.speed;
    else if (input === 'down') this.vy = this.speed;
    else this.vy = 0;
  }

  /** Call once per physics step BEFORE moving. */
  savePrev(): void {
    this.prevY = this.y;
  }

  getState(): PaddleState {
    return {
      id: this.id,
      x: this.x,
      y: this.y,
      width: this.width,
      height: this.height,
    };
  }
}
