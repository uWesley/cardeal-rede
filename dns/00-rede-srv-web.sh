#!/usr/bin/env bash
# ==============================================================================
# dns/00-rede-srv-web.sh — Configura IP estático (192.168.50.10/24) na srv-web
# ==============================================================================
set -euo pipefail

if [[ "${EUID}" -ne 0 ]]; then
  echo "ERRO: Execute este script como root (sudo bash 00-rede-srv-web.sh)." >&2
  exit 1
fi

log() {
  printf '[rede-srv-web] %s\n' "$*"
}

# 1. Desativar gerenciamento de rede do cloud-init
mkdir -p /etc/cloud/cloud.cfg.d
cat > /etc/cloud/cloud.cfg.d/99-disable-network-config.cfg <<'EOF'
network: {config: disabled}
EOF

# 2. Detectar interface Ethernet principal automaticamente
LAN_IF="$(ip -o link show | awk -F': ' '$2 != "lo" && $2 ~ /^(en|eth)/ {print $2; exit}' | cut -d'@' -f1)"
if [[ -z "${LAN_IF}" ]]; then
  LAN_IF="$(ip -o link show | awk -F': ' '$2 != "lo" {print $2; exit}' | cut -d'@' -f1)"
fi
if [[ -z "${LAN_IF}" ]]; then
  echo "ERRO: Nenhuma interface de rede encontrada." >&2
  exit 1
fi

# Se BIND9 (named) ainda não estiver ativo em 192.168.50.10:53, usa DNS público temporário
# (systemd-resolved já escuta em 127.0.0.53:53, portanto verificamos o serviço named).
if systemctl is-active --quiet named 2>/dev/null && ss -tuln 2>/dev/null | grep -q '192\.168\.50\.10:53 '; then
  DNS_LIST="[192.168.50.10]"
else
  DNS_LIST="[8.8.8.8, 1.1.1.1]"
fi

mkdir -p /var/backups/netplan
find /etc/netplan -maxdepth 1 -type f -name '*.yaml' ! -name '01-cardeal-srv-web.yaml' -exec mv -f {} /var/backups/netplan/ \;

cat > /etc/netplan/01-cardeal-srv-web.yaml <<EOF
network:
  version: 2
  renderer: networkd
  ethernets:
    ${LAN_IF}:
      addresses:
        - 192.168.50.10/24
      routes:
        - to: default
          via: 192.168.50.1
      nameservers:
        search: [cardeal.local]
        addresses: ${DNS_LIST}
EOF
chmod 600 /etc/netplan/01-cardeal-srv-web.yaml
netplan apply

log "IP estático 192.168.50.10/24 configurado na interface ${LAN_IF} (DNS=${DNS_LIST})."
