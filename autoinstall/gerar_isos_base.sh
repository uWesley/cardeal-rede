#!/usr/bin/env bash
# ==============================================================================
# gerar_isos_base.sh — Gera as 4 ISOs cidata-*-base.iso (NoCloud / Autoinstall)
# Projeto: Infraestrutura de Rede — Cardeal Ltda (UFPel / CDTec 2026/2)
# Execução: WSL (Ubuntu) na raiz do repositório ou dentro de autoinstall/
# ==============================================================================
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
WORK_DIR="${SCRIPT_DIR}/.tmp"
OUT_DIR="${SCRIPT_DIR}"
KEYBOARD_LAYOUT="${KEYBOARD_LAYOUT:-br}"
LAB_USER="user"
LAB_PASS="cardeal123"

cleanup() {
  rm -rf "${WORK_DIR}"
}
trap cleanup EXIT

log() {
  printf '[autoinstall] %s\n' "$*"
}

require_cmd() {
  command -v "$1" >/dev/null 2>&1
}

# Verifica dependências para geração de ISO e hash SHA-512
ISO_TOOL=""
if require_cmd genisoimage; then
  ISO_TOOL="genisoimage"
elif require_cmd mkisofs; then
  ISO_TOOL="mkisofs"
elif require_cmd xorriso; then
  ISO_TOOL="xorriso"
else
  echo "ERRO: Instale genisoimage ou xorriso no WSL:" >&2
  echo "  sudo apt update && sudo apt install -y genisoimage openssl" >&2
  exit 1
fi

if require_cmd openssl; then
  PASS_HASH="$(printf '%s' "${LAB_PASS}" | openssl passwd -6 -stdin)"
elif require_cmd mkpasswd; then
  PASS_HASH="$(printf '%s' "${LAB_PASS}" | mkpasswd -m sha-512 -s)"
else
  echo "ERRO: Instale openssl ou whois (mkpasswd) no WSL:" >&2
  echo "  sudo apt update && sudo apt install -y openssl" >&2
  exit 1
fi

mkdir -p "${WORK_DIR}"

gerar_iso_vm() {
  local vm_name="$1"
  local net_block="$2"
  local vm_tmp="${WORK_DIR}/${vm_name}"
  local iso_path="${OUT_DIR}/cidata-${vm_name}-base.iso"

  rm -rf "${vm_tmp}"
  mkdir -p "${vm_tmp}"

  cat > "${vm_tmp}/meta-data" <<EOF
instance-id: cardeal-${vm_name}-base
local-hostname: ${vm_name}
EOF

  cat > "${vm_tmp}/user-data" <<EOF
#cloud-config
autoinstall:
  version: 1
  locale: pt_BR.UTF-8
  keyboard:
    layout: ${KEYBOARD_LAYOUT}
  identity:
    hostname: ${vm_name}
    username: ${LAB_USER}
    password: "${PASS_HASH}"
  ssh:
    install-server: true
    allow-pw: true
  apt:
    fallback: offline-install
  storage:
    layout:
      name: direct
${net_block}
  late-commands:
    - |
      mkdir -p /target/etc/ssh/sshd_config.d
      cat <<'SSHEOF' > /target/etc/ssh/sshd_config.d/99-cardeal-ssh.conf
      PasswordAuthentication yes
      KbdInteractiveAuthentication yes
      SSHEOF
    - |
      echo '${LAB_USER} ALL=(ALL) NOPASSWD:ALL' > /target/etc/sudoers.d/90-cardeal-user
      chmod 440 /target/etc/sudoers.d/90-cardeal-user
    - curtin in-target --target=/target -- bash -c 'DEBIAN_FRONTEND=noninteractive apt-get update && apt-get install -y git curl || true'
  shutdown: poweroff
EOF

  rm -f "${iso_path}"
  case "${ISO_TOOL}" in
    genisoimage|mkisofs)
      "${ISO_TOOL}" -quiet -output "${iso_path}" -volid cidata -joliet -rock \
        "${vm_tmp}/user-data" "${vm_tmp}/meta-data"
      ;;
    xorriso)
      xorriso -as mkisofs -quiet -o "${iso_path}" -V cidata -J -R \
        "${vm_tmp}/user-data" "${vm_tmp}/meta-data"
      ;;
  esac

  log "Gerado: ${iso_path}"
}

NET_DHCP=$(cat <<'EOF'
  network:
    version: 2
    ethernets:
      all-en:
        match:
          name: "en*"
        dhcp4: true
        optional: true
EOF
)

NET_SRV_WEB=$(cat <<'EOF'
  network:
    version: 2
    ethernets:
      lan:
        match:
          name: "en*"
        addresses:
          - 192.168.50.10/24
        routes:
          - to: default
            via: 192.168.50.1
        nameservers:
          addresses:
            - 8.8.8.8
            - 1.1.1.1
        optional: true
EOF
)

NET_SRV_MAIL=$(cat <<'EOF'
  network:
    version: 2
    ethernets:
      lan:
        match:
          name: "en*"
        addresses:
          - 192.168.50.20/24
        routes:
          - to: default
            via: 192.168.50.1
        nameservers:
          addresses:
            - 8.8.8.8
            - 1.1.1.1
        optional: true
EOF
)

log "Gerando ISOs base limpas (Ubuntu + SSH + Git + Curl)..."
gerar_iso_vm "gw" "${NET_DHCP}"
gerar_iso_vm "srv-web" "${NET_SRV_WEB}"
gerar_iso_vm "srv-mail" "${NET_SRV_MAIL}"
gerar_iso_vm "cliente" "${NET_DHCP}"

log "Concluído! Todas as 4 ISOs cidata-*-base.iso estão prontas."
