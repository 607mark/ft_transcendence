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
import { DEFAULT_GAME_SETTINGS, type GameCustomizationSettings } from './settings';

export interface RenderOptions {
  showRestartHint?: boolean;
}

type RendererTheme = Pick<
  GameCustomizationSettings,
  'backgroundColor' | 'centerLineColor' | 'paddleColor' | 'ballColor'
>;

// ─── Palette ──────────────────────────────────────────────────────────────────

const STATIC_COLORS = {
  scoreActive: '#c8c8e8',
  scoreDim:    '#2a2a4a',
  overlay:     'rgba(10, 10, 15, 0.55)',
  winText:     '#ffe066',
  hintText:    '#404060',
} as const;

function themeFromSettings(settings: GameCustomizationSettings): RendererTheme {
  return {
    backgroundColor: settings.backgroundColor,
    centerLineColor: settings.centerLineColor,
    paddleColor: settings.paddleColor,
    ballColor: settings.ballColor,
  };
}

function hexToRgba(hex: string, alpha: number): string {
  const normalized = hex.replace('#', '');
  const red = parseInt(normalized.slice(0, 2), 16);
  const green = parseInt(normalized.slice(2, 4), 16);
  const blue = parseInt(normalized.slice(4, 6), 16);
  return `rgba(${red}, ${green}, ${blue}, ${alpha})`;
}

// ─── Renderer ─────────────────────────────────────────────────────────────────

export class Renderer {
  private readonly ctx: CanvasRenderingContext2D;
  private readonly dpr: number;
  private theme: RendererTheme;
  private playerNames: { 1: string; 2: string } = { 1: 'Player 1', 2: 'Player 2' };

  /**
   * @param canvas  The <canvas> DOM element to draw into.
   *                The Renderer takes full ownership of its size.
   */
  constructor(canvas: HTMLCanvasElement, settings: GameCustomizationSettings = DEFAULT_GAME_SETTINGS) {
    this.dpr = window.devicePixelRatio ?? 1;
    this.theme = themeFromSettings(settings);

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

  setSettings(settings: GameCustomizationSettings): void {
    this.theme = themeFromSettings(settings);
  }

  setPlayerNames(names: { 1: string; 2: string }): void {
    this.playerNames = names;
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
    const ballGlow = hexToRgba(this.theme.ballColor, 0.55);

    // ── Interpolated positions ──────────────────────────────────────────────
    const ballX = lerp(ball.prevX, ball.x, alpha);
    const ballY = lerp(ball.prevY, ball.y, alpha);

    // ── Background ──────────────────────────────────────────────────────────
    ctx.fillStyle = this.theme.backgroundColor;
    ctx.fillRect(0, 0, CANVAS_WIDTH, CANVAS_HEIGHT);

    // ── Centre dashed line ───────────────────────────────────────────────────
    ctx.save();
    ctx.strokeStyle = this.theme.centerLineColor;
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
    ctx.fillStyle = STATIC_COLORS.scoreDim;
    ctx.fillText(String(score[0]), CANVAS_WIDTH / 2 - 90, 24);
    ctx.fillText(String(score[1]), CANVAS_WIDTH / 2 + 90, 24);
    ctx.restore();

    // ── Paddles ───────────────────────────────────────────────────────────────
    ctx.fillStyle = this.theme.paddleColor;
    for (const p of paddles) {
      const interpY = lerp(p.prevY, p.y, alpha);
      roundRect(ctx, p.x, interpY, p.width, p.height, 4);
    }

    // ── Ball (with glow) ──────────────────────────────────────────────────────
    ctx.save();
    ctx.shadowColor = ballGlow;
    ctx.shadowBlur  = 14;
    ctx.fillStyle   = this.theme.ballColor;
    ctx.beginPath();
    ctx.arc(ballX, ballY, ball.radius, 0, Math.PI * 2);
    ctx.fill();
    ctx.restore();

    // ── Overlays ──────────────────────────────────────────────────────────────
    if (status === 'starting') {
      const n = state.countdownRemaining ?? 0
      if (n > 0) {
        drawOverlay(ctx);
        centeredText(ctx, String(n), CANVAS_HEIGHT / 2, STATIC_COLORS.winText, 'bold 120px monospace');
      }
    } else if (status === 'finished' && winner !== null) {
      drawOverlay(ctx);
      centeredText(ctx, `${this.playerNames[winner]} wins!`, CANVAS_HEIGHT / 2 - 28, STATIC_COLORS.winText, 'bold 44px monospace');
      centeredText(ctx, `${score[0]} — ${score[1]}`, CANVAS_HEIGHT / 2 + 24, STATIC_COLORS.scoreActive, '26px monospace');
      if (showRestartHint) {
        centeredText(ctx, 'Press R to play again', CANVAS_HEIGHT / 2 + 70, STATIC_COLORS.hintText, '18px monospace');
      }
    } else if (status === 'scored') {
      centeredText(ctx, 'Serving…', CANVAS_HEIGHT - 32, STATIC_COLORS.hintText, '18px monospace');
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
