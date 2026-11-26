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

# Pré-configurar Wireshark para captura sem sudo
debconf-set-selections <<'EOF'
wireshark-common wireshark-common/install-setuid boolean true
EOF

apt-get update -qq
apt-get install -y -qq \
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
if snap list firefox >/dev/null 2>&1 || ! dpkg -s firefox >/dev/null 2>&1; then
  log "Configurando Firefox nativo (.deb) via repositório Mozilla..."
  install -d -m 0755 /etc/apt/keyrings
  if curl -fsSL https://packages.mozilla.org/apt/repo-signing-key.gpg -o /etc/apt/keyrings/packages.mozilla.org.asc; then
    cat > /etc/apt/sources.list.d/mozilla.list <<'EOF'
deb [signed-by=/etc/apt/keyrings/packages.mozilla.org.asc] https://packages.mozilla.org/apt mozilla main
EOF
    cat > /etc/apt/preferences.d/mozilla <<'EOF'
Package: *
Pin: origin packages.mozilla.org
Pin-Priority: 1000
EOF
    snap remove firefox >/dev/null 2>&1 || true
    apt-get update -qq
    apt-get install -y -qq firefox || true
  fi
fi

# Liberar captura no Wireshark/dumpcap sem sudo para o usuário 'user'
if id -u user >/dev/null 2>&1; then
  usermod -aG wireshark user
fi
if command -v dumpcap >/dev/null 2>&1; then
  setcap cap_net_raw,cap_net_admin=eip /usr/bin/dumpcap
fi

# Ponto de montagem opcional para o compartilhamento SMB
mkdir -p /mnt/cardeal

log "Estação de trabalho cliente configurada com sucesso."
log "NOTA: Caso a sessão gráfica do usuário 'user' já estivesse aberta, faça logout/login para aplicar o grupo 'wireshark' (ou use newgrp wireshark)."
