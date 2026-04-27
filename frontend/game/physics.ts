/**
 * @module Physics
 * @description Core movement and collision logic for the game.
 * 
 * Operates independently of rendering or browser APIs. Game objects are 
 * mutated directly by reference to prevent memory allocation overhead 
 * and garbage collection pauses during the game loop.
 */

import type { Ball } from './entities/Ball';
import type { Paddle } from './entities/Paddle';

// ─── Canvas constants ────────────────────────────────────────────────────────

export const CANVAS_WIDTH = 800;
export const CANVAS_HEIGHT = 600;

// ─── Movement ────────────────────────────────────────────────────────────────

/** Advance the ball by one physics step. */
export function moveBall(ball: Ball, dt: number): void {
  ball.x += ball.vx * dt;
  ball.y += ball.vy * dt;
}

/** Advance a paddle and clamp it inside the canvas. */
export function movePaddle(paddle: Paddle, dt: number): void {
  paddle.y += paddle.vy * dt;
  paddle.y = Math.max(0, Math.min(CANVAS_HEIGHT - paddle.height, paddle.y));
}

// ─── Ball–wall bounce ────────────────────────────────────────────────────────

/** Reflect the ball off the top and bottom walls. */
export function bounceWalls(ball: Ball): void {
  if (ball.y - ball.radius <= 0) {
    ball.y = ball.radius;
    ball.vy = Math.abs(ball.vy);
  } else if (ball.y + ball.radius >= CANVAS_HEIGHT) {
    ball.y = CANVAS_HEIGHT - ball.radius;
    ball.vy = -Math.abs(ball.vy);
  }
}

// ─── Ball–paddle collision ───────────────────────────────────────────────────

/** AABB check. Returns true if ball overlaps the paddle rectangle. */
export function collidesWithPaddle(ball: Ball, paddle: Paddle): boolean {
  return (
    ball.x - ball.radius < paddle.x + paddle.width &&
    ball.x + ball.radius > paddle.x &&
    ball.y - ball.radius < paddle.y + paddle.height &&
    ball.y + ball.radius > paddle.y
  );
}

/**
 * Resolve a ball–paddle collision.
 *
 * The deflection angle is calculated from where on the paddle the ball hit:
 *   - Centre hit  →  ~0°  (ball returns nearly horizontal)
 *   - Edge hit    →  up to MAX_BOUNCE_ANGLE (sharper angle)
 *
 * @param direction  +1 when ball bounced off P1 (left paddle, goes right),
 *                   -1 when bounced off P2 (right paddle, goes left).
 */
const MAX_BOUNCE_ANGLE = Math.PI / 4;//(5 * Math.PI) / 12; // 75°
const SPEED_FACTOR     = 1.05;               // 5% increase per paddle hit
const MAX_SPEED        = 700;                // px/s hard cap

export function resolvePaddleCollision(ball: Ball, paddle: Paddle, direction: 1 | -1): void {
  const relativeHit  = (ball.y - (paddle.y + paddle.height / 2)) / (paddle.height / 2);
  const clampedHit   = Math.max(-1, Math.min(1, relativeHit));
  const bounceAngle  = clampedHit * MAX_BOUNCE_ANGLE;

  const currentSpeed = Math.hypot(ball.vx, ball.vy);
  const newSpeed     = Math.min(currentSpeed * SPEED_FACTOR, MAX_SPEED);

  ball.vx = direction * newSpeed * Math.cos(bounceAngle);
  ball.vy =             newSpeed * Math.sin(bounceAngle);

  // Push ball outside the paddle so it cannot get stuck inside.
  if (direction === 1) {
    ball.x = paddle.x + paddle.width + ball.radius + 1;
  } else {
    ball.x = paddle.x - ball.radius - 1;
  }
}

// ─── Scoring ─────────────────────────────────────────────────────────────────

/**
 * Returns 0 if no point, 1 if P1 scored (ball exited right), 2 if P2 scored (ball exited left).
 *
 * Note: left side exit (x < 0) means P2 gains a point because P1 missed.
 */
export function checkScore(ball: Ball): 0 | 1 | 2 {
  if (ball.x + ball.radius < 0)            return 2; // P1 missed → P2 scores
  if (ball.x - ball.radius > CANVAS_WIDTH) return 1; // P2 missed → P1 scores
  return 0;
}
