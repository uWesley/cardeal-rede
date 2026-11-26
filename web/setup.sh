#!/usr/bin/env bash
# ==============================================================================
# web/setup.sh — Instala e configura o Apache2 para www.cardeal.local na srv-web
# ==============================================================================
set -euo pipefail

if [[ "${EUID}" -ne 0 ]]; then
  echo "ERRO: Execute este script como root (sudo bash setup.sh)." >&2
  exit 1
fi

export DEBIAN_FRONTEND=noninteractive
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

log() {
  printf '[web] %s\n' "$*"
}

apt-get update -qq
apt-get install -y -qq apache2 ufw

mkdir -p /var/www/cardeal
install -m 0644 "${SCRIPT_DIR}/index.html" /var/www/cardeal/index.html
chown -R www-data:www-data /var/www/cardeal

install -m 0644 "${SCRIPT_DIR}/cardeal.conf" /etc/apache2/sites-available/cardeal.conf

a2dissite 000-default.conf >/dev/null 2>&1 || true
a2ensite cardeal.conf >/dev/null

apache2ctl configtest
systemctl enable apache2
systemctl restart apache2

ufw allow 22/tcp >/dev/null
ufw allow 80/tcp >/dev/null
ufw --force enable >/dev/null

log "Apache2 ativo servindo http://www.cardeal.local e http://cardeal.local."
