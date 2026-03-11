# Chat API

## Endpoints

- `GET /api/v1/messages`
- `POST /api/v1/messages`
- Token required for both
- Header: `Authorization: Token <token>`
- No trailing slash

This endpoint is for direct (1:1) chat.

## GET /api/v1/messages

Fetch conversation history with one target user.

### Query params

- `user_id` (required, integer, min `1`)

### Request example

```bash
curl -k -i "https://localhost/api/v1/messages?user_id=2" \
  -H "Authorization: Token TOKEN_VALUE"
```

### Success

- If no direct thread exists yet:

```json
{
  "thread_id": null,
  "messages": []
}
```

- If thread exists:

```json
{
  "thread_id": 8,
  "messages": [
    {
      "id": 8,
      "thread_id": 8,
      "sender": {
        "id": 33,
        "username": "alice"
      },
      "content": "hello",
      "created_at": "2026-03-11T16:39:40.622236Z"
    }
  ]
}
```

Messages are ordered oldest -> newest (`created_at`, then `id`).

## POST /api/v1/messages

Create a direct message to one target user.
If direct thread does not exist, backend creates it automatically.

### Body

```json
{
  "user_id": 2,
  "content": "Hey there"
}
```

Rules:

- `user_id` is required (integer, min `1`)
- `content` is required, max `280` chars
- content cannot be only whitespace
- cannot message yourself

### Success

- `201 Created`

```json
{
  "id": 18,
  "thread_id": 8,
  "sender": {
    "id": 33,
    "username": "alice"
  },
  "content": "Hey there",
  "created_at": "2026-03-11T16:40:12.000000Z"
}
```

## Common Errors

- Missing token:

```json
{
  "detail": "Authentication credentials were not provided."
}
```

- Missing `user_id` on GET:

```json
{
  "user_id": ["This field is required."]
}
```

- Target user not found:

```json
{
  "detail": "User not found."
}
```

- Self target:

```json
{
  "detail": "Cannot message yourself."
}
```

- Empty message:

```json
{
  "content": ["Message cannot be empty."]
}
```

- Too long (`> 280` chars):

```json
{
  "content": ["Ensure this field has no more than 280 characters."]
}
```

