# Reconnection Spec (W3-GAME-02)

This document defines how the online Pong match should behave when a player leaves, disconnects, reconnects, or opens duplicate sockets.

Consumers:
- `BACK-team`
- `FRONT-team`

Source documents:
- `docs/game/ws_events_spec.md`
- `docs/game/authority_model.md`
- `docs/game/game_state_schema.md`

---

## Scope

This spec covers:
- explicit leave flow
- unexpected disconnect flow
- reconnect within grace period
- reconnect failure / timeout behavior
- duplicate connection handling
- room cleanup rules

This spec does not cover:
- rematch flow
- server restart recovery
- multi-process room synchronization
- spectator reconnect behavior

---

## Terms

| Term | Meaning |
|---|---|
| explicit leave | Player intentionally sends `{"type":"leave"}` |
| unexpected disconnect | Socket closes without a `leave` event |
| resume | Optional reconnect metadata in `connect.resume` used to restore the same player slot |
| grace period | Time window where a disconnected player may reconnect before losing |
| replacement | A resumed connection takes over from an older socket for the same user |
| auto-resume | A disconnected player reconnects with the same auth token and `resume: null` |

Current timing values:
- handshake timeout: `5s`
- disconnect grace period: `10s`

---

## Core rules

### 1. Explicit leave

If a player intentionally leaves:
- client sends `leave`
- server removes that player from the room
- remaining player wins immediately
- server emits:
  - `disconnect` with `reason: "leave"`
  - `match_end` with `reason: "left_match"`

Example:

```json
{
  "type": "match_end",
  "winner": 2,
  "final_score": [3, 2],
  "reason": "left_match"
}
```

### 2. Unexpected disconnect

If a socket closes without `leave`:
- server marks that player disconnected
- server stops the active game loop
- server sends `disconnect` to the remaining player with `reason: "socket_closed"`
- server starts a `10s` reconnect grace timer

Example:

```json
{
  "type": "disconnect",
  "player_number": 1,
  "reason": "socket_closed"
}
```

### 3. Reconnect during grace period

If the disconnected player reconnects before the `10s` timer expires:
- client opens a new socket to the same `/ws/game/<room_id>/`
- client sends `connect`
- `resume` may be either a valid resume payload or `null`
- server restores the same player slot
- server cancels the disconnect timeout
- server sends `join` with `resumed: true`
- server sends the latest authoritative `state`
- if both players are connected again and the match is not finished, the game loop resumes

Current implementation note:
- if the previous session is already disconnected, auth token identity is enough to restore it
- `resume.last_tick` and `resume.player_number` are still accepted, but they are optional for reconnecting a disconnected session

Auto-resume example:

```json
{
  "type": "connect",
  "token": "<auth_token>",
  "resume": null
}
```

Resume example:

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

Join response:

```json
{
  "type": "join",
  "player_number": 1,
  "connected_players": 2,
  "room_status": "playing",
  "resumed": true,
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

### 4. Reconnect timeout

If the disconnected player does not return before the grace period ends:
- server removes the disconnected player session
- remaining player wins by forfeit
- server emits `match_end` with `reason: "disconnect_timeout"`

Example:

```json
{
  "type": "match_end",
  "winner": 2,
  "final_score": [4, 4],
  "reason": "disconnect_timeout"
}
```

### 5. Duplicate same-user connections

The same authenticated user must not control two live sockets in the same room at the same time.

Rule:
- second connection without `resume` -> reject
- second connection with `resume` -> replace the old socket

Duplicate without resume:

```json
{
  "type": "error",
  "code": "DUPLICATE_CONNECTION",
  "message": "This player is already connected. Use resume to replace the current socket."
}
```

Resume replacement behavior:
- old socket is closed
- new socket keeps the same player slot
- backend continues using the new socket for future events

### 6. Invalid resume

Resume is only valid when:
- payload is `null` or an object
- `resume.last_tick`, if present, is a non-negative integer
- `resume.player_number`, if present, is `1` or `2`
- if `resume` is an object, an existing session for that user already exists in the room
- if `player_number` is provided, it matches the existing slot

Reconnect rule:
- a disconnected player may reconnect with `resume: null`
- a connected player still needs `resume` to replace their live socket

Otherwise server sends:

```json
{
  "type": "error",
  "code": "INVALID_RESUME",
  "message": "Resume requested but no existing session was found for this room."
}
```

### 7. Handshake timeout

Socket open is not enough. The client must send `connect` quickly after opening the socket.

Rule:
- if no valid `connect` arrives within `5s`, server sends `HANDSHAKE_TIMEOUT` and closes the socket

Example:

```json
{
  "type": "error",
  "code": "HANDSHAKE_TIMEOUT",
  "message": "Connect handshake timed out."
}
```

### 8. Room cleanup

Rooms are in-memory only.

Rule:
- room code must already exist in the registry before WebSocket connect
- the first successful WebSocket attach creates the live in-memory `GameRoom` for that existing room code
- room stays alive while it still has player sessions
- when all players are removed, the live `GameRoom` instance is detached from the registry
- the registry entry itself is retained until TTL expiry so the same code cannot silently create a fresh match on reload
- finished rooms are kept in a finished state and reject new joins until expiry

---

## Client requirements

Frontend should keep these values available for reconnect when possible:
- `room_id`
- auth token
- last received `tick`
- assigned `player_number`

Frontend should:
- send `leave` before intentional navigation away from the match
- treat `disconnect` with `reason: "socket_closed"` as recoverable
- attempt reconnect during the `10s` grace period
- prefer sending resume metadata when available, but allow auth-only reconnect with `resume: null`
- stop gameplay input after `match_end`
- avoid opening a second active socket without `resume`

Recommended minimal UI states:
- `connecting`
- `waiting`
- `playing`
- `disconnected`
- `finished`
- `error`

---

## Backend requirements

Backend should:
- keep the server as the only authority for game state
- pause the game loop when a player disconnects unexpectedly
- resume the loop only after both players are connected again
- reject malformed resume attempts
- allow a disconnected player to auto-resume with the same auth token even if `resume` is `null`
- always emit a final `match_end` when a match ends
- detach empty live rooms while retaining room registry state until expiry

---

## Decision summary

| Case | Expected result |
|---|---|
| Player sends `leave` | Opponent wins, `reason = "left_match"` |
| Socket closes unexpectedly | Grace timer starts, `disconnect` is emitted |
| Player reconnects within `10s` | Same slot restored, latest `state` resent |
| Player does not resume in time | Opponent wins, `reason = "disconnect_timeout"` |
| Same user opens second socket without `resume` | Reject with `DUPLICATE_CONNECTION` |
| Disconnected user reconnects with `resume: null` | Auto-resume same slot and continue |
| Same user reconnects with `resume` while old socket is still live | Replace old socket and continue |
