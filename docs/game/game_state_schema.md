# Game State Schema

The canonical JSON structure that fully describes a game at any point in time.  
The server owns this state; clients receive it and render it.

---

## Full schema

```json
{
  "tick": 1024,
  "status": "playing",
  "winner": null,
  "score": [3, 2],
  "countdownRemaining": null,
  "ball": {
    "x": 412.5,
    "y": 290.1,
    "vx": 320.0,
    "vy": -145.0,
    "prevX": 409.8,
    "prevY": 292.5,
    "radius": 8
  },
  "paddles": [
    { "id": 1, "x": 20,  "y": 245.0, "prevY": 244.0, "width": 12, "height": 80 },
    { "id": 2, "x": 768, "y": 310.5, "prevY": 308.0, "width": 12, "height": 80 }
  ]
}
```

---

## Field reference

### Top-level

| Field | Type | Description |
|---|---|---|
| `tick` | integer | Monotonic counter incremented each physics step (60/s) |
| `status` | string | `"waiting"` / `"starting"` / `"playing"` / `"scored"` / `"finished"` |
| `winner` | 1 \| 2 \| null | Set to winning player number when `status = "finished"` |
| `score` | [integer, integer] | `[p1_score, p2_score]`, both start at 0 |
| `countdownRemaining` | integer \| null | Time left in seconds before the first serve starts (`starting` state), or null otherwise. |

### `ball`

| Field | Type | Unit | Description |
|---|---|---|---|
| `x` | float | px | Horizontal center position |
| `y` | float | px | Vertical center position |
| `vx` | float | px/s | Horizontal velocity (positive = rightward) |
| `vy` | float | px/s | Vertical velocity (positive = downward) |
| `prevX` | float | px | Ball X at the start of the previous physics step |
| `prevY` | float | px | Ball Y at the start of the previous physics step |
| `radius` | integer | px | Collision and render radius. Fixed at 8. |

### `paddles[i]`

| Field | Type | Unit | Description |
|---|---|---|---|
| `id` | 1 \| 2 | — | Player identifier |
| `x` | float | px | Left edge X. Fixed per player (P1=20, P2=768). |
| `y` | float | px | Top edge Y. Changes each tick. |
| `prevY` | float | px | Paddle Y at the start of the previous physics step |
| `width` | integer | px | Fixed at 12. |
| `height` | integer | px | Fixed at 80. |

---

## Status transitions

```
waiting
  └─► starting  (countdown)
        └─► playing   (serve starts)
              ├─► scored    (point scored)
              │     └─► playing   (next serve)
              └─► finished  (score reaches 11 / player leaves)
```

---

## Notes

- `prevX`, `prevY`, and `vx` / `vy` are included in the WebSocket `state` message for interpolation and smooth rendering.
- The WebSocket `state` event uses the same snapshot shape shown above.
- TypeScript interface in `frontend/game/GameEngine.ts` must match this schema.
- Python engine in `backend/apps/game/engine/engine.py` must match this schema.
