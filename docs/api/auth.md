# Auth API

## Common

- Endpoints:
  - `POST /api/v1/auth/signup`
  - `POST /api/v1/auth/login`
  - `POST /api/v1/auth/logout`
- No trailing slash
- Body format: JSON

## Signup

### Request

- `POST /api/v1/auth/signup`
- No auth required

```json
{
  "username": "alice",
  "email": "alice@example.com",
  "password": "Passw0rd!"
}
```

### Success

- `201 Created`

```json
{
  "token": "TOKEN_VALUE",
  "user": {
    "id": 1,
    "username": "alice",
    "email": "alice@example.com",
    "is_staff": false
  }
}
```

### Notes

- `username` is trimmed
- `email` is trimmed and lowercased
- `password` must pass Django password validation

### Common Errors

- `400 Bad Request` for validation errors (missing fields, duplicate username/email, weak password)

## Login

### Request

- `POST /api/v1/auth/login`
- No auth required

```json
{
  "email": "alice@example.com",
  "password": "Passw0rd!"
}
```

### Success

- `200 OK`

```json
{
  "token": "TOKEN_VALUE",
  "user": {
    "id": 1,
    "username": "alice",
    "email": "alice@example.com",
    "is_staff": false
  }
}
```

### Common Errors

- `401 Unauthorized`

```json
{
  "detail": "Invalid credentials"
}
```

- `429 Too Many Requests` (anonymous throttle from DRF settings)

## Logout

### Request

- `POST /api/v1/auth/logout`
- Token required
- Header: `Authorization: Token <token>`
- Empty body

### Success

- `204 No Content`

### Common Errors

- `401 Unauthorized` when token is missing or invalid
