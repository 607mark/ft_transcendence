/**
 * renderer.ts — all canvas drawing logic.
 *
 * The Renderer knows nothing about game rules — it only converts a GameState
 * snapshot into pixels on a <canvas> element.
 *
 * Performance notes:
 *  - Canvas is sized to physical pixels via devicePixelRatio → crisp on HiDPI/Retina.
 *  - `alpha` (0..1) interpolates positions between the previous and current physics
 *    tick so motion stays smooth even on 120 / 144 Hz displays.
 *  - Canvas context state (shadow, lineDash, …) is wrapped in save()/restore() to
 *    avoid leaking settings between draw calls.
 */

import type { GameState } from './GameEngine';
import { CANVAS_WIDTH, CANVAS_HEIGHT } from './physics';

export interface RenderOptions {
  showRestartHint?: boolean;
}

// ─── Palette ──────────────────────────────────────────────────────────────────

const C = {
  background:  '#0a0a0f',
  centreLine:  '#1a1a2e',
  paddle:      '#e0e0f0',
  ball:        '#ffffff',
  ballGlow:    'rgba(255, 255, 255, 0.55)',
  scoreActive: '#c8c8e8',
  scoreDim:    '#2a2a4a',
  overlay:     'rgba(10, 10, 15, 0.55)',
  winText:     '#ffe066',
  hintText:    '#404060',
} as const;

// ─── Renderer ─────────────────────────────────────────────────────────────────

export class Renderer {
  private readonly ctx: CanvasRenderingContext2D;
  private readonly dpr: number;

  /**
   * @param canvas  The <canvas> DOM element to draw into.
   *                The Renderer takes full ownership of its size.
   */
  constructor(canvas: HTMLCanvasElement) {
    this.dpr = window.devicePixelRatio ?? 1;

    // Expand the backing buffer to physical pixels.
    canvas.width  = CANVAS_WIDTH  * this.dpr;
    canvas.height = CANVAS_HEIGHT * this.dpr;

    // Keep the CSS display size at logical pixels so layout is unaffected.
    canvas.style.width  = `${CANVAS_WIDTH}px`;
    canvas.style.height = `${CANVAS_HEIGHT}px`;

    const ctx = canvas.getContext('2d');
    if (!ctx) throw new Error('Could not get 2D canvas context');
    this.ctx = ctx;

    // Scale all draw calls so we work in logical (css) px everywhere.
    this.ctx.scale(this.dpr, this.dpr);
  }

  /**
   * Draw a full frame.
   *
   * @param state  Latest game state from GameEngine.getState().
   * @param alpha  Interpolation factor in [0, 1].
   *               0 = last physics step, 1 = current physics step.
   */
  render(state: GameState, alpha: number, options: RenderOptions = {}): void {
    const { ctx }                              = this;
    const { ball, paddles, score, status, winner } = state;
    const showRestartHint = options.showRestartHint !== false;

    // ── Interpolated positions ──────────────────────────────────────────────
    const ballX = lerp(ball.prevX, ball.x, alpha);
    const ballY = lerp(ball.prevY, ball.y, alpha);

    // ── Background ──────────────────────────────────────────────────────────
    ctx.fillStyle = C.background;
    ctx.fillRect(0, 0, CANVAS_WIDTH, CANVAS_HEIGHT);

    // ── Centre dashed line ───────────────────────────────────────────────────
    ctx.save();
    ctx.strokeStyle = C.centreLine;
    ctx.lineWidth   = 2;
    ctx.setLineDash([14, 14]);
    ctx.beginPath();
    ctx.moveTo(CANVAS_WIDTH / 2, 0);
    ctx.lineTo(CANVAS_WIDTH / 2, CANVAS_HEIGHT);
    ctx.stroke();
    ctx.restore();

    // ── Score display ────────────────────────────────────────────────────────
    ctx.save();
    ctx.font      = 'bold 72px monospace';
    ctx.textAlign = 'center';
    ctx.textBaseline = 'top';
    ctx.fillStyle = C.scoreDim;
    ctx.fillText(String(score[0]), CANVAS_WIDTH / 2 - 90, 24);
    ctx.fillText(String(score[1]), CANVAS_WIDTH / 2 + 90, 24);
    ctx.restore();

    // ── Paddles ───────────────────────────────────────────────────────────────
    ctx.fillStyle = C.paddle;
    for (const p of paddles) {
      const interpY = lerp(p.prevY, p.y, alpha);
      roundRect(ctx, p.x, interpY, p.width, p.height, 4);
    }

    // ── Ball (with glow) ──────────────────────────────────────────────────────
    ctx.save();
    ctx.shadowColor = C.ballGlow;
    ctx.shadowBlur  = 14;
    ctx.fillStyle   = C.ball;
    ctx.beginPath();
    ctx.arc(ballX, ballY, ball.radius, 0, Math.PI * 2);
    ctx.fill();
    ctx.restore();

    // ── Overlays ──────────────────────────────────────────────────────────────
    if (status === 'finished' && winner !== null) {
      drawOverlay(ctx);
      centeredText(ctx, `Player ${winner} wins!`,   CANVAS_HEIGHT / 2 - 28, C.winText,  'bold 44px monospace');
      centeredText(ctx, `${score[0]} — ${score[1]}`, CANVAS_HEIGHT / 2 + 24, C.scoreActive, '26px monospace');
      if (showRestartHint) {
        centeredText(ctx, 'Press R to play again', CANVAS_HEIGHT / 2 + 70, C.hintText, '18px monospace');
      }
    } else if (status === 'scored') {
      centeredText(ctx, 'Serving…', CANVAS_HEIGHT - 32, C.hintText, '18px monospace');
    }
  }
}

// ─── Helpers ──────────────────────────────────────────────────────────────────

function lerp(a: number, b: number, t: number): number {
  return a + (b - a) * t;
}

/** Fill a rounded rectangle. */
function roundRect(
  ctx: CanvasRenderingContext2D,
  x: number, y: number,
  w: number, h: number,
  r: number,
): void {
  ctx.beginPath();
  ctx.moveTo(x + r, y);
  ctx.lineTo(x + w - r, y);
  ctx.quadraticCurveTo(x + w, y,     x + w, y + r);
  ctx.lineTo(x + w, y + h - r);
  ctx.quadraticCurveTo(x + w, y + h, x + w - r, y + h);
  ctx.lineTo(x + r, y + h);
  ctx.quadraticCurveTo(x, y + h,     x, y + h - r);
  ctx.lineTo(x, y + r);
  ctx.quadraticCurveTo(x, y,         x + r, y);
  ctx.closePath();
  ctx.fill();
}

/** Semi-transparent dark overlay for end-game modals. */
function drawOverlay(ctx: CanvasRenderingContext2D): void {
  ctx.fillStyle = 'rgba(5, 5, 10, 0.70)';
  ctx.fillRect(0, 0, CANVAS_WIDTH, CANVAS_HEIGHT);
}

function centeredText(
  ctx: CanvasRenderingContext2D,
  text: string,
  y: number,
  color: string,
  font: string,
): void {
  ctx.save();
  ctx.font         = font;
  ctx.textAlign    = 'center';
  ctx.textBaseline = 'middle';
  ctx.fillStyle    = color;
  ctx.fillText(text, CANVAS_WIDTH / 2, y);
  ctx.restore();
}
