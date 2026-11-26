#!/usr/bin/env bash
# ==============================================================================
# dhcp/setup.sh — Instala e configura o isc-dhcp-server na VM gw
# ==============================================================================
set -euo pipefail

if [[ "${EUID}" -ne 0 ]]; then
  echo "ERRO: Execute este script como root (sudo bash setup.sh)." >&2
  exit 1
fi

export DEBIAN_FRONTEND=noninteractive
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

log() {
  printf '[dhcp] %s\n' "$*"
}

# Detectar interface da LAN (192.168.50.1)
LAN_IF="$(ip -o -4 addr show | awk '$4 ~ /^192\.168\.50\.1\// {print $2; exit}')"
if [[ -z "${LAN_IF}" ]]; then
  echo "ERRO: Interface com IP 192.168.50.1 não encontrada. Execute gateway/setup.sh antes." >&2
  exit 1
fi
log "Interface LAN detectada: ${LAN_IF}"

apt-get update -qq
apt-get install -y -qq isc-dhcp-server

cat > /etc/default/isc-dhcp-server <<EOF
INTERFACESv4="${LAN_IF}"
INTERFACESv6=""
EOF

install -m 0644 "${SCRIPT_DIR}/dhcpd.conf" /etc/dhcp/dhcpd.conf

dhcpd -t -cf /etc/dhcp/dhcpd.conf
systemctl enable isc-dhcp-server
systemctl restart isc-dhcp-server

log "Servidor DHCP ativo na interface ${LAN_IF} (faixa 192.168.50.100-200)."
systemctl --no-pager --full status isc-dhcp-server | sed -n '1,12p'
