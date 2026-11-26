#!/usr/bin/env bash
# ==============================================================================
# smb/setup.sh — Instala e configura o Samba ([cardeal]) na srv-web
# ==============================================================================
set -euo pipefail

if [[ "${EUID}" -ne 0 ]]; then
  echo "ERRO: Execute este script como root (sudo bash setup.sh)." >&2
  exit 1
fi

export DEBIAN_FRONTEND=noninteractive
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

log() {
  printf '[smb] %s\n' "$*"
}

apt-get update -qq
apt-get install -y -qq samba ufw

# Garantir usuário local 'user'
if ! id -u user >/dev/null 2>&1; then
  useradd -m -s /bin/bash user
  echo "user:cardeal123" | chpasswd
fi

# Criar estrutura de pastas e arquivos de exemplo (produção e projetos)
mkdir -p /srv/cardeal/producao /srv/cardeal/projetos

cat > /srv/cardeal/README_CARDEAL.txt <<'EOF'
Compartilhamento Corporativo - Cardeal Ltda
Diretórios disponíveis:
- producao/ : Planilhas e ordens de controle de produção
- projetos/ : Cronogramas e especificações de gerenciamento de projetos
EOF

cat > /srv/cardeal/producao/controle_producao.csv <<'EOF'
ordem_id,linha,produto,quantidade,status,responsavel
OP-2026-001,Linha-A,Modulo Controlador C1,120,Em Producao,ana@cardeal.local
OP-2026-002,Linha-B,Sensor Industrial S4,350,Concluido,joao@cardeal.local
OP-2026-003,Linha-A,Fonte Estabilizada F12,80,Planejado,ana@cardeal.local
EOF

cat > /srv/cardeal/projetos/cronograma_projetos.txt <<'EOF'
Gerenciamento de Projetos - Cardeal Ltda (2026/2)
=================================================
[PRJ-01] Modernizacao da Linha de Montagem A - Prazo: 15/12/2026 - Status: Em andamento
[PRJ-02] Integracao de Telemetria Interna     - Prazo: 20/01/2027 - Status: Planejamento
[PRJ-03] Backup Automatizado de Engenharia   - Prazo: 30/11/2026 - Status: Validacao
EOF

chown -R user:user /srv/cardeal
chmod -R 0775 /srv/cardeal
chmod 0664 /srv/cardeal/README_CARDEAL.txt \
  /srv/cardeal/producao/controle_producao.csv \
  /srv/cardeal/projetos/cronograma_projetos.txt

# Configurar senha SMB para 'user'
printf 'cardeal123\ncardeal123\n' | smbpasswd -s -a user
smbpasswd -e user >/dev/null

# Incluir cardeal-share.conf de forma idempotente em /etc/samba/smb.conf
install -m 0644 "${SCRIPT_DIR}/cardeal-share.conf" /etc/samba/cardeal-share.conf
if ! grep -qF 'include = /etc/samba/cardeal-share.conf' /etc/samba/smb.conf; then
  printf '\ninclude = /etc/samba/cardeal-share.conf\n' >> /etc/samba/smb.conf
fi

testparm -s >/dev/null
systemctl enable smbd
systemctl restart smbd

ufw allow 22/tcp >/dev/null
ufw allow 445/tcp >/dev/null
ufw --force enable >/dev/null

log "Samba ativo com compartilhamento [cardeal] em /srv/cardeal."
