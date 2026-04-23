# API Guide (Standards + Current Endpoints)

This is the main API reference for frontend integration.
It combines API standards and the list of currently implemented routes.

## 1) Core Rules

### Base Path and Versioning

- Main API base: `/api/v1`
- Health endpoint is currently unversioned: `/api/health`
- Breaking API changes should use a new version path (example: `/api/v2`)

### Request Rules

- No trailing slash on endpoints (use `/api/v1/friends`, not `/api/v1/friends/`)
- Default content type: JSON
- Some endpoints also support multipart/form-data (example: profile avatar upload)

### Authentication

- Protected routes use DRF token auth
- Header format: `Authorization: Token <token>`

### Response Style

- Uses Django REST Framework default response patterns
- Success responses return resource-shaped JSON (no custom global envelope)
- Validation errors are field-based

Success example:

```json
{
  "id": 123,
  "username": "player1",
  "email": "player1@example.com"
}
```

Validation error example:

```json
{
  "email": ["Enter a valid email address."],
  "password": ["Ensure this field has at least 8 characters."]
}
```

Auth error example:

```json
{
  "detail": "Invalid credentials"
}
```

### Status Codes

- `200 OK`: successful read/update/action
- `201 Created`: created
- `204 No Content`: successful delete/remove/cancel
- `400 Bad Request`: validation or invalid transition
- `401 Unauthorized`: missing/invalid auth
- `403 Forbidden`: authenticated but not allowed
- `404 Not Found`: resource missing
- `409 Conflict`: conflict (not currently used in all endpoints)
- `429 Too Many Requests`: throttled
- `500 Internal Server Error`: unhandled error

### Pagination

- DRF page-number style: `?page=1`
- Default page size: `20` (`PAGE_SIZE = 20`)
- Paginated response shape:

```json
{
  "count": 150,
  "next": "/api/v1/resource?page=2",
  "previous": null,
  "results": []
}
```

## 2) Implemented Endpoints

| Area | Method | Path | Detailed Doc |
|---|---|---|---|
| Health | `GET` | `/api/health` | `docs/api/health.md` |
| Auth | `POST` | `/api/v1/auth/signup` | `docs/api/auth.md` |
| Auth | `POST` | `/api/v1/auth/login` | `docs/api/auth.md` |
| Auth | `POST` | `/api/v1/auth/logout` | `docs/api/auth.md` |
| Profile | `GET` | `/api/v1/profile/me` | `docs/api/profile.md` |
| Profile | `PATCH` | `/api/v1/profile/me` | `docs/api/profile.md` |
| Profile | `GET` | `/api/v1/users/search` | `docs/api/profile.md` |
| Profile | `GET` | `/api/v1/users/<id>` | `docs/api/profile.md` |
| Friends | `GET` | `/api/v1/friends` | `docs/api/friends.md` |
| Friends | `POST` | `/api/v1/friends` | `docs/api/friends.md` |
| Chat | `GET` | `/api/v1/messages` | `docs/api/chat.md` |
| Chat | `POST` | `/api/v1/messages` | `docs/api/chat.md` |
| Stats | `GET` | `/api/v1/stats/leaderboard` | `docs/api/stats.md` |
| Stats | `GET` | `/api/v1/stats/history` | `docs/api/stats.md` |
| Stats | `GET` | `/api/v1/stats/summary` | `docs/api/stats.md` |

## 3) Not Implemented Yet

No API route is registered yet for:

- Game (`apps/game/views.py` is still placeholder)
- Other future tickets in `docs/latest_plan.md` not yet wired in `backend/core/urls.py`
