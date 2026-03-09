# API Curl Manual

Base URL (nginx): `https://localhost`  
Local dev server (runserver): `http://127.0.0.1:8000`

Notes:
- Endpoints **do not** use trailing slashes.
- For local nginx with self-signed TLS, use `-k` with curl.
- Token auth header: `Authorization: Token <token>`.
- Media files (`/media/...`) are not served by nginx yet. Access avatar URLs via the Django dev server (`http://127.0.0.1:8000/media/...`) or add an nginx `/media/` location.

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
    "avatar_url": "https://<host>/media/avatars/user_10/<uuid>.png",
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
- Uploaded files are stored **inside the Docker container** at `/app/media/` because there is no bind-mount.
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
