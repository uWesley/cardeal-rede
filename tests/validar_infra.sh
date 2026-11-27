#!/usr/bin/env bash
# ==============================================================================
# tests/validar_infra.sh — Validação ponta a ponta na VM cliente (sem sudo)
# ==============================================================================
set -euo pipefail

PASS=0
FAIL=0

ok() {
  PASS=$((PASS + 1))
  printf '[PASS] %s\n' "$1"
}

fail() {
  FAIL=$((FAIL + 1))
  printf '[FAIL] %s\n' "$1" >&2
}

echo "======================================================================"
echo " Validação de Infraestrutura — Cardeal Ltda (executado em $(hostname))"
echo " Data: $(date '+%Y-%m-%d %H:%M:%S')"
echo "======================================================================"

# 1. DHCP, IP local, rota default e DNS
echo -e "\n--- 1. Rede / DHCP / Rota / DNS ---"
CLIENT_IP="$(ip -4 -o addr show scope global | awk '{print $4}' | cut -d/ -f1 | head -n1 || true)"
GW_IP="$(ip -4 route show default | awk '{print $3; exit}' || true)"

if [[ "${CLIENT_IP}" =~ ^192\.168\.50\.([1][0-9]{2}|200)$ ]]; then
  ok "IP DHCP na faixa esperada (192.168.50.100-200): ${CLIENT_IP}"
else
  fail "IP fora da faixa DHCP esperada: '${CLIENT_IP:-nenhum}'"
fi

if [[ "${GW_IP}" == "192.168.50.1" ]]; then
  ok "Gateway padrão correto: ${GW_IP}"
else
  fail "Gateway padrão incorreto: '${GW_IP:-nenhum}' (esperado 192.168.50.1)"
fi

DNS_STATUS="$(resolvectl status 2>/dev/null || cat /etc/resolv.conf)"
if echo "${DNS_STATUS}" | grep -q '192\.168\.50\.10'; then
  ok "DNS configurado para 192.168.50.10"
else
  fail "DNS 192.168.50.10 não encontrado em resolvectl/resolv.conf"
fi

# 2. Ping externo via NAT
echo -e "\n--- 2. Conectividade Externa (NAT na gw) ---"
if ping -c 2 -W 3 8.8.8.8 >/dev/null 2>&1; then
  ok "Ping externo para 8.8.8.8 bem-sucedido"
else
  fail "Falha no ping externo para 8.8.8.8 (verifique NAT/forwarding na gw)"
fi

# 3. Resolução DNS (www, mail, MX e forwarder externo)
echo -e "\n--- 3. Resolução DNS (BIND9 @192.168.50.10) ---"
DIG_WWW="$(dig +short @192.168.50.10 www.cardeal.local A | head -n1 || true)"
DIG_MAIL="$(dig +short @192.168.50.10 mail.cardeal.local A | head -n1 || true)"
DIG_MX="$(dig +short @192.168.50.10 cardeal.local MX | head -n1 || true)"
DIG_EXT="$(dig +short @192.168.50.10 example.com A | head -n1 || true)"

if [[ "${DIG_WWW}" == "192.168.50.10" ]]; then
  ok "dig www.cardeal.local -> ${DIG_WWW}"
else
  fail "dig www.cardeal.local retornou '${DIG_WWW}'"
fi

if [[ "${DIG_MAIL}" == "192.168.50.20" ]]; then
  ok "dig mail.cardeal.local -> ${DIG_MAIL}"
else
  fail "dig mail.cardeal.local retornou '${DIG_MAIL}'"
fi

if [[ "${DIG_MX}" == *"mail.cardeal.local."* ]]; then
  ok "dig cardeal.local MX -> ${DIG_MX}"
else
  fail "dig cardeal.local MX retornou '${DIG_MX}'"
fi

if [[ -n "${DIG_EXT}" ]]; then
  ok "Forwarding DNS externo (example.com) -> ${DIG_EXT}"
else
  fail "Falha no forwarding DNS externo via 192.168.50.10"
fi

# 4. Servidor Web HTTP (Apache2)
echo -e "\n--- 4. Servidor Web (HTTP 80) ---"
HTTP_CODE="$(curl -sS -o /tmp/cardeal_http_test.html -w '%{http_code}' http://www.cardeal.local/ || echo "000")"
if [[ "${HTTP_CODE}" == "200" ]] && grep -qi "Cardeal" /tmp/cardeal_http_test.html; then
  ok "GET http://www.cardeal.local/ -> HTTP ${HTTP_CODE} (conteúdo Cardeal válido)"
else
  fail "GET http://www.cardeal.local/ retornou HTTP ${HTTP_CODE}"
fi
rm -f /tmp/cardeal_http_test.html

# 5. Compartilhamento SMB (Samba)
echo -e "\n--- 5. Compartilhamento de Arquivos (SMB 445) ---"
SMB_OUT="$(smbclient //192.168.50.10/cardeal -U 'user%cardeal123' -c 'ls' 2>&1 || true)"
if echo "${SMB_OUT}" | grep -q "producao" && echo "${SMB_OUT}" | grep -q "projetos"; then
  ok "smbclient //192.168.50.10/cardeal listou 'producao' e 'projetos'"
else
  fail "Falha no smbclient: ${SMB_OUT}"
fi

# 6. E-mail (SMTP 25 + IMAP 143 em texto claro)
echo -e "\n--- 6. Correio Eletrônico (SMTP 25 + IMAP 143) ---"
if python3 - <<'PY'
import imaplib
import smtplib
import time
from email.message import EmailMessage

msg = EmailMessage()
msg["Subject"] = "Teste automatizado Cardeal"
msg["From"] = "wesley@cardeal.local"
msg["To"] = "gabriel@cardeal.local"
msg.set_content("Mensagem de validacao SMTP/IMAP sem TLS - Cardeal Ltda.")

with smtplib.SMTP("mail.cardeal.local", 25, timeout=10) as smtp:
    smtp.send_message(msg)

time.sleep(2)

with imaplib.IMAP4("mail.cardeal.local", 143) as imap:
    imap.login("gabriel", "cardeal123")
    typ, data = imap.status("INBOX", "(MESSAGES)")
    if typ != "OK":
        raise SystemExit(f"IMAP STATUS falhou: {typ} {data}")
    print("IMAP STATUS:", data[0].decode())
    if b"MESSAGES 0" in data[0]:
        raise SystemExit("INBOX de gabriel continua com 0 mensagens")
PY
then
  ok "Envio SMTP (wesley -> gabriel) e leitura IMAP STATUS INBOX (MESSAGES) validados"
else
  fail "Falha no fluxo SMTP/IMAP em mail.cardeal.local"
fi

# 7. Captura Wireshark/dumpcap sem sudo
echo -e "\n--- 7. Captura Wireshark / dumpcap sem sudo ---"
PCAP_TMP="/tmp/teste_cardeal_$$.pcapng"
rm -f "${PCAP_TMP}"
if timeout 5 dumpcap -i any -c 2 -w "${PCAP_TMP}" >/dev/null 2>&1 && [[ -s "${PCAP_TMP}" ]]; then
  ok "dumpcap capturou pacotes sem sudo (${PCAP_TMP})"
else
  fail "dumpcap falhou sem sudo (verifique grupo 'wireshark' e setcap em /usr/bin/dumpcap)"
fi
rm -f "${PCAP_TMP}"

echo -e "\n======================================================================"
echo " Resumo: PASS=${PASS} | FAIL=${FAIL}"
echo "======================================================================"
[[ "${FAIL}" -eq 0 ]]
