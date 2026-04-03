# WebSocket Events Spec (W1-GAME-02)

Used by Week 3 when the game goes online. Defined here so frontend and backend agree on the contract before implementation.

---

## Direction conventions

| Term | Meaning |
|---|---|
| C→S | Client sends to server |
| S→C | Server broadcasts to all clients in the room |

---

## Client → Server events

### `input`
Sent every time a key is pressed or released. Do not send on every frame — only on state change.

```json
{
  "type": "input",
  "action": "paddle_up" | "paddle_down" | "paddle_stop"
}
```

| Field | Type | Values |
|---|---|---|
| `type` | string | `"input"` |
| `action` | string | `"paddle_up"`, `"paddle_down"`, `"paddle_stop"` |

---

### `ping`
Sent by client to measure round-trip latency.

```json
{
  "type": "ping",
  "timestamp": 1709295600000
}
```

| Field | Type | Description |
|---|---|---|
| `timestamp` | number | Client's `Date.now()` at send time |

---

## Server → Client events

### `game_state`
Broadcast by server at every tick (60 Hz). Clients use this to update rendering.

```json
{
  "type": "game_state",
  "tick": 1024,
  "ball": { "x": 412.5, "y": 290.1, "vx": 320.0, "vy": -145.0 },
  "paddles": [
    { "id": 1, "y": 245.0 },
    { "id": 2, "y": 310.5 }
  ],
  "score": [3, 2],
  "status": "playing"
}
```

| Field | Type | Description |
|---|---|---|
| `tick` | number | Monotonically increasing server tick counter |
| `ball` | object | Ball position and velocity |
| `paddles` | array | Current y position for each paddle (x is fixed) |
| `score` | [number, number] | `[p1_score, p2_score]` |
| `status` | string | `"playing"`, `"scored"`, `"finished"` |

---

### `score`
Emitted once immediately when a point is scored (in addition to the next `game_state`).

```json
{
  "type": "score",
  "scorer": 1,
  "score": [4, 2]
}
```

| Field | Type | Description |
|---|---|---|
| `scorer` | 1 \| 2 | Which player scored |
| `score` | [number, number] | Updated score after this point |

---

### `game_over`
Emitted once when a player reaches 11 points.

```json
{
  "type": "game_over",
  "winner": 1,
  "final_score": [11, 7]
}
```

---

### `pong`
Response to client's `ping`.

```json
{
  "type": "pong",
  "timestamp": 1709295600000
}
```

The client computes RTT as `Date.now() - timestamp`.

---

### `error`
Sent to a single client when their message was invalid.

```json
{
  "type": "error",
  "code": "INVALID_ACTION",
  "message": "Unknown action value"
}
```

---

## Notes

- All messages are JSON strings over a single WebSocket connection.
- The server does not echo `input` messages back.
- Clients must tolerate receiving `game_state` ticks out of order (discard stale ticks using `tick` field).
- `game_state` is the authoritative source — clients never trust their own local prediction as truth (see `authority_model.md`).
