# WebSocket Events Spec (W1-GAME-02)

This document defines the Week 3 WebSocket contract for the online Pong game.

Consumers:
- `BACK-team`
- `FRONT-team`

This spec also covers the Week 2 input packet requirement (`W2-GAME-02`).

---

## Direction conventions

| Term | Meaning |
|---|---|
| C→S | Client sends to server |
| S→C | Server sends to client or broadcasts to the room |

---

## Event list

| Event | Direction | Purpose |
|---|---|---|
| `connect` | C→S | Initial handshake after the socket opens |
| `join` | S→C | Join confirmation / player assignment |
| `leave` | C→S | Voluntary leave request |
| `disconnect` | S→C | Notify remaining client that a player disconnected |
| `error` | S→C | Invalid message or failed handshake |
| `input` | C→S | Paddle input command |
| `state` | S→C | Authoritative game snapshot |
| `score` | S→C | Point scored update |
| `match_end` | S→C | Final match result |

---

## Client → Server events

### `connect`

Sent immediately after the browser opens the WebSocket.

```json
{
  "type": "connect",
  "token": "<auth_token>",
  "resume": null
}
```

Reconnect example:

```json
{
  "type": "connect",
  "token": "<auth_token>",
  "resume": {
    "last_tick": 1234,
    "player_number": 1
  }
}
```

| Field | Type | Required | Description |
|---|---|---|---|
| `type` | string | yes | Must be `"connect"` |
| `token` | string | yes | Existing auth token used for player identity |
| `resume` | object \| null | yes | Resume payload for reconnect, otherwise `null` |
| `resume.last_tick` | integer | no | Last authoritative tick the client received |
| `resume.player_number` | 1 \| 2 | no | Previous player slot the client believes it had |

### `input`

Sent only when input changes. Do not send on every render frame.

```json
{
  "type": "input",
  "action": "paddle_up"
}
```

| Field | Type | Required | Values |
|---|---|---|---|
| `type` | string | yes | `"input"` |
| `action` | string | yes | `"paddle_up"`, `"paddle_down"`, `"paddle_stop"` |

### `leave`

Sent when the player intentionally leaves the room or game page.

```json
{
  "type": "leave"
}
```

| Field | Type | Required | Description |
|---|---|---|---|
| `type` | string | yes | Must be `"leave"` |

---

## Server → Client events

### `join`

Sent after a successful `connect`. Can also be used after reconnect to confirm the restored player slot.

```json
{
  "type": "join",
  "player_number": 1,
  "connected_players": 2,
  "room_status": "ready",
  "resumed": false,
  "settings": {
    "ball_speed": 300,
    "paddle_speed": 400,
    "background_color": "#0a0a0f",
    "center_line_color": "#1a1a2e",
    "paddle_color": "#e0e0f0",
    "ball_color": "#ffffff"
  }
}
```

| Field | Type | Required | Description |
|---|---|---|---|
| `type` | string | yes | Must be `"join"` |
| `player_number` | 1 \| 2 | yes | Slot assigned to this client |
| `connected_players` | integer | yes | Number of players currently connected |
| `room_status` | string | yes | `"waiting"`, `"ready"`, or `"playing"` |
| `resumed` | boolean | yes | `true` when connection was restored from `resume` |
| `settings` | object | yes | Effective room settings snapshot used for gameplay speeds and theme rendering |

### `disconnect`

Sent to the remaining client when the other player disconnects unexpectedly.

```json
{
  "type": "disconnect",
  "player_number": 2,
  "reason": "socket_closed"
}
```

| Field | Type | Required | Description |
|---|---|---|---|
| `type` | string | yes | Must be `"disconnect"` |
| `player_number` | 1 \| 2 | yes | Which player left the room |
| `reason` | string | yes | `"socket_closed"` for unexpected disconnects, or `"leave"` for an explicit exit |

### `error`

Sent when the client sends invalid data or the handshake fails.

```json
{
  "type": "error",
  "code": "INVALID_ACTION",
  "message": "Unknown action value"
}
```

| Field | Type | Required | Description |
|---|---|---|---|
| `type` | string | yes | Must be `"error"` |
| `code` | string | yes | Stable machine-readable error code |
| `message` | string | yes | Human-readable explanation |

### `state`

Authoritative game snapshot broadcast by the server. This uses the same state shape documented in `game_state_schema.md`.

```json
{
  "type": "state",
  "tick": 1234,
  "status": "playing",
  "winner": null,
  "score": [3, 2],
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
    { "id": 1, "x": 20, "y": 245.0, "prevY": 244.0, "width": 12, "height": 80 },
    { "id": 2, "x": 768, "y": 310.5, "prevY": 308.0, "width": 12, "height": 80 }
  ]
}
```

| Field | Type | Required | Description |
|---|---|---|---|
| `type` | string | yes | Must be `"state"` |
| `tick` | integer | yes | Monotonic server tick counter |
| `status` | string | yes | `"waiting"`, `"playing"`, `"scored"`, `"finished"` |
| `winner` | 1 \| 2 \| null | yes | Winning player once match is finished |
| `score` | [integer, integer] | yes | `[p1_score, p2_score]` |
| `ball` | object | yes | Full ball snapshot |
| `paddles` | array | yes | Full paddle snapshots |

### `score`

Sent once when a point is scored, before the next serve begins.

```json
{
  "type": "score",
  "scorer": 1,
  "score": [4, 2],
  "next_serve": 2
}
```

| Field | Type | Required | Description |
|---|---|---|---|
| `type` | string | yes | Must be `"score"` |
| `scorer` | 1 \| 2 | yes | Player who gained the point |
| `score` | [integer, integer] | yes | Updated score after the point |
| `next_serve` | 1 \| 2 | yes | Player who serves next |

### `match_end`

Sent once when the match ends, either by score or by forfeit.

```json
{
  "type": "match_end",
  "winner": 1,
  "final_score": [11, 7],
  "reason": "score"
}
```

| Field | Type | Required | Description |
|---|---|---|---|
| `type` | string | yes | Must be `"match_end"` |
| `winner` | 1 \| 2 | yes | Winning player |
| `final_score` | [integer, integer] | yes | Final match score |
| `reason` | string | yes | `"score"`, `"left_match"`, or `"disconnect_timeout"` |

---

## Reconnect flow

This section is summarized here for protocol completeness. See `reconnection_spec.md` for the full lifecycle rules and edge-case handling.

1. Client detects socket closure.
2. Client opens a new socket to the same room URL.
3. Client immediately sends `connect` with a `resume` object:

```json
{
  "type": "connect",
  "token": "<auth_token>",
  "resume": {
    "last_tick": 1234,
    "player_number": 1
  }
}
```

4. Server validates the token and tries to restore the same player slot.
5. If resume succeeds:
   - server sends `join` with `resumed: true`
   - server immediately sends the latest `state`
6. If resume fails:
   - server sends `error`
   - server closes the socket or forces a fresh reconnect

### Disconnect timeout behavior

- If a player closes the socket unexpectedly, the server sends `disconnect` to the remaining player and starts a `10s` reconnect grace timer.
- If the disconnected player reconnects with `connect.resume` before the timer expires, the same player slot is restored and play continues.
- If the timer expires first, the remaining player wins by forfeit and receives:

```json
{
  "type": "match_end",
  "winner": 2,
  "final_score": [3, 2],
  "reason": "disconnect_timeout"
}
```

### Duplicate connection rule

- If the same user opens a second socket **without** `resume`, the server rejects it as a duplicate connection.
- If the same user opens a second socket **with** `resume`, the server replaces the old socket, keeps the same player slot, and continues using the new connection.

---

## Notes

- The socket URL identifies the room; the `connect` event authenticates the player.
- `state` is the authoritative source of truth. Clients render it and never send positions back to the server.
- Clients should discard stale `state` packets using the `tick` field.
- `input` is the only gameplay event clients send during a live match.
