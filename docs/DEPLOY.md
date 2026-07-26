# Production deploy — Vercel (frontend) + self-hosted backend

The Nuxt SPA is built and served by Vercel. The Django/Daphne backend runs in
Docker on a self-hosted Mac Mini, reached through a Cloudflare Tunnel.
`docker-compose.yml` at the repo root still works unchanged for local
development — none of this replaces it.

## Architecture

```
browser ──┬─ https://<app>.vercel.app          static SPA (ssr: false)
          │     └─ /api/*, /media/*  ──rewrite──┐
          │                                     │
          └─ wss://transcendence.deblish.com/ws/*
                                                │
                        Cloudflare ──► cloudflared ──► Caddy ──► Django
                                       (outbound)      (:80)     (:8000)
```

HTTP is proxied by Vercel rewrites so the browser sees a single origin — that
is why there is **no CORS setup** and why the ~35 `fetch('/api/...')` call
sites were left untouched. **Vercel rewrites cannot proxy WebSockets**, so the
game socket addresses the backend directly via `NUXT_PUBLIC_BACKEND_ORIGIN`.

Why the frontend is not self-hosted: the Nuxt build is the heaviest step in the
stack, and the host has 8 GB of RAM shared with other services. Vercel does
that build on its own infrastructure and serves the result from a CDN.

## Hard constraint: exactly one backend instance

No `CHANNEL_LAYERS` was configured, so Channels fell back to
`InMemoryChannelLayer` — game rooms live in the process heap. Two players on
different replicas would join *different* rooms and never see each other.

**Never scale `web` beyond one replica.** `core/settings.py` now states this
explicitly and provides a `REDIS_URL` escape hatch; using it also requires
adding `channels-redis` to `requirements.txt` and moving `migrate` out of
`scripts/start-web.sh` into a release step.

## Host layout

Service definitions live outside this repo, on the host:

```
/Users/mini/public-container/
├── caddy/          Caddyfile + compose   — internal router, only ingress
├── cloudflared/    compose + .env        — public ingress (token tunnel)
└── transcendence/  compose + .env + src/ — this repo, cloned into src/
```

All projects share an external Docker network:

```sh
docker network create edge
```

## Backend bring-up

```sh
cd /Users/mini/public-container/transcendence
git clone <repo-url> src
cp .env.example .env      # then fill it in — see below
docker compose up -d --build
docker compose exec web python manage.py createsuperuser
```

`scripts/start-web.sh` runs `migrate` and then binds Daphne to `$PORT`
(default 8000). The repo's `nginx` service is deliberately unused here — Caddy
replaces it — and the `frontend` service is unused because Vercel serves it.

### Environment

| Variable | Value |
|---|---|
| `DJANGO_SECRET_KEY` | freshly generated, never the dev value |
| `DEBUG` | `False` |
| `DJANGO_SERVE_MEDIA` | `True` — no nginx here, so Django serves uploads |
| `DJANGO_MEDIA_ROOT` | `/data/media` (named volume) |
| `DJANGO_ALLOWED_HOSTS` | `transcendence.deblish.com,<app>.vercel.app` |
| `DJANGO_CSRF_TRUSTED_ORIGINS` | `https://transcendence.deblish.com,https://<app>.vercel.app` |

> **The Vercel host must appear in `DJANGO_ALLOWED_HOSTS`.** `core/asgi.py`
> wraps the socket router in `AllowedHostsOriginValidator`, which checks the
> WebSocket `Origin` header — and that origin is the Vercel domain. Omit it and
> every game connection is rejected while the rest of the site works fine,
> which is a confusing failure to debug.

## Frontend (Vercel)

1. Import the repo, **Root Directory: `frontend`**.
2. Environment variable:

   | Variable | Value |
   |---|---|
   | `NUXT_PUBLIC_BACKEND_ORIGIN` | `https://transcendence.deblish.com` |

   > Consumed at **build time** — it is baked into the prerendered
   > `index.html`, not read at runtime. Changing it requires a redeploy.

3. `frontend/vercel.json` hardcodes the backend URL in its rewrite
   destinations. Vercel does not interpolate environment variables there, so
   that URL must be literal.

## Cloudflare Tunnel

Dashboard-managed (token) tunnel. In Zero Trust → Networks → Tunnels, create a
tunnel, put its token in `cloudflared/.env` as `TUNNEL_TOKEN=`, then add a
public hostname `transcendence.deblish.com` → `http://caddy:80`.

Constraints worth remembering:

- **Subdomains stay one level deep.** Cloudflare's free Universal SSL covers
  `deblish.com` and `*.deblish.com`, but wildcards do not cascade —
  `a.b.deblish.com` needs paid Advanced Certificate Manager.
- **Never route video through the tunnel.** Cloudflare's Service-Specific Terms
  require a paid product to serve video via their CDN. Plex and Immich playback
  use Tailscale instead.
- Nothing may bind `:443` on the host — Tailscale owns it. Caddy listens on
  `:80` internally and `127.0.0.1:8080` for local/tailnet access.

## Verifying

```sh
curl https://transcendence.deblish.com/api/health   # 200
curl https://<app>.vercel.app/api/health            # 200 — proves the rewrite
```

In the browser:

- `/game` → a local match starts with **no backend** (`LocalGame`). This is the
  fallback that keeps the demo usable even if the API is down.
- Sign up, upload an avatar, then redeploy — the avatar must survive. A 404
  means `DJANGO_MEDIA_ROOT` is not on the `media` volume.
- Open an online room in two browsers; both must land in the *same* room.
  Different rooms means more than one `web` replica is running.
