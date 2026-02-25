# API Standards (v1)

## Base Path and Versioning
- All endpoints are under: `/api/v1`.
- Breaking changes require a new version path (e.g., `/api/v2`).

## Response Format

### Success Response
```json
{
  "success": true,
  "data": { "...": "..." },
  "meta": { "request_id": "abc123" }
}
```

### Error Response
```json
{
  "success": false,
  "error": {
    "code": "AUTH_INVALID",
    "message": "Email or password is incorrect",
    "fields": {
      "email": "Unknown email"
    }
  },
  "meta": { "request_id": "abc123" }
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
- Query params: `?page=1&limit=20`
- Response meta example:
```json
"meta": { "page": 1, "limit": 20, "total": 150 }
```

## Authentication
- Protected endpoints require auth.
- Token or session mechanism will be documented once chosen.

## Validation Errors
- Field-level errors go in `error.fields`.
- Example:
```json
{
  "success": false,
  "error": {
    "code": "VALIDATION_ERROR",
    "message": "Validation failed",
    "fields": {
      "email": "Invalid email format",
      "password": "Too short"
    }
  }
}
```
