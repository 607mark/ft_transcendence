# Profile API

## Endpoint

- `GET /api/v1/profile/me`
- `PATCH /api/v1/profile/me`
- `GET /api/v1/users/search`
- `GET /api/v1/users/<id>` (public)
- `POST /api/v1/presence/ping`
- Token required for:
  - `GET /api/v1/profile/me`
  - `PATCH /api/v1/profile/me`
  - `GET /api/v1/users/search`
  - `POST /api/v1/presence/ping`
- For authenticated endpoints only, use header: `Authorization: Token <token>`
- No trailing slash

## GET /api/v1/profile/me

Returns current user and profile data.
If profile does not exist, backend creates it.

### Success

- `200 OK`

```json
{
  "id": 1,
  "username": "alice",
  "email": "alice@example.com",
  "is_staff": false,
  "profile": {
    "display_name": "Alice",
    "bio": "Hello",
    "avatar_url": "https://localhost/media/avatars/user_1/abc123.png",
    "last_seen_at": "2026-03-10T17:00:00Z"
  }
}
```

## PATCH /api/v1/profile/me

Partial update.
Accepted body types:

- `application/json`
- `multipart/form-data`
- `application/x-www-form-urlencoded`

### JSON example

```json
{
  "display_name": "Alice",
  "bio": "Hello"
}
```

Validation notes:

- `display_name` is trimmed before save
- whitespace-only `display_name` clears the field
- `bio` must be `2000` characters or less

### Avatar upload example (multipart)

Use field name `avatar`.

### Delete avatar

Set avatar to null:

```json
{
  "avatar": null
}
```

### Success

- `200 OK`
- Response shape is same as `GET /api/v1/profile/me`

## Avatar Rules

- Max size: 2 MB
- Allowed formats: PNG, JPG/JPEG, WEBP
- Max dimensions: 1024 x 1024

## Common Errors

- `400 Bad Request` for invalid field values or invalid avatar file
- `401 Unauthorized` when token is missing or invalid

## GET /api/v1/users/search

Authenticated user search endpoint for profile discovery.

### Query params

- `q` required, trimmed search string
- `limit` optional, default `10`, max `20`

Search matches:

- `username__icontains`
- `profile.display_name__icontains`

Search results:

- exclude the current authenticated user
- use the same public profile payload shape as `GET /api/v1/users/<id>`

### Success

- `200 OK`

```json
[
  {
    "id": 2,
    "username": "bob",
    "display_name": "Bob",
    "bio": "Ready for a match",
    "avatar_url": "https://localhost/media/avatars/user_2/xyz789.png",
    "last_seen_at": "2026-04-22T10:30:00Z",
    "is_online": true
  }
]
```

### Common Errors

- `400 Bad Request` when `q` is blank
- `401 Unauthorized` when token is missing or invalid

## GET /api/v1/users/<id>

Returns a public profile view for the requested user.
No authentication required.

Presence fields are scoped:

- unauthenticated requests get `last_seen_at: null` and `is_online: null`
- authenticated requests receive real presence values

### Success

Authenticated request:

- `200 OK`

```json
{
  "id": 2,
  "username": "bob",
  "display_name": "Bob",
  "bio": "Ready for a match",
  "avatar_url": "https://localhost/media/avatars/user_2/xyz789.png",
  "last_seen_at": "2026-04-22T10:30:00Z",
  "is_online": true
}
```

Anonymous request:

- `200 OK`

```json
{
  "id": 2,
  "username": "bob",
  "display_name": "Bob",
  "bio": "Ready for a match",
  "avatar_url": "https://localhost/media/avatars/user_2/xyz789.png",
  "last_seen_at": null,
  "is_online": null
}
```

### Common Errors

- `404 Not Found` when the user does not exist

## POST /api/v1/presence/ping

Authenticated heartbeat endpoint used to refresh `last_seen_at`.

### Request

- `POST /api/v1/presence/ping`
- Token required
- Empty body

### Success

- `204 No Content`
