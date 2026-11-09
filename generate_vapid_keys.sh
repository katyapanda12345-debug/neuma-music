#!/bin/sh
set -eu
command -v openssl >/dev/null 2>&1 || { echo "Se requiere openssl" >&2; exit 1; }
mkdir -p secrets
chmod 700 secrets
umask 077
openssl ecparam -name prime256v1 -genkey -noout -out secrets/vapid-private.pem
PUB=$(openssl ec -in secrets/vapid-private.pem -pubout -outform DER 2>/dev/null | tail -c 65 | openssl base64 -A | tr '+/' '-_' | tr -d '=')
[ -f .env ] || cp .env.example .env
if grep -q '^VAPID_PUBLIC_KEY=' .env; then
  sed "s|^VAPID_PUBLIC_KEY=.*|VAPID_PUBLIC_KEY=$PUB|" .env > .env.tmp && mv .env.tmp .env
else
  printf '\nVAPID_PUBLIC_KEY=%s\n' "$PUB" >> .env
fi
chmod 600 .env secrets/vapid-private.pem
echo "Claves VAPID listas en .env y secrets/. Edita también APP_DOMAIN y NEUMA_ADMIN_PASSWORD antes de publicar."
