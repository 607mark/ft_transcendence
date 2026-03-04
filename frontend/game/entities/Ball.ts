/** Snapshot of ball state, safe to serialise and send over WebSocket. */
export interface BallState {
  x: number;
  y: number;
  vx: number;
  vy: number;
  radius: number;
}

/**
 * Mutable ball object used by GameEngine.
 *
 * `prevX` / `prevY` hold the position at the START of the current physics
 * step so the Renderer can interpolate a smooth sub-frame position.
 */
export class Ball {
  x: number;
  y: number;
  vx: number;
  vy: number;
  readonly radius: number;

  /** Position at the beginning of the last physics step (for interpolation). */
  prevX: number;
  prevY: number;

  constructor(
    x: number,
    y: number,
    vx: number,
    vy: number,
    radius = 8,
  ) {
    this.x = x;
    this.y = y;
    this.vx = vx;
    this.vy = vy;
    this.radius = radius;
    this.prevX = x;
    this.prevY = y;
  }

  /** Call once per physics step BEFORE moving. */
  savePrev(): void {
    this.prevX = this.x;
    this.prevY = this.y;
  }

  getState(): BallState {
    return {
      x: this.x,
      y: this.y,
      vx: this.vx,
      vy: this.vy,
      radius: this.radius,
    };
  }
}
