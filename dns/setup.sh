#!/usr/bin/env bash
# ==============================================================================
# dns/setup.sh — Instala e configura o BIND9 (zona cardeal.local) na srv-web
# ==============================================================================
set -euo pipefail

if [[ "${EUID}" -ne 0 ]]; then
  echo "ERRO: Execute este script como root (sudo bash setup.sh)." >&2
  exit 1
fi

export DEBIAN_FRONTEND=noninteractive
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

log() {
  printf '[dns] %s\n' "$*"
}

bash "${SCRIPT_DIR}/00-rede-srv-web.sh"

apt-get update -qq
apt-get install -y -qq bind9 bind9utils dnsutils ufw curl git

install -m 0644 "${SCRIPT_DIR}/named.conf.options" /etc/bind/named.conf.options
install -m 0644 "${SCRIPT_DIR}/named.conf.local" /etc/bind/named.conf.local
install -m 0644 "${SCRIPT_DIR}/db.cardeal.local" /etc/bind/db.cardeal.local

named-checkconf
named-checkzone cardeal.local /etc/bind/db.cardeal.local

systemctl enable named
systemctl restart named

# Fixar DNS da própria srv-web exclusivamente no BIND9 local após o serviço subir
if [[ -f /etc/netplan/01-cardeal-srv-web.yaml ]]; then
  sed -i 's/addresses: \[192\.168\.50\.10, 8\.8\.8\.8\]/addresses: [192.168.50.10]/' /etc/netplan/01-cardeal-srv-web.yaml
  netplan apply
fi

ufw allow 22/tcp >/dev/null
ufw allow 53 >/dev/null
ufw --force enable >/dev/null

log "BIND9 ativo e validado para cardeal.local."
dig +short @192.168.50.10 www.cardeal.local
