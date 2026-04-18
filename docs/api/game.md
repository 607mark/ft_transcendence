# Game API

## Game Settings API

### Endpoints

- `GET https://localhost/api/v1/game/settings`
- `PUT https://localhost/api/v1/game/settings`
- `PATCH https://localhost/api/v1/game/settings`

Auth is required for all settings requests. The API always returns the full effective settings object.

If the user has never saved settings before, `GET` returns the built-in defaults.

Default settings:

```json
{
  "ball_speed": 300,
  "paddle_speed": 400,
  "background_color": "#0a0a0f",
  "center_line_color": "#1a1a2e",
  "paddle_color": "#e0e0f0",
  "ball_color": "#ffffff"
}
```

Allowed ranges:
- `ball_speed`: `150..600`
- `paddle_speed`: `200..800`
- color fields: hex `#RRGGBB`

`PUT` and `PATCH` both merge the provided fields into the user's current settings. Unspecified fields keep their current value (or the default if none has been saved yet).

Effect rules:
- local matches use the authenticated user's saved settings
- creating an online room snapshots the creator's current settings into that room
- all players joining the same online room receive the same room settings for rendering and authoritative gameplay speeds

### Example: load current settings

```bash
curl -k https://localhost/api/v1/game/settings \
  -H "Authorization: Token ${ALICE_TOKEN}"
```

### Example: save settings

```bash
curl -k -X PUT https://localhost/api/v1/game/settings \
  -H "Authorization: Token ${ALICE_TOKEN}" \
  -H "Content-Type: application/json" \
  -d '{
    "ball_speed": 360,
    "paddle_speed": 420,
    "background_color": "#101820",
    "ball_color": "#ffd166"
  }'
```

### Validation error example

```json
{
  "ball_color": ["This value does not match the required pattern."]
}
```

## Game WebSocket API

## Endpoint

- `POST https://localhost/api/v1/game/rooms`
- `GET wss://localhost/ws/game/<room_id>/`
- Local dev without nginx TLS: `ws://127.0.0.1:8000/ws/game/<room_id>/`
- WebSocket handshake succeeds first, then the client must send a `connect` JSON event
- `room_id` comes from the create-room API or lobby flow
- Rooms are stored in backend memory and must exist before a WebSocket client can join them
- Unknown or finished room codes are rejected; the server no longer auto-creates rooms on raw WebSocket connect

## Important note about curl

`curl` can check the HTTP upgrade handshake, but it is not practical for sending and receiving interactive WebSocket frames.

Use one of these for real testing:
- `wscat`
- `websocat`

This document uses `wscat` examples.

## Prerequisites

Create two users and log them in first.

```bash
ALICE_TOKEN="TOKEN_FOR_ALICE"
BOB_TOKEN="TOKEN_FOR_BOB"
```

Replace `TOKEN_FOR_ALICE` and `TOKEN_FOR_BOB` below with the real login tokens you got from the auth API.

## Optional: handshake-only check with curl

This only verifies that nginx/Django accepts the upgrade path. It does not drive the match.

```bash
curl -k -i \
  -H "Connection: Upgrade" \
  -H "Upgrade: websocket" \
  -H "Sec-WebSocket-Version: 13" \
  -H "Sec-WebSocket-Key: SGVsbG9Xb3JsZDEyMzQ=" \
  "https://localhost/ws/game/${ROOM_ID}/"
```

Expected result:
- `101 Switching Protocols`, or
- a proxy/backend error if websocket routing is broken

## Create a room

Create a room first with an authenticated API request:

```bash
curl -k -X POST https://localhost/api/v1/game/rooms \
  -H "Authorization: Token ${ALICE_TOKEN}"
```

Expected response:

```json
{
  "room_code": "AB12",
  "status": "open",
  "expires_in_seconds": 600
}
```

The room snapshots the creator's current game settings at creation time. Reusing an existing open room keeps that same snapshot.

If the same authenticated user already has an open room, the API returns that existing code again instead of creating a new one.

Then export the code for the WebSocket examples:

```bash
ROOM_ID="AB12"
```

## Connect player 1

Terminal A:

```bash
npx wscat -n -c "wss://localhost/ws/game/${ROOM_ID}/"
```

Then send:

```json
{"type":"connect","token":"TOKEN_FOR_ALICE","resume":null}
```

Expected server message:

```json
{
  "type": "join",
  "player_number": 1,
  "connected_players": 1,
  "room_status": "waiting",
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

## Connect player 2

Terminal B:

```bash
npx wscat -n -c "wss://localhost/ws/game/${ROOM_ID}/"
```

Then send:

```json
{"type":"connect","token":"TOKEN_FOR_BOB","resume":null}
```

Expected:
- both clients receive a `join` event for themselves
- once 2 players are connected, server starts the 60 tick/sec loop
- clients begin receiving `state` events

## Join an unknown room

If a client tries to connect to a code that does not exist, the server rejects it:

```json
{
  "type": "error",
  "code": "ROOM_NOT_FOUND",
  "message": "Room code does not exist."
}
```

If the room previously existed but is no longer joinable, the server returns:

```json
{
  "type": "error",
  "code": "ROOM_CLOSED",
  "message": "This room is no longer joinable."
}
```

## Send input

From player 1:

```json
{"type":"input","action":"paddle_up"}
```

Then:

```json
{"type":"input","action":"paddle_stop"}
```

Allowed values:
- `paddle_up`
- `paddle_down`
- `paddle_stop`

Invalid action example:

```json
{"type":"input","action":"jump"}
```

Expected error:

```json
{
  "type": "error",
  "code": "INVALID_ACTION",
  "message": "Unknown action value."
}
```

## Explicit leave -> forfeit win

From one player:

```json
{"type":"leave"}
```

Expected result for the remaining player:

```json
{
  "type": "disconnect",
  "player_number": 2,
  "reason": "leave"
}
```

Then:

```json
{
  "type": "match_end",
  "winner": 1,
  "final_score": [3, 2],
  "reason": "left_match"
}
```

## Unexpected disconnect -> 10s grace period

Close one `wscat` client without sending `leave`.

Expected on the remaining client:

```json
{
  "type": "disconnect",
  "player_number": 2,
  "reason": "socket_closed"
}
```

If the disconnected player does not reconnect within 10 seconds, the remaining player should receive:

```json
{
  "type": "match_end",
  "winner": 1,
  "final_score": [4, 4],
  "reason": "disconnect_timeout"
}
```

## Resume within grace period

Reconnect the disconnected player before the 10 second timeout:

```bash
npx wscat -n -c "wss://localhost/ws/game/${ROOM_ID}/"
```

Then send:

```json
{
  "type": "connect",
  "token": "TOKEN_FOR_BOB",
  "resume": {
    "last_tick": 1234,
    "player_number": 2
  }
}
```

Expected:

```json
{
  "type": "join",
  "player_number": 2,
  "connected_players": 2,
  "room_status": "playing",
  "resumed": true
}
```

And the server immediately sends the latest `state`.

## Duplicate connection without resume

Open a second socket for the same logged-in user while the first one is still connected, then send:

```json
{"type":"connect","token":"TOKEN_FOR_ALICE","resume":null}
```

Expected:

```json
{
  "type": "error",
  "code": "DUPLICATE_CONNECTION",
  "message": "This player is already connected. Use resume to replace the current socket."
}
```

The second socket should then be closed by the server.

## Resume replaces old socket

Open a second socket for the same user and send:

```json
{
  "type": "connect",
  "token": "TOKEN_FOR_ALICE",
  "resume": {
    "last_tick": 1234,
    "player_number": 1
  }
}
```

Expected:
- the new socket receives `join` with `"resumed": true`
- the old socket is closed
- the player keeps the same slot
- play continues from the current state

## Failure cases to check

- first message is not `connect` -> `HANDSHAKE_REQUIRED`
- missing token -> `AUTH_REQUIRED`
- invalid token -> `AUTH_INVALID`
- invalid `resume` payload -> `INVALID_RESUME`
- connect message not sent in time -> `HANDSHAKE_TIMEOUT`
- room already has two different users -> `ROOM_FULL`
- invalid JSON -> `INVALID_JSON`

## Frontend integration notes

### Expected UI states

- `connecting`: socket opened, waiting to send or confirm `connect`
- `waiting`: only one player connected, waiting for opponent
- `ready`: both players connected, game about to start
- `playing`: live match, render incoming `state` snapshots
- `disconnected`: opponent socket dropped, grace period active
- `finished`: `match_end` received, show winner and final score
- `error`: unrecoverable socket or handshake failure

### Error code handling

Suggested frontend behavior:

- `HANDSHAKE_REQUIRED`: client bug or bad socket flow, show error and reconnect fresh
- `AUTH_REQUIRED`: missing token, redirect to login
- `AUTH_INVALID`: expired/invalid token, clear auth and redirect to login
- `INVALID_RESUME`: reconnect payload is malformed or does not match an existing session, fall back to a fresh join flow
- `HANDSHAKE_TIMEOUT`: socket opened but client did not send `connect` in time, retry with a fresh connection
- `ROOM_FULL`: show room unavailable message and let user pick another room
- `INVALID_JSON`: client bug, log payload and stop retry loop
- `INVALID_ACTION`: client bug, ignore input state until corrected
- `DUPLICATE_CONNECTION`: keep the current active tab, close the new one unless this was an intentional resume flow
- `UNSUPPORTED_EVENT`: client/server contract mismatch, log and stop sending that event

### Rendering expectation

- Server is authoritative.
- Frontend should never simulate score, winner, or ball collisions for online mode.
- Frontend may interpolate movement between `state` packets for smoother rendering, but the last received server `state` is the source of truth.
- Client should discard stale `state` packets using `tick`.
- See `docs/game/interpolation_spec.md` for the exact interpolation rule and `alpha` calculation.

### Post-match behavior

- After `match_end`, stop sending gameplay input.
- Keep the player on the result screen or match screen summary until they leave manually.
- No rematch flow is defined yet.
- If `reason` is:
  - `score`: show normal match result
  - `left_match`: show that opponent left the match
  - `disconnect_timeout`: show that opponent did not reconnect in time

### Disconnect and resume UX

- On `disconnect` with `reason: "socket_closed"`, show a reconnect-waiting state for up to 10 seconds.
- If the disconnected player resumes, switch back to `playing` when `join` + fresh `state` arrive.
- If timeout expires, expect `match_end` with `reason: "disconnect_timeout"`.

### Room and start behavior

- Room ID is provided by the route or frontend flow.
- Creating a room snapshots the creator's current saved game settings into that room.
- All players in the same room use that same room settings snapshot for gameplay speeds and rendering colors.
- Reusing an existing open room for the same user does **not** refresh the snapshot.
- If the creator changes settings later, frontend should assume those changes apply only to newly created rooms, not to an already open room.
- Match starts automatically when two players are connected.
- No separate `start_match` event exists.
