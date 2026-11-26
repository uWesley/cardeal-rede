#!/usr/bin/env bash
# ==============================================================================
# gateway/setup.sh — Configura rede, IP forwarding e NAT (MASQUERADE) na VM gw
# ==============================================================================
set -euo pipefail

if [[ "${EUID}" -ne 0 ]]; then
  echo "ERRO: Execute este script como root (sudo bash setup.sh)." >&2
  exit 1
fi

export DEBIAN_FRONTEND=noninteractive
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

log() {
  printf '[gateway] %s\n' "$*"
}

# 1. Desativar gerenciamento de rede do cloud-init
mkdir -p /etc/cloud/cloud.cfg.d
cat > /etc/cloud/cloud.cfg.d/99-disable-network-config.cfg <<'EOF'
network: {config: disabled}
EOF

# 2. Detectar automaticamente WAN_IF (rota default / NAT) e LAN_IF (Rede Interna)
WAN_IF="$(ip -4 route show default | awk '{print $5; exit}')"
if [[ -z "${WAN_IF}" ]]; then
  # Fallback: primeira interface que não seja lo e possua IP 10.0.2.x (NAT VirtualBox)
  WAN_IF="$(ip -o -4 addr show | awk '$4 ~ /^10\.0\.2\./ {print $2; exit}')"
fi
if [[ -z "${WAN_IF}" ]]; then
  WAN_IF="$(ip -o link show | awk -F': ' '$2 != "lo" {print $2; exit}' | cut -d'@' -f1)"
fi

LAN_IF=""
while IFS= read -r iface; do
  iface="${iface%%@*}"
  [[ "${iface}" == "lo" || "${iface}" == "${WAN_IF}" ]] && continue
  if [[ "${iface}" =~ ^(en|eth) ]]; then
    LAN_IF="${iface}"
    break
  fi
done < <(ip -o link show | awk -F': ' '{print $2}')

if [[ -z "${WAN_IF}" || -z "${LAN_IF}" ]]; then
  echo "ERRO: Não foi possível detectar as interfaces WAN (${WAN_IF:-?}) e LAN (${LAN_IF:-?})." >&2
  ip -o link show >&2
  exit 1
fi

log "Interfaces detectadas: WAN=${WAN_IF}, LAN=${LAN_IF}"

# 3. Configurar Netplan para WAN (DHCP NAT) e LAN (192.168.50.1/24)
mkdir -p /var/backups/netplan
find /etc/netplan -maxdepth 1 -type f -name '*.yaml' ! -name '01-cardeal-gw.yaml' -exec mv -f {} /var/backups/netplan/ \;

cat > /etc/netplan/01-cardeal-gw.yaml <<EOF
network:
  version: 2
  renderer: networkd
  ethernets:
    ${WAN_IF}:
      dhcp4: true
    ${LAN_IF}:
      addresses:
        - 192.168.50.1/24
EOF
chmod 600 /etc/netplan/01-cardeal-gw.yaml
netplan apply

# 4. Garantir pacotes básicos (git, curl, ufw)
apt-get update -qq
apt-get install -y -qq ufw curl git

# 5. Habilitar IPv4 forwarding no kernel e no UFW
install -m 0644 "${SCRIPT_DIR}/99-cardeal-forward.conf" /etc/sysctl.d/99-cardeal-forward.conf
sysctl --system >/dev/null

if grep -qE '^[#[:space:]]*net/ipv4/ip_forward=' /etc/ufw/sysctl.conf; then
  sed -i 's|^[#[:space:]]*net/ipv4/ip_forward=.*|net/ipv4/ip_forward=1|' /etc/ufw/sysctl.conf
else
  echo 'net/ipv4/ip_forward=1' >> /etc/ufw/sysctl.conf
fi

sed -i 's/^DEFAULT_FORWARD_POLICY=.*/DEFAULT_FORWARD_POLICY="ACCEPT"/' /etc/default/ufw

# 6. ORDEM CRÍTICA: ufw --force reset ANTES de inserir o bloco *nat em before.rules
log "Resetando UFW antes de inserir regra NAT..."
ufw --force reset >/dev/null

BEFORE_RULES="/etc/ufw/before.rules"
NAT_TMP="$(mktemp)"
cat > "${NAT_TMP}" <<EOF
# CARDEAL NAT
*nat
:POSTROUTING ACCEPT [0:0]
-A POSTROUTING -s 192.168.50.0/24 -o ${WAN_IF} -j MASQUERADE
COMMIT

EOF
cat "${BEFORE_RULES}" >> "${NAT_TMP}"
mv -f "${NAT_TMP}" "${BEFORE_RULES}"
chmod 640 "${BEFORE_RULES}"

# 7. Liberar SSH, DHCP na LAN e roteamento LAN -> WAN
ufw allow 22/tcp >/dev/null
ufw allow in on "${LAN_IF}" to any port 67 proto udp >/dev/null
ufw route allow in on "${LAN_IF}" out on "${WAN_IF}" >/dev/null

ufw --force enable >/dev/null
log "Gateway configurado com sucesso."
ufw status verbose
