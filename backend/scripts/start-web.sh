#!/usr/bin/env sh
# Production entrypoint for PaaS hosts (Railway/Render/Fly), where the separate
# `migrate` compose service does not exist and migrations must run at boot.
#
# Set as the service's start command:
#   sh scripts/start-web.sh
#
# NOTE: this is safe only because the deployment is pinned to a single
# instance. With multiple replicas, concurrent migrate runs can race — move
# migrations to a release phase before scaling out. See CHANNEL_LAYERS in
# core/settings.py, which carries the same single-instance constraint.
set -e

python manage.py migrate --noinput

# Railway/Render inject the port to bind; fall back to the compose port.
exec daphne -b 0.0.0.0 -p "${PORT:-8000}" core.asgi:application
