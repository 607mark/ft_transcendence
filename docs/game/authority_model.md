# Authority Model Decision (W1-GAME-04)

## Decision: Server-Authoritative

The server owns all game state. Clients only send inputs. The server runs the physics loop and broadcasts state to all clients.

---

## Why server-authoritative

| Concern				|Server-authoritative					| Client-authoritative		|
|-----------------------|---------------------------------------|---------------------------|
| Cheating prevention	|Server validates everything			|Any client can fake state	|
| Consistency 			|Single source of truth 				|Clients can diverge		|
| Reconnection 			|Server holds state, client resyncs		|State is lost				|
| Complexity 			|Medium									|Low (Week 1-2 only)		|

Online Pong where both players must agree on ball position makes server-authority mandatory. A cheating client could otherwise teleport their paddle or freeze the ball.

---

## How it works (Week 3+)

```
Client 1 (browser)				Server (Django Channels)		Client 2 (browser)
─────────────────				────────────────────────		 ─────────────────
keyboard event
  │
  ▼
send {type:"input",				──────────────────────►			receive input
	  action:"paddle_up"}											│
																▼
																apply to paddle state
																run physics tick
																compute new state
																	│
receive state  ◄──────────────────────────────────── 		broadcast to room
render with interp
																	▼
																receive state
																render with interp
```

---

## Week 1-2 exception: local game

The local 1v1 game (W1-GAME-05, W2-GAME-01) runs entirely in the browser with no server. This is an **intentional temporary deviation** — the `GameEngine` class written for local play is **the same code that gets copied to Python** in Week 3.

```
Week 1-2 (local):   Browser  →  GameEngine.ts  →  Renderer
Week 3+ (online):   Browser  →  WebSocket  →  Django GameEngine  →  WebSocket  →  Renderer
													 ↑
											 same logic, Python port
```

---

## Client rendering strategy

Clients receive `state` at 60 Hz but render at their native refresh rate (60/120/144 Hz). To avoid jitter:

- **Interpolation**: Render positions are interpolated between the previous and current physics state using `alpha = accumulator / FIXED_STEP`.
- **No prediction for Week 3 MVP**: clients render only confirmed server state, not predicted state. Latency compensation (client-side prediction + server reconciliation) is out of scope for the MVP.

See `ws_events_spec.md` for tick ordering and `interpolation_spec.md` for render smoothing and stale packet handling.

---

## Summary

| Question | Answer |
|---|---|
| Who runs physics? | Server (Week 3+), Browser (Week 1-2 local only) |
| Who resolves collisions? | Server |
| What does the client send? | Only `input` events |
| What does the client render? | Server-broadcast `state` (interpolated) |
| Can a client cheat? | No — server ignores position data from clients |
