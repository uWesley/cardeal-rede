#!/usr/bin/env bash
# ==============================================================================
# email/setup.sh — Instala e configura Postfix (SMTP 25) e Dovecot (IMAP 143)
# ==============================================================================
set -euo pipefail

if [[ "${EUID}" -ne 0 ]]; then
  echo "ERRO: Execute este script como root (sudo bash setup.sh)." >&2
  exit 1
fi

export DEBIAN_FRONTEND=noninteractive
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

log() {
  printf '[email] %s\n' "$*"
}

bash "${SCRIPT_DIR}/00-rede-srv-mail.sh"

# Pré-respostas não interativas para Postfix
debconf-set-selections <<'EOF'
postfix postfix/mailname string cardeal.local
postfix postfix/main_mailer_type string 'Internet Site'
EOF

apt-get update -qq
apt-get install -y -qq postfix dovecot-imapd mailutils ufw curl git

# Garantir contas locais (wesley, gabriel, teste, user) com senha padrão e Maildir
for conta in wesley gabriel teste user; do
  if ! id -u "${conta}" >/dev/null 2>&1; then
    useradd -m -s /bin/bash "${conta}"
  fi
  echo "${conta}:cardeal123" | chpasswd
  mkdir -p "/home/${conta}/Maildir"/{cur,new,tmp}
  chown -R "${conta}:${conta}" "/home/${conta}/Maildir"
  chmod -R 700 "/home/${conta}/Maildir"
done
for antiga in ana joao; do
  if id -u "${antiga}" >/dev/null 2>&1; then
    userdel -r "${antiga}" 2>/dev/null || true
  fi
done

# Configurar /etc/mailname e Postfix (sem TLS, máxima compatibilidade LAN com Thunderbird)
echo "cardeal.local" > /etc/mailname
postconf -e "myhostname = mail.cardeal.local"
postconf -e "mydomain = cardeal.local"
postconf -e "myorigin = /etc/mailname"
postconf -e "mydestination = \$myhostname, cardeal.local, localhost.localdomain, localhost"
postconf -e "mynetworks = 127.0.0.0/8 [::ffff:127.0.0.0]/104 [::1]/128 192.168.50.0/24"
postconf -e "inet_interfaces = all"
postconf -e "inet_protocols = ipv4"
postconf -e "home_mailbox = Maildir/"
postconf -e "smtpd_tls_security_level = none"
postconf -e "smtp_tls_security_level = none"
postconf -e "smtpd_sasl_auth_enable = no"
postconf -e "smtpd_relay_restrictions = permit_mynetworks, permit_sasl_authenticated, defer_unauth_destination"
postconf -e "smtpd_recipient_restrictions = permit_mynetworks, reject_unauth_destination"
postconf -e "smtpd_forbid_bare_newline = no"
postconf -e "smtpd_forbid_unauth_pipelining = no"
postconf -e "smtpd_discard_ehlo_keywords = chunking, silent-discard"
postconf -e "smtpd_peername_lookup = no"

# Detectar versão do Dovecot (2.4 no Ubuntu 26.04 vs 2.3 em versões anteriores)
DOVECOT_VER="$(dovecot --version | awk '{print $1}')"
log "Versão detectada do Dovecot: ${DOVECOT_VER}"
if dpkg --compare-versions "${DOVECOT_VER}" ge "2.4"; then
  install -m 0644 "${SCRIPT_DIR}/dovecot-99-cardeal-24.conf" /etc/dovecot/conf.d/99-cardeal.conf
else
  install -m 0644 "${SCRIPT_DIR}/dovecot-99-cardeal-23.conf" /etc/dovecot/conf.d/99-cardeal.conf
fi

postfix check
doveconf -n >/dev/null

systemctl enable postfix dovecot
systemctl restart postfix dovecot

ufw allow 22/tcp >/dev/null
ufw allow 25/tcp >/dev/null
ufw allow 143/tcp >/dev/null
ufw --force enable >/dev/null

log "Postfix (SMTP 25) e Dovecot (IMAP 143) ativos sem TLS para cardeal.local."
