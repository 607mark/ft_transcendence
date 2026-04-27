# Game Architecture & Authority Model

## Core Principle: Server-Authoritative

For online multiplayer, the game operates on a strict **server-authoritative** model. The backend server owns and computes all game state. Clients act merely as "dumb" terminals that send input commands and render the state broadcasted by the server.

### Key Benefits
- **Cheating Prevention:** Clients cannot fake positions, teleport paddles, or modify ball trajectory. The server exclusively resolves physics and validates all actions.
- **State Consistency:** Both players see a coherent, synchronized view derived from a single source of truth.
- **Reconnection Resilience:** Because the true state lives in server memory, a disconnected client can transparently reconnect and instantly resume rendering the current game state.

---

## Online Mode Architecture

```text
Client 1 (browser)                Server (Django Channels)        Client 2 (browser)
─────────────────                 ────────────────────────         ─────────────────
keyboard event
  │
  ▼
send {type:"input",               ──────────────────────►         receive input
      action:"paddle_up"}                                           │
                                                                    ▼
                                                                apply to paddle state
                                                                run physics tick
                                                                compute new state
                                                                    │
receive state  ◄────────────────────────────────────        broadcast to room
render with interp                                                  │
                                                                    ▼
                                                                receive state
                                                                render with interp
```

---

## Local Game Architecture

The local 1v1 game mode operates entirely within the browser without a server connection. To guarantee identical game feel across both modes, the TypeScript `GameEngine` class used for local play is structurally identical to the Python engine powering the server backend.

```text
Local mode:   Browser  →  GameEngine.ts  →  Renderer
Online mode:  Browser  →  WebSocket  →  Django GameEngine  →  WebSocket  →  Renderer
                                                     ↑
                                             same logic, Python port
```

---

## Client Rendering Strategy

To ensure fluid visuals despite network latency and discrete server ticks (60 Hz), clients apply specific rendering techniques decoupled from the physics logic:

- **Interpolation:** Render positions are continuously interpolated between the previous and current physics state. 
  - For local play, `alpha = accumulator / FIXED_STEP`. 
  - For online play, `alpha` is calculated dynamically based on the elapsed time since the last authoritative state arrived.
- **No Client-Side Prediction:** To guarantee perfect consistency without rubber-banding, clients render *only* confirmed server state. Latency compensation via prediction and reconciliation is intentionally omitted to maintain deterministic synchronization.

For detailed implementations, see:
- `ws_events_spec.md` for tick ordering and network payload structures.
- `interpolation_spec.md` for exact render smoothing algorithms.
- `reconnection_spec.md` for grace period and socket recovery handling.

---

## Summary

| Component | Responsibility / Flow |
|---|---|
| **Physics execution** | Server (Online mode), Browser (Local mode) |
| **Collision resolution** | Server |
| **Client transmission** | Only discrete `input` events |
| **Client rendering** | Interpolation of server-broadcast `state` snapshots |
| **Anti-cheat guarantee**| Server strictly ignores unverified layout/position data from clients |
