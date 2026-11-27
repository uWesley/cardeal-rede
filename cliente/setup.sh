#!/usr/bin/env bash
# ==============================================================================
# cliente/setup.sh — Instala ferramentas da estação de trabalho cliente
# ==============================================================================
set -euo pipefail

if [[ "${EUID}" -ne 0 ]]; then
  echo "ERRO: Execute este script como root (sudo bash setup.sh)." >&2
  exit 1
fi

export DEBIAN_FRONTEND=noninteractive

log() {
  printf '[cliente] %s\n' "$*"
}

APT_OPTS=(-o DPkg::Lock::Timeout=180 -y -qq)

# Pré-configurar Wireshark para captura sem sudo
debconf-set-selections <<'EOF'
wireshark-common wireshark-common/install-setuid boolean true
EOF

apt-get update -o DPkg::Lock::Timeout=180 -qq
apt-get install "${APT_OPTS[@]}" \
  thunderbird \
  wireshark \
  tshark \
  smbclient \
  cifs-utils \
  dnsutils \
  curl \
  git \
  netcat-openbsd \
  virtualbox-guest-utils \
  virtualbox-guest-x11 \
  gpg

# Garantir Firefox nativo (.deb) via repositório oficial Mozilla caso esteja em Snap
if (command -v snap >/dev/null 2>&1 && snap list firefox >/dev/null 2>&1) || ! dpkg -s firefox >/dev/null 2>&1; then
  log "Configurando Firefox nativo (.deb) via repositório Mozilla..."
  install -d -m 0755 /etc/apt/keyrings
  curl -fsSL https://packages.mozilla.org/apt/repo-signing-key.gpg -o /etc/apt/keyrings/packages.mozilla.org.asc
  cat > /etc/apt/sources.list.d/mozilla.list <<'EOF'
deb [signed-by=/etc/apt/keyrings/packages.mozilla.org.asc] https://packages.mozilla.org/apt mozilla main
EOF
  cat > /etc/apt/preferences.d/mozilla <<'EOF'
Package: *
Pin: origin packages.mozilla.org
Pin-Priority: 1000
EOF
  if command -v snap >/dev/null 2>&1 && snap list firefox >/dev/null 2>&1; then
    snap remove firefox || true
  fi
  apt-get update -o DPkg::Lock::Timeout=180 -qq
  apt-get install "${APT_OPTS[@]}" --allow-downgrades firefox
fi

# Liberar captura no Wireshark/dumpcap sem sudo para o usuário 'user'
if id -u user >/dev/null 2>&1; then
  usermod -aG wireshark user
fi
if command -v dumpcap >/dev/null 2>&1; then
  setcap cap_net_raw,cap_net_admin=eip /usr/bin/dumpcap
fi

# Garantir DHCP estável no NetworkManager sem travar em ACD (Address Conflict Detection) sob VirtualBox/NEM
log "Configurando NetworkManager (ipv4.dad-timeout=0) e Netplan unificado para enp0s3..."
mkdir -p /etc/NetworkManager/conf.d /etc/cloud/cloud.cfg.d
cat > /etc/NetworkManager/conf.d/99-cardeal-dhcp.conf <<'EOF'
[connection]
ipv4.dad-timeout=0
EOF
echo 'network: {config: disabled}' > /etc/cloud/cloud.cfg.d/99-disable-network-config.cfg
rm -f /etc/netplan/00-installer-config.yaml
cat > /etc/netplan/01-network-manager-all.yaml <<'EOF'
network:
  version: 2
  renderer: NetworkManager
  ethernets:
    enp0s3:
      dhcp4: true
      dhcp6: false
EOF
chmod 600 /etc/netplan/01-network-manager-all.yaml
netplan generate
netplan apply || true

# Evitar quedas de rede após alguns minutos sob VirtualBox/NEM:
# 1) Desativar offloads do driver e1000 ao subir enp0s3
# 2) Impedir suspensão/hibernação automática no Ubuntu Desktop
log "Configurando dispatcher ethtool (tso/gso/gro off) e desativando suspensão automática..."
apt-get install "${APT_OPTS[@]}" ethtool >/dev/null 2>&1 || true
mkdir -p /etc/NetworkManager/dispatcher.d
cat > /etc/NetworkManager/dispatcher.d/99-cardeal-e1000 <<'EOF'
#!/usr/bin/env bash
IFACE="$1"
ACTION="$2"
if [ "$IFACE" = "enp0s3" ] && [ "$ACTION" = "up" ] && command -v ethtool >/dev/null 2>&1; then
  ethtool -K "$IFACE" tso off gso off gro off >/dev/null 2>&1 || true
fi
EOF
chmod 0755 /etc/NetworkManager/dispatcher.d/99-cardeal-e1000
systemctl mask sleep.target suspend.target hibernate.target hybrid-sleep.target >/dev/null 2>&1 || true

# Ponto de montagem opcional para o compartilhamento SMB
mkdir -p /mnt/cardeal

log "Estação de trabalho cliente configurada com sucesso."
log "NOTA: Caso a sessão gráfica do usuário 'user' já estivesse aberta, faça logout/login para aplicar o grupo 'wireshark' (ou use newgrp wireshark)."
