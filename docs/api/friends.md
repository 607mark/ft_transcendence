# Friends API

## Endpoints

- `GET /api/v1/friends`
- `POST /api/v1/friends`
- Discovery helper: `GET /api/v1/users/search`
- Token required for both
- Header: `Authorization: Token <token>`
- No trailing slash

## GET /api/v1/friends

Returns three lists:

- `friends` (accepted friendships)
- `incoming` (requests sent to me)
- `outgoing` (requests I sent)

For user discovery before sending a request, use:

- `GET /api/v1/users/search?q=<term>&limit=10`

### Success

- `200 OK`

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

## Online Status

- `is_online = true` if friend `last_seen_at` is within last 5 minutes.
- Current user `last_seen_at` is touched on `GET /api/v1/friends` and `POST /api/v1/friends`.
- To reduce write load, `last_seen_at` is updated at most once every 60 seconds per user.

## POST /api/v1/friends

Single action endpoint for friend state transitions.

### Request body

```json
{
  "action": "request",
  "user_id": 2
}
```

or

```json
{
  "action": "request",
  "username": "bob"
}
```

Rules:

- `action` must be one of: `request`, `accept`, `reject`, `cancel`, `remove`
- Provide exactly one target: `user_id` or `username`
- `username` is trimmed and cannot be blank
- Target cannot be yourself

## Action Matrix

| Action | Current relation with target | Result | Response |
|---|---|---|---|
| `request` | no relation | creates pending request | `201 {"status":"pending"}` |
| `request` | outgoing pending exists | no change | `400 {"detail":"Request already sent."}` |
| `request` | incoming pending exists | auto-accept incoming request | `200 {"status":"accepted"}` |
| `request` | already accepted (either direction) | no change | `400 {"detail":"Already friends."}` |
| `request` | rejected relation exists | re-opens/sends pending | `200 {"status":"pending"}` or `201 {"status":"pending"}` |
| `accept` | incoming pending exists | accept | `200 {"status":"accepted"}` |
| `accept` | already accepted | no change | `400 {"detail":"Already friends."}` |
| `accept` | otherwise | no change | `400 {"detail":"No pending request to accept."}` |
| `reject` | incoming pending exists | reject | `200 {"status":"rejected"}` |
| `reject` | otherwise | no change | `400 {"detail":"No pending request to reject."}` |
| `cancel` | outgoing pending exists | cancel outgoing request | `204 No Content` |
| `cancel` | otherwise | no change | `400 {"detail":"No outgoing request to cancel."}` |
| `remove` | accepted friendship exists | remove friendship | `204 No Content` |
| `remove` | otherwise | no change | `400 {"detail":"Not friends."}` |

## Common Errors

- Missing both target fields:

```json
{
  "non_field_errors": ["Provide exactly one of user_id or username."]
}
```

- Sending both target fields:

```json
{
  "non_field_errors": ["Provide exactly one of user_id or username."]
}
```

- Empty username:

```json
{
  "username": ["Username cannot be empty."]
}
```

- Self target:

```json
{
  "detail": "Cannot target yourself."
}
```

- Missing target user:

```json
{
  "detail": "User not found."
}
```

- Missing or invalid token:

```json
{
  "detail": "Authentication credentials were not provided."
}
```
