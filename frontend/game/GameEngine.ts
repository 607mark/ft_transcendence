/**
 * GameEngine.ts — PURE game logic. Zero DOM, zero browser imports.
 *
 * This file is intentionally framework-free so it can be:
 *   1. Tested with plain Node.js unit tests.
 *   2. Translated line-for-line to Python (backend/apps/game/engine.py) in Week 3
 *      for the server-authoritative online mode.
 *
 * Usage:
 *   const engine = new GameEngine();
 *   engine.update(dt, inputs);          // call every physics step
 *   const state = engine.getState();    // read state for rendering / broadcasting
 */

import { Ball } from './entities/Ball';
import { Paddle } from './entities/Paddle';
import type { PaddleInput } from './entities/Paddle';
import {
  moveBall,
  movePaddle,
  bounceWalls,
  collidesWithPaddle,
  resolvePaddleCollision,
  checkScore,
  CANVAS_WIDTH,
  CANVAS_HEIGHT,
} from './physics';

// ─── Public types ────────────────────────────────────────────────────────────

/** One input bundle per physics step. */
export interface GameInputs {
  p1: PaddleInput;
  p2: PaddleInput;
}

/**
 * Complete snapshot of game state for a single tick.
 * Includes `prev*` fields so the Renderer can interpolate sub-frame positions.
 */
export interface GameState {
  tick:   number;
  status: 'waiting' | 'starting' | 'playing' | 'scored' | 'finished';
  winner: 1 | 2 | null;
  score:  [number, number];
  countdownRemaining: number | null;
  ball: {
    x:      number;
    y:      number;
    prevX:  number;
    prevY:  number;
    radius: number;
  };
  paddles: Array<{
    id:     1 | 2;
    x:      number;
    y:      number;
    prevY:  number;
    width:  number;
    height: number;
  }>;
}

// ─── Constants ───────────────────────────────────────────────────────────────

const WIN_SCORE    = 11;
const INITIAL_SPEED = 300;   // px/s
const DEFAULT_PADDLE_SPEED = 400;
const SERVE_DELAY   = 1.5;   // seconds pause after a point before next serve
const START_DELAY   = 3.0;   // seconds countdown before the very first serve

// ─── Helpers ─────────────────────────────────────────────────────────────────

function randomServeVelocity(toPlayer: 1 | 2, initialSpeed: number): { vx: number; vy: number } {
  // Random angle ±22.5° so the ball never goes perfectly horizontal or vertical.
  const angle     = (Math.random() * Math.PI) / 4 - Math.PI / 8;
  const direction = toPlayer === 2 ? 1 : -1; // positive vx → moving right (toward P2)
  return {
    vx: direction * initialSpeed * Math.cos(angle),
    vy: initialSpeed * Math.sin(angle) * (Math.random() < 0.5 ? 1 : -1),
  };
}

export interface GameEngineOptions {
  ballSpeed?: number;
  paddleSpeed?: number;
}

// ─── Engine ───────────────────────────────────────────────────────────────────

export class GameEngine {
  private ball:    Ball;
  private paddle1: Paddle;
  private paddle2: Paddle;

  /** Live score: [p1, p2]. */
  score: [number, number] = [0, 0];

  status: 'waiting' | 'starting' | 'playing' | 'scored' | 'finished' = 'starting';
  winner: 1 | 2 | null = null;

  /** Monotonic counter incremented each update() call. Useful for lag detection. */
  tick = 0;

  private serveTimer = 0;
  private startTimer = 0;
  private nextServe:  1 | 2 = 1;
  private readonly ballSpeed: number;
  private readonly paddleSpeed: number;

  constructor(options: GameEngineOptions = {}) {
    this.ballSpeed = options.ballSpeed ?? INITIAL_SPEED;
    this.paddleSpeed = options.paddleSpeed ?? DEFAULT_PADDLE_SPEED;
    this.ball    = new Ball(CANVAS_WIDTH / 2, CANVAS_HEIGHT / 2, 0, 0);
    this.paddle1 = new Paddle(1,  20,                CANVAS_HEIGHT / 2 - 40, 12, 80, this.paddleSpeed);
    this.paddle2 = new Paddle(2,  CANVAS_WIDTH - 32, CANVAS_HEIGHT / 2 - 40, 12, 80, this.paddleSpeed);
  }

  // ─── Public API ────────────────────────────────────────────────────────────

  /**
   * Advance the simulation by `dt` seconds.
   *
   * @param dt     Fixed timestep in seconds (e.g. 1/60).
   * @param inputs Current keyboard/network input for this step.
   */
  update(dt: number, inputs: GameInputs): void {
    if (this.status === 'finished') return;

    this.tick++;

    // Pre-game countdown: freeze ball until START_DELAY elapses.
    if (this.status === 'starting') {
      this.startTimer += dt;
      if (this.startTimer >= START_DELAY) {
        this.serve();
      }
      return;
    }

    // During scored pause: count down then re-serve.
    if (this.status === 'scored') {
      this.serveTimer += dt;
      if (this.serveTimer >= SERVE_DELAY) {
        this.serveTimer = 0;
        this.serve();
      }
      return;
    }

    // Save previous positions for sub-frame interpolation.
    this.ball.savePrev();
    this.paddle1.savePrev();
    this.paddle2.savePrev();

    // Apply player inputs.
    this.paddle1.applyInput(inputs.p1);
    this.paddle2.applyInput(inputs.p2);

    // Move everything.
    moveBall(this.ball, dt);
    movePaddle(this.paddle1, dt);
    movePaddle(this.paddle2, dt);

    // Resolve ball physics.
    bounceWalls(this.ball);

    // Paddle order: check the paddle the ball is approaching first to avoid
    // double-resolution artefacts if paddles were somehow overlapping.
    if (this.ball.vx < 0 && collidesWithPaddle(this.ball, this.paddle1)) {
      resolvePaddleCollision(this.ball, this.paddle1, 1);
    } else if (this.ball.vx > 0 && collidesWithPaddle(this.ball, this.paddle2)) {
      resolvePaddleCollision(this.ball, this.paddle2, -1);
    }

    // Check if a player scored.
    const scorer = checkScore(this.ball);
    if (scorer === 1 || scorer === 2) {
      if (scorer === 1) {
        this.score[0]++;
      } else {
        this.score[1]++;
      }
      this.nextServe = scorer === 1 ? 2 : 1; // loser serves next

      // Park the ball off-screen while the pause timer runs.
      this.ball.vx = 0;
      this.ball.vy = 0;
      this.ball.x  = CANVAS_WIDTH / 2;
      this.ball.y  = CANVAS_HEIGHT / 2;
      this.ball.prevX = this.ball.x;
      this.ball.prevY = this.ball.y;

      if ((scorer === 1 ? this.score[0] : this.score[1]) >= WIN_SCORE) {
        this.status = 'finished';
        this.winner = scorer;
      } else {
        this.status     = 'scored';
        this.serveTimer = 0;
      }
    }
  }

  /** Returns a full immutable snapshot of current state. */
  getState(): GameState {
    return {
      tick:   this.tick,
      status: this.status,
      winner: this.winner,
      score:  [...this.score] as [number, number],
      countdownRemaining: this.status === 'starting' ? Math.ceil(START_DELAY - this.startTimer) : null,
      ball: {
        x:      this.ball.x,
        y:      this.ball.y,
        prevX:  this.ball.prevX,
        prevY:  this.ball.prevY,
        radius: this.ball.radius,
      },
      paddles: [
        {
          id:     this.paddle1.id,
          x:      this.paddle1.x,
          y:      this.paddle1.y,
          prevY:  this.paddle1.prevY,
          width:  this.paddle1.width,
          height: this.paddle1.height,
        },
        {
          id:     this.paddle2.id,
          x:      this.paddle2.x,
          y:      this.paddle2.y,
          prevY:  this.paddle2.prevY,
          width:  this.paddle2.width,
          height: this.paddle2.height,
        },
      ],
    };
  }

  /** Restarts the game from scratch (used when pressing R after game over). */
  reset(): void {
    this.score      = [0, 0];
    this.status     = 'starting';
    this.winner     = null;
    this.tick       = 0;
    this.serveTimer = 0;
    this.startTimer = 0;
    this.nextServe  = 1;
    this.paddle1.y  = CANVAS_HEIGHT / 2 - 40;
    this.paddle2.y  = CANVAS_HEIGHT / 2 - 40;
    this.paddle1.prevY = this.paddle1.y;
    this.paddle2.prevY = this.paddle2.y;
  }

  // ─── Private ──────────────────────────────────────────────────────────────

  private serve(): void {
    const v      = randomServeVelocity(this.nextServe, this.ballSpeed);
    this.ball.x  = CANVAS_WIDTH  / 2;
    this.ball.y  = CANVAS_HEIGHT / 2;
    this.ball.vx = v.vx;
    this.ball.vy = v.vy;
    this.ball.prevX = this.ball.x;
    this.ball.prevY = this.ball.y;
    this.status = 'playing';
  }
}
