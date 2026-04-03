# Frontend Game Architecture: Complete Explanation for Fullstack Beginners

This document explains **every file** in `frontend/game/` and how they work together to create the Pong game. No prior game development experience needed.

---

## 🎮 The Big Picture

Think of the game as three separate jobs working together:

```
┌─────────────────────────────────────────────────┐
│   game.vue (Vue Page)                           │
│   - Displays the canvas                         │
│   - Listens for keyboard input                  │
│   - Calls LocalGame to run the game loop        │
└────────────────┬────────────────────────────────┘
                 │
                 │ creates and calls
                 ▼
┌─────────────────────────────────────────────────┐
│   LocalGame.ts (Game Loop Manager)              │
│   - Runs game 60 times per second               │
│   - Collects keyboard input from game.vue       │
│   - Tells GameEngine to update game state       │
│   - Tells renderer to draw on canvas            │
└────────────────┬────────────────────────────────┘
                 │
       ┌─────────┴──────────┐
       │                    │
       ▼                    ▼
   ┌───────────────┐  ┌──────────────┐
   │ GameEngine.ts │  │ renderer.ts  │
   │ (Logic Job)   │  │ (Drawing Job)│
   │ - Update game │  │ - Draws ball │
   │ - Check rules │  │ - Draws pads │
   │ - Track score │  │ - Draws text │
   └───────┬───────┘  └──────────────┘
           │
           └── calls ──→ physics.ts (Math Functions)
                           - Ball movement
                           - Collision detection
                           - Paddle bouncing
                           - Scoring logic
                        entities/ (Data Classes)
                           - Ball.ts (ball data)
                           - Paddle.ts (paddle data)
```

**Key insight:** Each file has **ONE job**:
- `GameEngine.ts` → manage game state and rules
- `physics.ts` → do physics math (no state)
- `renderer.ts` → draw pixels (no logic)
- `LocalGame.ts` → run the loop (timing)
- `Ball.ts`, `Paddle.ts` → hold entity data
- `game.vue` → Vue integration (input/display)

---

## 📁 File-by-File Breakdown

### 1. `game.vue` - The Vue Component

**Location:** `frontend/app/pages/game.vue`

**What it does:**
- Creates an HTML `<canvas>` element to draw the game on
- Listens for keyboard input (W, S, Arrow Keys)
- Creates a `LocalGame` instance
- Calls `update()` every frame
- Passes keyboard input to the game

**Why it's needed:**
- Vue is your **page framework** (like React). It handles routing, HTML, DOM updates
- Nuxt (the framework your frontend uses) looks in `pages/` to create routes
- Visiting `/game` in browser loads this file

**Key code pattern:**

```javascript
<template>
  <canvas ref="canvasRef"></canvas>
</template>

<script setup lang="ts">
import LocalGame from '~/game/LocalGame'

// Get canvas element
const canvasRef = ref<HTMLCanvasElement | null>(null)
const localGame = ref<LocalGame | null>(null)

// When component loads
onMounted(() => {
  if (canvasRef.value) {
    // Create game instance, pass canvas
    localGame.value = new LocalGame(canvasRef.value)
    
    // Start game loop
    const gameLoop = () => {
      localGame.value?.update()
      requestAnimationFrame(gameLoop)  // 60 times/sec
    }
    gameLoop()
  }
})

// Keyboard input: pass to LocalGame
const handleKeyDown = (e: KeyboardEvent) => {
  localGame.value?.handleKeyDown(e)
}
const handleKeyUp = (e: KeyboardEvent) => {
  localGame.value?.handleKeyUp(e)
}
</script>
```

**What happens when you load `/game`:**

```
1. Browser makes HTTP request to /game
2. Nuxt router finds game.vue
3. Vue runs <script setup> code (onMounted hook)
4. canvasRef.value is now the HTML canvas element
5. new LocalGame(canvas) creates game instance
6. gameLoop() function starts running 60 times/second
   └─ calls localGame.update() each frame
   └─ requestAnimationFrame schedules next frame
```

**Connection to other files:**
- Creates: `LocalGame` instance
- Passes: Canvas element, keyboard events
- Calls: `localGame.update()` in game loop

---

### 2. `LocalGame.ts` - The Game Loop Manager

**Location:** `frontend/game/LocalGame.ts`

**What it does:**
- Manages the **timing** of the game (60 Hz physics ticks)
- Collects keyboard input from the player
- Tells `GameEngine` to update (with delta time)
- Tells `renderer` what to draw
- Creates a smooth game loop using **fixed timestep with accumulator** pattern

**Why it's needed:**
- The game needs to run at a **consistent speed** regardless of device (fast PC vs slow phone)
- On a 60 Hz monitor, you get 60 frames/second
- On a 240 Hz monitor, you get 240 frames/second
- But physics should always tick at exactly **16.67 ms** (1000 ms ÷ 60 Hz)
- **LocalGame bridges this gap** using an accumulator

**The Fixed Timestep Pattern (Important!):**

Imagine physics ticks should happen every 16.67 ms, but frames arrive randomly:

```
Frame 1: Render 16.67 ms elapsed → Physics tick 1x
Frame 2: Render 14.2 ms elapsed → (accumulate, not enough)
Frame 3: Render 18.9 ms elapsed → Physics tick 1x (14.2 + 18.9 = 33.1 ms)
Frame 4: Render 16.1 ms elapsed → (accumulate, not enough)
Frame 5: Render 17.8 ms elapsed → Physics tick 1x (16.1 + 17.8 = 33.9 ms)
```

**Key code pattern:**

```typescript
class LocalGame {
  private fixedDeltaTime = 1 / 60 // 16.67 ms
  private accumulator = 0          // Time buffer
  
  update() {
    // Calculate how much time passed since last frame
    const deltaTime = this.getDeltaTime() // e.g., 0.0167 seconds
    this.accumulator += deltaTime
    
    // Physics ticks: Run as many as needed
    while (this.accumulator >= this.fixedDeltaTime) {
      this.gameEngine.update(this.fixedDeltaTime, this.inputs)
      this.accumulator -= this.fixedDeltaTime
    }
    
    // Rendering: Always happens, use interpolation
    const alpha = this.accumulator / this.fixedDeltaTime  // 0.0 to 1.0
    this.renderer.render(this.gameEngine.getState(), alpha)
  }
}
```

**What happens each frame:**

```
Frame arrives
  ↓
measure time since last frame (deltaTime)
  ↓
add to accumulator
  ↓
while(accumulator >= 16.67ms) {
  - Tell GameEngine: "update yourself"
  - Subtract 16.67ms from accumulator
}
  ↓
Tell renderer: "draw the game"
  ↓
Wait for next frame
```

**Keyboard input handling:**

```typescript
handleKeyDown(e: KeyboardEvent) {
  // Store which keys are pressed
  if (e.key === 'w' || e.key === 'W') this.inputs.p1 = 'up'
  if (e.key === 's' || e.key === 'S') this.inputs.p1 = 'down'
  // Arrow keys for P2
  if (e.key === 'ArrowUp') this.inputs.p2 = 'up'
  if (e.key === 'ArrowDown') this.inputs.p2 = 'down'
}

handleKeyUp(e: KeyboardEvent) {
  // Key released: stop movement
  if (e.key === 'w' || e.key === 'W') this.inputs.p1 = 'stop'
  // ... etc
}
```

**Connection to other files:**
- Creates: `GameEngine`, `Renderer`
- Calls: `gameEngine.update()`, `renderer.render()`
- Uses: Keyboard input from `game.vue`
- Gets state from: `gameEngine.getState()`

---

### 3. `GameEngine.ts` - The Game Logic

**Location:** `frontend/game/GameEngine.ts`

**What it does:**
- **Owns the game state** (ball position, paddle positions, score, game status)
- **Runs the game rules** (when does a player win? when does serve happen?)
- **Orchestrates physics** (tells physics.ts what to calculate)
- **Tracks game status** (waiting for serve → playing → someone scored → finished)

**Why it's needed:**
- Someone needs to **remember the game state** between frames
- Someone needs to **enforce the rules** (when does a serve happen? when is game over?)
- Think of it as the **referee** of the game

**Game State (Data Held):**

```typescript
class GameEngine {
  ball: Ball              // Ball position, velocity
  paddles: Paddle[]       // Two paddles
  score: number[] = [0,0] // Score for each player
  status: 'waiting' | 'playing' | 'scored' | 'finished'
  winner: 1 | 2 | null
  servePlayer: 1 | 2      // Who serves next
  lastTickTime: number    // For tracking serve delay
}
```

**State Machine (How game states flow):**

```
START
  ↓
[waiting] → Player presses any key
  ↓
[playing] → Ball and paddles move
  ↓
Someone scores a point
  ↓
[scored] → Wait 1.5 seconds
  ↓
Did someone reach 11 points?
├─ NO → Go back to [waiting] (new serve)
└─ YES → Go to [finished] (game over)
```

**Key code pattern:**

```typescript
update(deltaTime: number, inputs: InputState) {
  // Update paddle positions based on input
  this.paddles[0].applyInput(inputs.p1)
  this.paddles[1].applyInput(inputs.p2)
  
  // If game is being played, run physics
  if (this.status === 'playing') {
    // All this calls physics.ts functions
    this.ball = moveBall(this.ball, deltaTime)
    this.ball = bounceWalls(this.ball)
    
    // Check if ball hit paddle
    if (collidesWithPaddle(this.ball, this.paddles[0])) {
      this.ball = resolvePaddleCollision(this.ball, this.paddles[0])
    }
    
    // Check if someone scored
    const scorer = checkScore(this.ball)
    if (scorer !== null) {
      this.score[scorer - 1]++
      this.status = 'scored'
      // ... handle serve delay
    }
  }
  
  // Check if someone won
  if (this.score[0] >= 11) {
    this.status = 'finished'
    this.winner = 1
  }
  if (this.score[1] >= 11) {
    this.status = 'finished'
    this.winner = 2
  }
}

getState(): GameState {
  // Return a snapshot of current state
  // Renderer uses this to draw
  return {
    ball: this.ball.getState(),
    paddles: this.paddles.map(p => p.getState()),
    score: this.score,
    status: this.status,
    winner: this.winner
  }
}
```

**Connection to other files:**
- Creates/owns: `Ball`, `Paddle` entities
- Calls: All `physics.ts` functions
- Reports to: `LocalGame` (via `getState()`)
- Receives from: `LocalGame` (deltaTime, inputs)

---

### 4. `physics.ts` - Pure Math Functions

**Location:** `frontend/game/physics.ts`

**What it does:**
- **Calculates ball position** each frame (x = x + vx*dt)
- **Detects collisions** (is ball touching wall? paddle?)
- **Calculates bounce angles** (ball bounces differently based on where it hit paddle)
- **Accelerates ball** on paddle hits (ball gets faster)
- **Detects scoring** (did ball go off screen?)

**Why it's needed:**
- Physics is **pure math** with no state changes
- By separating physics, you can:
  - Easily test it (same inputs always give same outputs)
  - Reuse it (same code in Python backend)
  - Update it without affecting game logic

**Important principle: Pure Functions**

A pure function:
- Takes input parameters
- Returns a result
- Never changes anything else (no side effects)

Example:

```typescript
// PURE - same input always gives same output
function moveBall(ball: Ball, deltaTime: number): Ball {
  const newBall = { ...ball }  // Copy
  newBall.x += ball.vx * deltaTime
  newBall.y += ball.vy * deltaTime
  return newBall  // Return new, don't modify original
}

// NOT PURE - modifies the original object
function moveBallBad(ball: Ball, deltaTime: number) {
  ball.x += ball.vx * deltaTime  // MUTATING!
  ball.y += ball.vy * deltaTime  // MUTATING!
}
```

**Key functions:**

```typescript
// Ball movement (physics equation: x = x + v*t)
moveBall(ball: Ball, deltaTime: number): Ball
  Input: current ball state, time elapsed
  Output: new ball state
  Example: ball at x=400, vx=500, dt=0.016 → x = 400 + 500*0.016 = 408

// Bounce off walls (screen edges)
bounceWalls(ball: Ball): Ball
  Input: ball state
  Output: ball with reversed velocity if it hit a wall
  Example: ball at y=-10 (above screen) → vy*=-1 (reverses)

// Collision detection (is ball touching paddle?)
collidesWithPaddle(ball: Ball, paddle: Paddle): boolean
  Input: ball, paddle
  Output: true/false
  Uses: rectangle-circle collision detection (math formula)

// Bounce off paddle (angle based on where ball hit)
resolvePaddleCollision(ball: Ball, paddle: Paddle): Ball
  Input: ball hitting paddle, the paddle itself
  Output: ball with new velocity (direction + speed)
  Note: Speed increases by SPEED_FACTOR (1.05x) cada hit
  Note: Angle changes based on where on paddle it hit
     - Hit top: upward angle
     - Hit center: horizontal
     - Hit bottom: downward angle

// Check if someone scored (ball off screen)
checkScore(ball: Ball): 1 | 2 | null
  Input: ball state
  Output: which player scored (1 or 2), or null
  Example: ball.x < 0 → Player 2 scored (ball passed left side)
           ball.x > 800 → Player 1 scored (ball passed right side)
```

**Game Constants:**

```typescript
const CANVAS_WIDTH = 800   // Screen width in pixels
const CANVAS_HEIGHT = 600  // Screen height in pixels
const MAX_SPEED = 700      // Fastest ball can go (px/s)
const SPEED_FACTOR = 1.05  // Ball accelerates 5% on each paddle hit
const MAX_BOUNCE_ANGLE = 75 * Math.PI / 180  // ±75 degrees max angle
```

**Connection to other files:**
- Called by: `GameEngine.ts`
- Uses: `Ball`, `Paddle` entities (as parameters, not modifying)
- Pure functions (no state management)

---

### 5. `Ball.ts` and `Paddle.ts` - Entity Classes

**Location:** `frontend/game/entities/Ball.ts` and `frontend/game/entities/Paddle.ts`

**What they do:**
- **Hold data** about the entity (position, velocity, size)
- **Provide utility methods** to save/restore previous state
- **Export() current state** to JSON for rendering

**Why they're needed:**
- **Data organization**: Instead of having loose variables, bundle related data
- **Type safety**: TypeScript knows exactly what properties exist
- **State snapshots**: Games often need "previous frame" data for interpolation

**Ball.ts:**

```typescript
class Ball {
  x: number            // X position
  y: number            // Y position
  vx: number           // X velocity (pixels/second)
  vy: number           // Y velocity (pixels/second)
  radius: number = 8   // Size
  
  prevX: number        // X position last frame (for interpolation)
  prevY: number        // Y position last frame (for interpolation)
  
  savePrev() {
    // Store current position as "previous" for next frame
    this.prevX = this.x
    this.prevY = this.y
  }
  
  getState() {
    // Return JSON for rendering
    return {
      x: this.x,
      y: this.y,
      vx: this.vx,
      vy: this.vy,
      radius: this.radius,
      prevX: this.prevX,
      prevY: this.prevY
    }
  }
}
```

**Why `prevX` and `prevY`? Interpolation:**

Without interpolation:
```
Frame 1: Ball at x=100
Frame 2: Ball at x=116.7 (jumped 16.7 pixels)
Result: Ball looks jittery, teleporting
```

With interpolation:
```
Frame 1: Ball at x=100, draw at x=100
Frame 2: Physics tick happened partway through, now at x=116.7
        Draw at: 100 + (116.7 - 100) * 0.7 = 111.7
Result: Ball looks smooth, gradually moving
```

**Paddle.ts:**

```typescript
class Paddle {
  id: number           // 1 or 2 (which player)
  x: number            // X position (fixed, doesn't move left/right)
  y: number            // Y position (moves up/down)
  vy: number           // Y velocity (how fast moving up/down)
  width: number = 12   // Size
  height: number = 80  // Size
  speed: number = 400  // Pixels/second
  
  applyInput(action: 'up' | 'down' | 'stop') {
    // Set velocity based on input
    if (action === 'up') this.vy = -this.speed     // Negative = up
    if (action === 'down') this.vy = this.speed    // Positive = down
    if (action === 'stop') this.vy = 0             // Stop moving
  }
  
  getState() {
    return {
      id: this.id,
      x: this.x,
      y: this.y,
      width: this.width,
      height: this.height
    }
  }
}
```

**Connection to other files:**
- Used by: `GameEngine` (owns them), `physics.ts` (receives as parameters)
- Part of: `GameState` (reported by `getState()`)

---

### 6. `renderer.ts` - The Drawing Code

**Location:** `frontend/game/renderer.ts`

**What it does:**
- Takes the **game state** (from GameEngine)
- Draws everything on the **canvas**:
  - Ball (circle)
  - Paddles (rectangles)
  - Score (text)
  - Game status text (e.g., "Player 2 Wins!")
- Uses **interpolation** for smooth motion

**Why it's needed:**
- **Separates drawing from logic**
  - Logic: GameEngine (what should happen)
  - Drawing: renderer.ts (how to display it)
  - Benefits: Can change visuals without touching game logic
- **Canvas 2D API is complex**, better to hide it in one place

**Important Concept: Interpolation**

The renderer doesn't just draw current position. It **estimates in-between positions**:

```typescript
function render(state: GameState, alpha: number) {
  // alpha: 0.0 to 1.0 (how far we are into next physics tick)
  
  // Ball smooth movement: interpolate previous → current
  const interpolatedX = state.ball.prevX + (state.ball.x - state.ball.prevX) * alpha
  const interpolatedY = state.ball.prevY + (state.ball.y - state.ball.prevY) * alpha
  
  // Draw at interpolated position (smoother than jumping)
  ctx.fillStyle = 'white'
  ctx.beginPath()
  ctx.arc(interpolatedX, interpolatedY, state.ball.radius, 0, Math.PI * 2)
  ctx.fill()
}
```

**Why interpolation matters:**

Without interpolation:
- 60 Hz physics tick updates
- Visual updates only when physics changes
- Your eyes see 60 FPS with jumpy motion

With interpolation:
- 60 Hz physics tick updates
- Renderer draws 240+ FPS (on 240 Hz monitor)
- Between physics ticks, renderer estimates position
- Eyes see smooth motion at monitor refresh rate

**Key functions:**

```typescript
class Renderer {
  constructor(canvas: HTMLCanvasElement) {
    this.ctx = canvas.getContext('2d')
  }
  
  render(gameState: GameState, alpha: number) {
    // Clear canvas
    this.ctx.fillStyle = 'black'
    this.ctx.fillRect(0, 0, 800, 600)
    
    // Draw ball (with interpolation)
    this.drawBall(gameState.ball, alpha)
    
    // Draw paddles
    this.drawPaddle(gameState.paddles[0])
    this.drawPaddle(gameState.paddles[1])
    
    // Draw score
    this.drawScore(gameState.score)
    
    // Draw status text if game ended
    if (gameState.status === 'finished') {
      this.drawGameOver(gameState.winner)
    }
  }
  
  private drawBall(ball: BallState, alpha: number) {
    // Interpolate position
    const x = ball.prevX + (ball.x - ball.prevX) * alpha
    const y = ball.prevY + (ball.y - ball.prevY) * alpha
    
    // Draw circle
    this.ctx.fillStyle = 'white'
    this.ctx.beginPath()
    this.ctx.arc(x, y, ball.radius, 0, Math.PI * 2)
    this.ctx.fill()
  }
  
  private drawPaddle(paddle: PaddleState) {
    // Draw rectangle
    this.ctx.fillStyle = 'white'
    this.ctx.fillRect(paddle.x, paddle.y, paddle.width, paddle.height)
  }
  
  private drawScore(score: number[]) {
    // Draw text
    this.ctx.fillStyle = 'white'
    this.ctx.font = '30px Arial'
    this.ctx.fillText(score[0].toString(), 200, 50)   // Left side
    this.ctx.fillText(score[1].toString(), 600, 50)   // Right side
  }
}
```

**Connection to other files:**
- Called by: `LocalGame`
- Receives from: `LocalGame` (game state + alpha)
- No state of its own (pure drawing)

---

## 🔄 Complete Data Flow (One Frame)

Here's exactly what happens when you play the game:

```
1. BROWSER: requestAnimationFrame fires (e.g., 60 times/second)
   └─ calls: game.vue → localGame.update()

2. LOCALGAME: Measure time since last frame
   └─ deltaTime = 0.0167 seconds (16.67 ms)
   └─ accumulator += 0.0167

3. LOCALGAME: Check if enough time for physics tick
   └─ while (accumulator >= 0.01667) {

4. GAMEENGINE: update(0.01667, {p1: 'up', p2: 'stop'})
   ├─ Tell paddles: apply input
   │  ├─ paddle[0].applyInput('up') → vy = -400
   │  └─ paddle[1].applyInput('stop') → vy = 0
   │
   ├─ Physics calculations:
   │  ├─ ball = moveBall(ball, 0.01667)
   │  │  └─ ball.x += ball.vx * 0.01667
   │  │  └─ ball.y += ball.vy * 0.01667
   │  │
   │  ├─ ball = bounceWalls(ball)
   │  │  └─ if (ball.y < 0) vy *= -1
   │  │
   │  ├─ if (collidesWithPaddle(ball, paddle[0]))
   │  │  └─ ball = resolvePaddleCollision(...)
   │  │
   │  └─ const scorer = checkScore(ball)
   │     └─ if (ball.x < 0) return 2 (player 2 scored)
   │
   ├─ Update game state:
   │  ├─ if (scorer) score[scorer-1]++
   │  └─ if (score[0] >= 11) status = 'finished'
   │
   └─ }  // end while loop (might tick multiple times if frame slow)

5. LOCALGAME: Calculate interpolation amount
   └─ alpha = accumulator / fixedDeltaTime
   └─ alpha = 0.008 / 0.01667 = 0.48

6. RENDERER: render(gameState, 0.48)
   ├─ Clear canvas (black)
   ├─ Draw ball at interpolated position
   │  └─ x = ballPrevX + (ballX - ballPrevX) * 0.48
   ├─ Draw paddles
   ├─ Draw score
   ├─ Draw status text if needed
   └─ All visible at ~60fps on canvas

7. BROWSER: Display canvas on screen

8. BROWSER: Wait for next frame (~16.67 ms)
   └─ Go back to step 1
```

---

## 🎯 Key Concepts Summary

### Separation of Concerns (Why files are separate)

| File | Job | Why |
|------|-----|-----|
| game.vue | Vue container | Route/DOM integration |
| LocalGame | Timing | Fixed timestep, accumulator |
| GameEngine | Rules | Referee (enforce game logic) |
| physics.ts | Math | Pure calculations, reusable |
| Ball/Paddle | Data | Type safety, bundled state |
| renderer.ts | Drawing | Canvas API complexity, interpolation |

**Benefit:** Each file can be understood independently. If ball physics is wrong, look at `physics.ts`. If rendering looks jerky, look at `LocalGame` accumulator.

### Fixed Timestep Pattern

**Problem:** Physics on fast PC runs at 300 FPS, slow phone at 30 FPS
**Solution:** Always calculate physics at fixed rate (60 Hz), accumulate time between frames

```
Consistent physics regardless of frame rate
```

### Interpolation for Smooth Motion

**Problem:** Physics ticks 60 times/sec, but rendering happens 240+ times/sec on fast monitors
**Solution:** Estimate in-between positions for drawing

```
Smooth visuals that take advantage of high refresh rate monitors
```

### Pure Functions in physics.ts

**Pattern:** Input parameters, return new values, never mutate or have side effects

**Benefit:** 
- Easy to test
- Easy to reuse (same code in Python backend)
- Easy to predict (same input = same output always)

---

## 🚀 How to Extend This

Want to add a feature? Here's where it goes:

| Feature | File |
|---------|------|
| Change ball speed, paddle speed, canvas size | `physics.ts` constants |
| Change when game ends (not 11 points) | `GameEngine.ts` in `update()` |
| Add sound effects | `renderer.ts` (call audio API) |
| Change colors, fonts | `renderer.ts` in drawing functions |
| Add power-ups | `GameEngine.ts` (new status), `physics.ts` (new function) |
| Save game history | `game.vue` or `LocalGame.ts` (after game ends) |
| Change controls (not WASD) | `game.vue` in keyboard handlers |

---

## 🔗 How This Connects to Backend

When you build **online multiplayer** (Week 3):

```
┌──────────────────────┐
│ Current Local Game   │
├──────────────────────┤
│ game.vue → LocalGame │
│   → GameEngine       │
│   → physics.ts       │
│   → renderer.ts      │
└──────────────────────┘
         ↓ (Soon)
┌──────────────────────────────────┐
│ Online Multiplayer Architecture  │
├──────────────────────────────────┤
│ game.vue → OnlineGame ←WebSocket │
│   (receives game state)           │
│   → renderer.ts (same)            │
│                                   │
│ Backend: GameEngine (Python version)
│   runs on server                  │
│   sends state to all clients      │
│   ← physics.ts (Python version)   │
└──────────────────────────────────┘
```

The **game logic** (GameEngine, physics) moves to the server (Python).
The **rendering** stays on client (the same TypeScript code).
The **input** flows: game.vue → WebSocket → server.

---

## 💡 Quick Reference

**To understand a bug:**
1. Is it a **logic bug** (wrong score, paddles move wrong)? → Check `GameEngine.ts`
2. Is it a **physics bug** (ball doesn't bounce right)? → Check `physics.ts`
3. Is it a **rendering bug** (drawing looks wrong)? → Check `renderer.ts`
4. Is it a **timing bug** (motion looks jerky)? → Check `LocalGame.ts` accumulator
5. Is it an **input bug** (controls don't work)? → Check `game.vue` keyboard handlers

**To add a feature:**
1. Decide which layer: logic? physics? drawing?
2. Find that file
3. Add code following existing patterns
4. Update related files if needed (usually just GameEngine.ts)

---

## 🎓 Real-World Game Development

This architecture matches **professional game engines**:
- **Unreal Engine / Unity:** Same separation (logic, physics, rendering)
- **Game loops:** Fixed timestep is standard
- **Interpolation:** Pro games use it too
- **Pure physics functions:** Standard practice

You're learning real patterns used in AAA game development!

