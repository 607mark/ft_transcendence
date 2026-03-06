# API Standards (v1)

## Base Path and Versioning
- All endpoints are under: `/api/v1`.
- Breaking changes require a new version path (e.g., `/api/v2`).

## Response Format

We use Django REST Framework (DRF). Responses are **resource-shaped** and do not use a custom envelope.

### Success Response (example)
```json
{
  "id": 123,
  "username": "player1",
  "email": "player1@example.com"
}
```

### Error Response (DRF default)
Validation errors return a `400 Bad Request` with field errors:
```json
{
  "email": [
    "Enter a valid email address."
  ],
  "password": [
    "Ensure this field has at least 8 characters."
  ]
}
```

Authentication failures return `401 Unauthorized`:
```json
{
  "detail": "Invalid credentials"
}
```

## Status Codes
- `200 OK` - Successful GET or update
- `201 Created` - Resource created
- `204 No Content` - Successful delete
- `400 Bad Request` - Validation errors
- `401 Unauthorized` - Not authenticated
- `403 Forbidden` - Authenticated but not allowed
- `404 Not Found` - Resource missing
- `409 Conflict` - Duplicate or conflict
- `429 Too Many Requests` - Rate limit hit
- `500 Internal Server Error` - Unhandled failure

## Pagination
- Query params: `?page=1`
- Page size is fixed at `PAGE_SIZE = 20`.
- Response example:
```json
{
  "count": 150,
  "next": "/api/v1/resource?page=2",
  "previous": null,
  "results": [ ... ]
}
```

## Authentication
- Protected endpoints require token auth.
- Send header: `Authorization: Token <token>`.

## Validation Errors
- Field-level errors are returned directly by DRF (see Error Response example above).
