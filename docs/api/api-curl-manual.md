# API Curl Manual

Base URL (nginx): `https://localhost`  
Local dev server (runserver): `http://127.0.0.1:8000`

Notes:
- Endpoints **do not** use trailing slashes.
- For local nginx with self-signed TLS, use `-k` with curl.
- Token auth header: `Authorization: Token <token>`.
- Media files (`/media/...`) are served directly by nginx from `/app/media` (bind-mounted from `./backend/media`).
- Saved game settings affect local matches immediately and are snapshotted into newly created online rooms.

---

**Health**
```bash
curl -k -i https://localhost/api/health
```

---

## Auth

**Signup**
```bash
curl -k -i -X POST https://localhost/api/v1/auth/signup \
  -H "Content-Type: application/json" \
  -d '{"username":"alice","email":"alice@example.com","password":"Passw0rd!"}'
```

Expected success (201):
```json
{
  "token": "TOKEN_VALUE",
  "user": { "id": 1, "username": "alice", "email": "alice@example.com" }
}
```

Common errors:
- Missing or invalid fields (400):
```json
{
  "email": ["Enter a valid email address."],
  "password": ["This field is required."]
}
```
- Username or email already exists (400):
```json
{ "detail": "Username or email already exists" }
```
- Password policy violations (400):
```json
{ "password": ["This password is too common."] }
```

**Login (email + password)**
```bash
curl -k -i -X POST https://localhost/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email":"alice@example.com","password":"Passw0rd!"}'
```

Expected success (200):
```json
{
  "token": "TOKEN_VALUE",
  "user": { "id": 1, "username": "alice", "email": "alice@example.com" }
}
```

Common errors:
- Invalid credentials (401):
```json
{ "detail": "Invalid credentials" }
```
- Throttled (429):
```json
{ "detail": "Request was throttled. Expected available in 60 seconds." }
```

**Logout (token required)**
```bash
curl -k -i -X POST https://localhost/api/v1/auth/logout \
  -H "Authorization: Token TOKEN_VALUE"
```

Expected success: `204 No Content`

If missing/invalid token (401):
```json
{ "detail": "Authentication credentials were not provided." }
```

---

## Profile

Notes:
- There is no separate "create profile" endpoint. A profile is created on signup, or lazily on first GET.
- Updates are partial via PATCH. Deleting the avatar is done by setting `avatar` to null.

**Get profile (token required)**
```bash
curl -k -i https://localhost/api/v1/profile/me \
  -H "Authorization: Token TOKEN_VALUE"
```

Expected success (200):
```json
{
  "id": 1,
  "username": "alice",
  "email": "alice@example.com",
  "profile": {
    "display_name": "Alice",
    "bio": "Hello",
    "avatar": null,
    "avatar_url": "https://<host>/media/avatars/user_<user_id>/<uuid>.<ext>",
    "last_seen_at": null
  }
}
```

**Update profile (JSON)**
```bash
curl -k -i -X PATCH https://localhost/api/v1/profile/me \
  -H "Authorization: Token TOKEN_VALUE" \
  -H "Content-Type: application/json" \
  -d '{"display_name":"Alice","bio":"Hello"}'
```

**Update profile (multipart + avatar upload)**
```bash
curl -k -i -X PATCH https://localhost/api/v1/profile/me \
  -H "Authorization: Token TOKEN_VALUE" \
  -F "avatar=@/Users/<your-username>/Pictures/avatar.png" \
  -F "display_name=Alice"
```

Notes:
- Uploaded files are written to `/app/media/` in the container and persisted via bind-mount at `./backend/media`.
- To see the file in the container:
  ```bash
  docker compose exec django-web ls -la /app/media/avatars/user_<id>
  ```

**Upload validation tests**
```bash
# Invalid type (should 400)
curl -k -i -X PATCH https://localhost/api/v1/profile/me \
  -H "Authorization: Token TOKEN_VALUE" \
  -F "avatar=@/path/to/avatar.gif"

# Too large (should 400)
curl -k -i -X PATCH https://localhost/api/v1/profile/me \
  -H "Authorization: Token TOKEN_VALUE" \
  -F "avatar=@/path/to/large-file.png"
```

**Delete avatar (JSON)**
```bash
curl -k -i -X PATCH https://localhost/api/v1/profile/me \
  -H "Authorization: Token TOKEN_VALUE" \
  -H "Content-Type: application/json" \
  -d '{"avatar": null}'
```

If missing/invalid token (401):
```json
{ "detail": "Authentication credentials were not provided." }
```

---

## Friends

Notes:
- Endpoint: `GET /api/v1/friends` and `POST /api/v1/friends`
- One action endpoint for state changes: `request`, `accept`, `reject`, `cancel`, `remove`
- Provide exactly one target: `user_id` or `username`
- Online rule: `is_online=true` when `last_seen_at` is within last 5 minutes

**Search users before sending a request (token required)**
```bash
curl -k "https://localhost/api/v1/users/search?q=ali&limit=10" \
  -H "Authorization: Token TOKEN_VALUE"
```

Expected success (200):
```json
[
  {
    "id": 2,
    "username": "alicia",
    "display_name": "Alice Bob",
    "bio": "Ready for a match",
    "avatar_url": "https://localhost/media/avatars/user_2/xyz789.png",
    "last_seen_at": "2026-04-22T10:30:00Z",
    "is_online": true
  }
]
```

**Get friends/incoming/outgoing (token required)**
```bash
curl -k -i https://localhost/api/v1/friends \
  -H "Authorization: Token TOKEN_VALUE"
```

Expected success (200):
```json
{
  "friends": [
    {
      "id": 2,
      "username": "bob",
      "display_name": "Bob",
      "avatar_url": "https://localhost/media/avatars/user_2/abc123.png",
      "last_seen_at": "2026-03-11T10:25:30Z",
      "is_online": true
    }
  ],
  "incoming": [],
  "outgoing": []
}
```

**Send friend request by username**
```bash
curl -k -i -X POST https://localhost/api/v1/friends \
  -H "Authorization: Token TOKEN_VALUE" \
  -H "Content-Type: application/json" \
  -d '{"action":"request","username":"bob"}'
```

Valid success responses:
- `201 {"status":"pending"}`
- `200 {"status":"accepted"}` (when Bob already sent pending request to you)
- `200 {"status":"pending"}` (when reopening a previous relation row)

**Send friend request by user_id**
```bash
curl -k -i -X POST https://localhost/api/v1/friends \
  -H "Authorization: Token TOKEN_VALUE" \
  -H "Content-Type: application/json" \
  -d '{"action":"request","user_id":2}'
```

**Accept incoming request**
```bash
curl -k -i -X POST https://localhost/api/v1/friends \
  -H "Authorization: Token TOKEN_VALUE" \
  -H "Content-Type: application/json" \
  -d '{"action":"accept","user_id":2}'
```
Expected success: `200 {"status":"accepted"}`

**Reject incoming request**
```bash
curl -k -i -X POST https://localhost/api/v1/friends \
  -H "Authorization: Token TOKEN_VALUE" \
  -H "Content-Type: application/json" \
  -d '{"action":"reject","user_id":2}'
```
Expected success: `200 {"status":"rejected"}`

**Cancel outgoing request**
```bash
curl -k -i -X POST https://localhost/api/v1/friends \
  -H "Authorization: Token TOKEN_VALUE" \
  -H "Content-Type: application/json" \
  -d '{"action":"cancel","user_id":2}'
```
Expected success: `204 No Content`

**Remove friend (unfriend)**
```bash
curl -k -i -X POST https://localhost/api/v1/friends \
  -H "Authorization: Token TOKEN_VALUE" \
  -H "Content-Type: application/json" \
  -d '{"action":"remove","user_id":2}'
```
Expected success: `204 No Content`

Common errors:
- Already friends:
```json
{ "detail": "Already friends." }
```
- Request already sent:
```json
{ "detail": "Request already sent." }
```
- No incoming request to accept:
```json
{ "detail": "No pending request to accept." }
```
- No incoming request to reject:
```json
{ "detail": "No pending request to reject." }
```
- No outgoing request to cancel:
```json
{ "detail": "No outgoing request to cancel." }
```
- Not friends on remove:
```json
{ "detail": "Not friends." }
```
- Target user not found:
```json
{ "detail": "User not found." }
```
- Cannot target self:
```json
{ "detail": "Cannot target yourself." }
```
- Invalid target payload:
```json
{ "non_field_errors": ["Provide exactly one of user_id or username."] }
```
- Blank username:
```json
{ "username": ["Username cannot be empty."] }
```
- Missing token:
```json
{ "detail": "Authentication credentials were not provided." }
```

---

## Stats

**Summary**
```bash
curl -k "https://localhost/api/v1/stats/summary" \
  -H "Authorization: Token TOKEN_VALUE"
```

Notes:
- token required
- returns current-user totals, progress, and achievements
- progression target advances in `5`-win steps

Expected success (200):
```json
{
  "wins": 7,
  "losses": 8,
  "total_matches": 15,
  "online_matches": 10,
  "tournament_matches": 5,
  "progress": {
    "current": 7,
    "target": 10
  },
  "achievements": [
    {
      "key": "first_match",
      "label": "First Match",
      "description": "Win one online match.",
      "unlocked": true
    }
  ]
}
```

**Leaderboard**
```bash
curl -k "https://localhost/api/v1/stats/leaderboard?mode=all&limit=10"
curl -k "https://localhost/api/v1/stats/leaderboard?mode=online&limit=10"
curl -k "https://localhost/api/v1/stats/leaderboard?mode=tournament&limit=10"
```

Notes:
- `mode` supports `all`, `online`, and `tournament`
- only persisted matches are counted
- local/offline matches are not included
- see `docs/api/stats.md` for response details

Expected success (200):
```json
{
  "mode": "all",
  "count": 2,
  "results": [
    {
      "user_id": 7,
      "username": "alice",
      "wins": 5,
      "losses": 1,
      "win_rate": 0.833,
      "last_match_at": "2026-04-21T12:34:56Z"
    }
  ]
}
```

**Match history**
```bash
curl -k "https://localhost/api/v1/stats/history?mode=all&limit=10" \
  -H "Authorization: Token TOKEN_VALUE"
curl -k "https://localhost/api/v1/stats/history?mode=online&limit=10" \
  -H "Authorization: Token TOKEN_VALUE"
curl -k "https://localhost/api/v1/stats/history?mode=tournament&limit=10" \
  -H "Authorization: Token TOKEN_VALUE"
```

Notes:
- token required
- returns the current logged-in user's recent persisted matches
- see `docs/api/stats.md` for response details

---

## Tournaments

Full API details:
- `docs/api/tournaments.md`

**Create or reuse a tournament match room**
```bash
curl -k -i -X POST https://localhost/api/v1/tournaments/matches/41/room \
  -H "Authorization: Token TOKEN_VALUE"
```

Expected success:
- `201 Created` when a new room is allocated
- `200 OK` when an open/active room for that tournament match already exists

**List tournaments**
```bash
curl -k -i https://localhost/api/v1/tournaments
```

**Create tournament (admin token required)**
```bash
curl -k -i -X POST https://localhost/api/v1/tournaments \
  -H "Authorization: Token ADMIN_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"name":"Weekend Cup","min_players":4,"max_players":8,"start_mode":"manual","seed_mode":"join_order"}'
```

**Register current user**
```bash
curl -k -i -X POST https://localhost/api/v1/tournaments/1/register \
  -H "Authorization: Token TOKEN_VALUE"
```

**Unregister current user**
```bash
curl -k -i -X DELETE https://localhost/api/v1/tournaments/1/register \
  -H "Authorization: Token TOKEN_VALUE"
```

**Start tournament and generate bracket (admin token required)**
```bash
curl -k -i -X POST https://localhost/api/v1/tournaments/1/start \
  -H "Authorization: Token ADMIN_TOKEN"
```

---

## Chat

Notes:
- Endpoint: `GET /api/v1/messages` and `POST /api/v1/messages`
- Direct (1:1) chat only
- `GET` requires query param `user_id`
- `POST` body requires `user_id` and `content`
- `content` max length: 280 chars
- If no direct thread exists, first successful `POST` creates it automatically

**Get messages with a user (token required)**
```bash
curl -k -i "https://localhost/api/v1/messages?user_id=2" \
  -H "Authorization: Token TOKEN_VALUE"
```

Valid success responses:
- No thread yet:
```json
{
  "thread_id": null,
  "messages": []
}
```
- Existing thread:
```json
{
  "thread_id": 8,
  "messages": [
    {
      "id": 8,
      "thread_id": 8,
      "sender": { "id": 33, "username": "alice" },
      "content": "hello",
      "created_at": "2026-03-11T16:39:40.622236Z"
    }
  ]
}
```

**Send message**
```bash
curl -k -i -X POST https://localhost/api/v1/messages \
  -H "Authorization: Token TOKEN_VALUE" \
  -H "Content-Type: application/json" \
  -d '{"user_id":2,"content":"hey there"}'
```

Expected success:
- `201 Created`
```json
{
  "id": 18,
  "thread_id": 8,
  "sender": { "id": 33, "username": "alice" },
  "content": "hey there",
  "created_at": "2026-03-11T16:40:12.000000Z"
}
```

**Conversation history check (10 messages alternating users)**
```bash
# assumes A_TOKEN/A_ID and B_TOKEN/B_ID already exist
for i in $(seq 1 10); do
  if (( i % 2 == 1 )); then
    TOKEN="$A_TOKEN"; TARGET="$B_ID"; SENDER="A"
  else
    TOKEN="$B_TOKEN"; TARGET="$A_ID"; SENDER="B"
  fi
  curl -k -sS -X POST https://localhost/api/v1/messages \
    -H "Authorization: Token $TOKEN" \
    -H "Content-Type: application/json" \
    -d "{\"user_id\":$TARGET,\"content\":\"msg_${i}_from_${SENDER}\"}" >/dev/null
done

curl -k -sS "https://localhost/api/v1/messages?user_id=$B_ID" \
  -H "Authorization: Token $A_TOKEN" | jq '.thread_id, (.messages | length)'
```

Common errors:
- Missing token:
```json
{ "detail": "Authentication credentials were not provided." }
```
- Missing `user_id` on GET:
```json
{ "user_id": ["This field is required."] }
```
- Target not found:
```json
{ "detail": "User not found." }
```
- Self target:
```json
{ "detail": "Cannot message yourself." }
```
- Empty content:
```json
{ "content": ["Message cannot be empty."] }
```
- Content too long (>280):
```json
{ "content": ["Ensure this field has no more than 280 characters."] }
```
- Missing content:
```json
{ "content": ["This field is required."] }
```

---

## Media checks (after upload)

**Confirm nginx is routing `/media/`**
```bash
docker compose exec nginx nginx -T | rg "location /media/"
```
Expected: output includes `location /media/ { ... }`.

**Confirm file exists in the Django container**
```bash
docker compose exec django-web ls -la /app/media/avatars/user_<user_id>
```
Expected: the uploaded file `<uuid>.<ext>` appears in that folder.

**Fetch the file via nginx**
```bash
curl -k -I https://localhost/media/avatars/user_<user_id>/<uuid>.<ext>
```
Expected: `HTTP/1.1 200 OK` and `Content-Type: image/...`.
If you get `404`, rebuild nginx and django-web (`docker compose up --build -d nginx django-web`) and re-upload.

---

## Game Settings

Full settings API details:
- `docs/api/game.md`

**Get current game settings**
```bash
curl -k -i https://localhost/api/v1/game/settings \
  -H "Authorization: Token TOKEN_VALUE"
```

Expected success (200):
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

**Save game settings**
```bash
curl -k -i -X PUT https://localhost/api/v1/game/settings \
  -H "Authorization: Token TOKEN_VALUE" \
  -H "Content-Type: application/json" \
  -d '{"ball_speed":360,"paddle_speed":420,"background_color":"#101820"}'
```

Notes:
- `PUT` and `PATCH` both merge the provided fields into the user's current settings.
- Valid ranges:
  - `ball_speed`: `150..600`
  - `paddle_speed`: `200..800`
- Color fields must be hex `#RRGGBB`.

---

## Game WebSocket

The online Pong API is a WebSocket endpoint, not a normal HTTP endpoint.

- Create the room first with `POST /api/v1/game/rooms`.
- Endpoint: `wss://localhost/ws/game/<room_id>/`
- First client message must be:

```json
{
  "type": "connect",
  "token": "TOKEN_VALUE",
  "resume": null
}
```

Create room example:

```bash
curl -k -i -X POST https://localhost/api/v1/game/rooms \
  -H "Authorization: Token TOKEN_VALUE"
```

Expected success (201):

```json
{
  "room_code": "AB12",
  "status": "open",
  "expires_in_seconds": 600
}
```

If the same authenticated user already has an open room, the endpoint returns that same code again with `200 OK` instead of creating a second open room.

You can use `curl` only for an upgrade handshake check:

```bash
curl -k -i \
  -H "Connection: Upgrade" \
  -H "Upgrade: websocket" \
  -H "Sec-WebSocket-Version: 13" \
  -H "Sec-WebSocket-Key: SGVsbG9Xb3JsZDEyMzQ=" \
  "https://localhost/ws/game/AB12/"
```

For real interactive testing, use the dedicated WebSocket test doc:
- `docs/api/game.md`
