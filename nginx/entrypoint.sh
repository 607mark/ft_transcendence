#!/bin/sh
set -eu

SSL_DIR=/etc/nginx/ssl
CRT="$SSL_DIR/server.crt"
KEY="$SSL_DIR/server.key"
CN="${DOMAIN_NAME:-localhost}"

echo "[entrypoint] ensure ssl dir"
mkdir -p "$SSL_DIR"

if [ ! -f "$CRT" ] || [ ! -f "$KEY" ]; then
  echo "[entrypoint] generate self-signed cert for CN=$CN"
  openssl req -x509 -nodes -newkey rsa:2048 -days 365 \
    -subj "/C=FI/ST=Helsinki/L=Helsinki/O=42/OU=student/CN=${CN}" \
    -keyout "$KEY" -out "$CRT"
  chmod 600 "$KEY"
fi

echo "[entrypoint] nginx -t"
nginx -t

echo "[entrypoint] start: $*"
exec "$@"
