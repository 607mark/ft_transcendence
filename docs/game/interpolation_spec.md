# Interpolation Spec (W3-GAME-01)

This document defines how the frontend should render the authoritative online Pong state smoothly between server ticks.

Consumers:
- `FRONT-team`
- `BACK-team`

Related documents:
- `docs/game/game_state_schema.md`
- `docs/game/authority_model.md`
- `docs/api/game.md`

---

## Goal

The server runs physics at `60` ticks per second. Browser rendering runs at the display refresh rate (`requestAnimationFrame`).

Interpolation exists to avoid visible jumpiness between server snapshots.

Rule:
- backend stays authoritative
- frontend never predicts score, collisions, or winner
- frontend only interpolates positions between the previous and current authoritative state

---

## Required state fields

The WebSocket `state` payload already includes the fields needed for interpolation:

- `tick`
- `ball.prevX`
- `ball.prevY`
- `ball.x`
- `ball.y`
- `paddles[i].prevY`
- `paddles[i].y`

These come from the backend engine and must stay present in the `state` event.

---

## Rendering model

### 1. Fixed server tick

- tick rate: `60 Hz`
- tick duration: `1000 / 60 = 16.667 ms`

### 2. Variable browser render rate

Frontend renders on every animation frame.

Typical browser rates:
- `60 Hz`
- `120 Hz`
- `144 Hz`

### 3. Interpolation factor

On every render frame, compute:

```ts
const TICK_MS = 1000 / 60
const elapsedSinceState = now - lastStateReceivedAt
const alpha = Math.max(0, Math.min(1, elapsedSinceState / TICK_MS))
```

`alpha` meaning:
- `0` -> render at previous position
- `1` -> render at current authoritative position

---

## What gets interpolated

### Ball

```ts
renderX = lerp(ball.prevX, ball.x, alpha)
renderY = lerp(ball.prevY, ball.y, alpha)
```

### Paddles

```ts
renderPaddleY = lerp(paddle.prevY, paddle.y, alpha)
```

### What does not get interpolated

These should use the latest authoritative value directly:
- `score`
- `status`
- `winner`
- `next_serve`

---

## Reference formula

```ts
function lerp(a: number, b: number, alpha: number): number {
  return a + (b - a) * alpha
}
```

---

## Frontend algorithm

Recommended online render flow:

### On WebSocket `state`

1. Reject stale packets:

```ts
if (incoming.tick <= currentTick) return
```

2. Store:
- latest state payload
- `currentTick = incoming.tick`
- `lastStateReceivedAt = performance.now()`

### On `requestAnimationFrame`

1. Compute `alpha`
2. Render:
- ball using `prevX/prevY -> x/y`
- paddles using `prevY -> y`
3. Keep score/status/winner from the current authoritative state

---

## No extrapolation in MVP

For Week 3 MVP:
- do not predict future ball position
- do not continue movement past `alpha = 1`
- do not simulate missing server ticks on the client

If the next state arrives late:
- clamp `alpha` to `1`
- render the latest known state as-is

This avoids client/server divergence.

---

## Reconnect interaction

After reconnect:
- accept the fresh authoritative `state`
- reset interpolation timing from the new packet
- do not try to blend old pre-disconnect state into the resumed state

Practical rule:
- when `join.resumed === true`, treat the next `state` packet as the new interpolation baseline

---

## State-specific behavior

### `waiting`
- no motion expected
- render latest state directly

### `playing`
- full interpolation enabled

### `scored`
- keep rendering the authoritative state
- no local serve countdown logic
- wait for server snapshots

### `finished`
- stop gameplay input
- render final authoritative positions and score

---

## Minimal TypeScript example

```ts
const TICK_MS = 1000 / 60

let latestState: GameState | null = null
let currentTick = -1
let lastStateReceivedAt = 0

function onStateMessage(incoming: GameState) {
  if (incoming.tick <= currentTick) return
  latestState = incoming
  currentTick = incoming.tick
  lastStateReceivedAt = performance.now()
}

function renderFrame(now: number) {
  if (!latestState) return

  const alpha = Math.max(0, Math.min(1, (now - lastStateReceivedAt) / TICK_MS))

  const ballX = lerp(latestState.ball.prevX, latestState.ball.x, alpha)
  const ballY = lerp(latestState.ball.prevY, latestState.ball.y, alpha)
  const p1Y = lerp(latestState.paddles[0].prevY, latestState.paddles[0].y, alpha)
  const p2Y = lerp(latestState.paddles[1].prevY, latestState.paddles[1].y, alpha)

  draw(ballX, ballY, p1Y, p2Y, latestState.score)
}
```

---

## Implementation notes

- `frontend/game/renderer.ts` already accepts `alpha`
- local mode and online mode should use the same rendering interpolation idea
- online mode differs only in where the state comes from:
  - local mode: browser-owned engine
  - online mode: server-owned engine

---

## Decision summary

| Question | Decision |
|---|---|
| Source of truth | Server `state` payload |
| Interpolate what | Ball and paddle positions only |
| Interpolate score/status | No |
| Extrapolation in MVP | No |
| Stale packet handling | Drop packets with `tick <= currentTick` |
| Reconnect behavior | Reset interpolation baseline on first resumed `state` |
