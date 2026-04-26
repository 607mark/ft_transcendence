/**
 * LocalGame.ts — wires GameEngine + Renderer + keyboard for single-machine 2-player Pong.
 *
 * Game loop pattern: fixed-timestep physics + interpolated rendering.
 *
 *   ┌─────── requestAnimationFrame (browser rate: 60/120/144 Hz) ───────┐
 *   │  accumulator += elapsed                                            │
 *   │  while (accumulator >= FIXED_STEP):                               │
 *   │      engine.update(FIXED_STEP / 1000, inputs)   ← physics 60 Hz  │
 *   │      accumulator -= FIXED_STEP                                    │
 *   │  alpha = accumulator / FIXED_STEP               ← 0..1            │
 *   │  renderer.render(engine.getState(), alpha)       ← smooth draw    │
 *   └────────────────────────────────────────────────────────────────────┘
 *
 * Benefits:
 *  - Physics runs at a deterministic 60 Hz regardless of display refresh rate.
 *  - Rendering interpolates positions so 120 Hz monitors get genuinely smoother
 *    motion — not just a doubled frame.
 *  - The "spiral of death" (accumulator growing unboundedly after a lag spike)
 *    is prevented by capping elapsed time to 100 ms.
 *
 * In Week 3 this class is replaced by OnlineGame.ts which sends inputs over
 * WebSocket and receives state from the Django server instead of computing it.
 * The Renderer stays identical — only the state source changes.
 */

import { GameEngine } from './GameEngine';
import type { GameInputs } from './GameEngine';
import { Renderer } from './renderer';
import type { PaddleInput } from './entities/Paddle';
import { DEFAULT_GAME_SETTINGS, type GameCustomizationSettings } from './settings';

// ─── Constants ────────────────────────────────────────────────────────────────

/** Target physics step in milliseconds (1000 / 60 ≈ 16.67 ms). */
const FIXED_STEP    = 1000 / 60;

/**
 * Maximum physics steps to process in a single frame.
 * Prevents the spiral of death: if rendering takes > 1 frame the simulation
 * slows down rather than running an unbounded catch-up loop.
 */
const MAX_STEPS     = 5;

/** Elapsed time is clamped to this so a single large spike doesn't break physics. */
const MAX_ELAPSED   = 100; // ms

// ─── Key bindings ─────────────────────────────────────────────────────────────

const P1_UP    = new Set(['w', 'W']);
const P1_DOWN  = new Set(['s', 'S']);
const P2_UP    = new Set(['ArrowUp']);
const P2_DOWN  = new Set(['ArrowDown']);
const RESTART  = new Set(['r', 'R']);
const PREVENT  = new Set(['ArrowUp', 'ArrowDown']); // stop page scrolling

// ─── Class ────────────────────────────────────────────────────────────────────

export class LocalGame {
  private readonly engine:   GameEngine;
  private readonly renderer: Renderer;

  private running    = false;
  private rafId      = 0;
  private lastTime   = 0;
  private accumulator = 0;

  /** Keys currently held down. */
  private readonly keys = new Set<string>();

  // Bound listeners stored so we can remove them on stop().
  private readonly onKeyDown: (e: KeyboardEvent) => void;
  private readonly onKeyUp:   (e: KeyboardEvent) => void;

  constructor(canvas: HTMLCanvasElement, settings: GameCustomizationSettings = DEFAULT_GAME_SETTINGS) {
    this.engine = new GameEngine({
      ballSpeed: settings.ballSpeed,
      paddleSpeed: settings.paddleSpeed,
    });
    this.renderer = new Renderer(canvas, settings);

    this.onKeyDown = this.handleKeyDown.bind(this);
    this.onKeyUp   = this.handleKeyUp.bind(this);
  }

  // ─── Public API ─────────────────────────────────────────────────────────────

  start(): void {
    if (this.running) return;
    this.running     = true;
    this.lastTime    = performance.now();
    this.accumulator = 0;
    window.addEventListener('keydown', this.onKeyDown);
    window.addEventListener('keyup',   this.onKeyUp);
    this.rafId = requestAnimationFrame(this.loop.bind(this));
  }

  stop(): void {
    this.running = false;
    cancelAnimationFrame(this.rafId);
    window.removeEventListener('keydown', this.onKeyDown);
    window.removeEventListener('keyup',   this.onKeyUp);
    this.keys.clear();
  }

  // ─── Input handlers ──────────────────────────────────────────────────────────

  private handleKeyDown(e: KeyboardEvent): void {
    if (PREVENT.has(e.key)) e.preventDefault();
    this.keys.add(e.key);

    if (RESTART.has(e.key) && this.engine.status === 'finished') {
      this.engine.reset();
    }
  }

  private handleKeyUp(e: KeyboardEvent): void {
    this.keys.delete(e.key);
  }

  public setVirtualKey(key: string, isDown: boolean): void {
    if (!this.running) return;
    if (isDown) this.keys.add(key);
    else this.keys.delete(key);
  }

  private buildInputs(): GameInputs {
    const p1: PaddleInput = [...this.keys].some(k => P1_UP.has(k))
      ? 'up'
      : [...this.keys].some(k => P1_DOWN.has(k))
        ? 'down'
        : 'stop';

    const p2: PaddleInput = [...this.keys].some(k => P2_UP.has(k))
      ? 'up'
      : [...this.keys].some(k => P2_DOWN.has(k))
        ? 'down'
        : 'stop';

    return { p1, p2 };
  }

  // ─── Game loop ───────────────────────────────────────────────────────────────

  private loop(timestamp: number): void {
    if (!this.running) return;

    const elapsed    = Math.min(timestamp - this.lastTime, MAX_ELAPSED);
    this.lastTime    = timestamp;
    this.accumulator += elapsed;

    const inputs = this.buildInputs();
    let   steps  = 0;

    while (this.accumulator >= FIXED_STEP && steps < MAX_STEPS) {
      this.engine.update(FIXED_STEP / 1000, inputs);
      this.accumulator -= FIXED_STEP;
      steps++;
    }

    // alpha ∈ [0, 1]: how far we are into the NEXT physics step.
    const alpha = this.accumulator / FIXED_STEP;
    this.renderer.render(this.engine.getState(), alpha);

    this.rafId = requestAnimationFrame(this.loop.bind(this));
  }
}
