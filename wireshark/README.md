# Roteiro de Capturas e Análise no Wireshark — Cardeal Ltda

Execute todas as capturas na VM **`cliente`** (Ubuntu Desktop 26.04.1 LTS) utilizando o **Wireshark** (ou `dumpcap` sem `sudo`, já liberado para o usuário `user` durante o provisionamento).

Selecione a interface de rede Ethernet da LAN (ex.: `enp0s3`) antes de iniciar cada captura e salve os arquivos na pasta `wireshark/` (ou copie-os depois para o repositório).

---

## 1. Captura DHCP (`dhcp.pcapng`)

### Como capturar
1. No Wireshark, inicie a captura na interface da LAN.
2. No terminal da `cliente`, force a renovação da concessão DHCP:
   ```bash
   sudo dhclient -r && sudo dhclient -v
   ```
   *(ou via NetworkManager: `nmcli connection down "Wired connection 1" && nmcli connection up "Wired connection 1"`)*
3. Pare a captura e salve como `dhcp.pcapng`.

### Filtro de exibição
```text
dhcp || bootp
```
*(Em versões antigas do Wireshark use `bootp`; nas atuais `dhcp` exibe o ciclo DORA completo.)*

### Perguntas respondidas pela captura
- **Qual o IP de origem e destino nas mensagens DHCP?**
  - **DHCP Discover (cliente → servidor):** Origem `0.0.0.0` (porta UDP `68`) → Destino `255.255.255.255` (broadcast, porta UDP `67`), pois o cliente ainda não possui IP configurado.
  - **DHCP Offer (servidor `gw` → cliente):** Origem `192.168.50.1` (UDP `67`) → Destino `255.255.255.255` (ou IP ofertado `192.168.50.100–200`, UDP `68`, dependendo da flag broadcast).
  - **DHCP Request (cliente → servidor):** Origem `0.0.0.0` (UDP `68`) → Destino `255.255.255.255` (UDP `67`), confirmando o IP ofertado e o Server Identifier `192.168.50.1`.
  - **DHCP ACK (servidor `gw` → cliente):** Origem `192.168.50.1` (UDP `67`) → Destino `255.255.255.255` (ou IP atribuído, UDP `68`), entregando máscara `255.255.255.0`, router `192.168.50.1`, DNS `192.168.50.10` e domínio `cardeal.local`.

---

## 2. Captura DNS (`dns.pcapng`)

### Como capturar
1. Inicie a captura no Wireshark na interface da LAN.
2. Execute consultas DNS diretas e via sistema no terminal da `cliente`:
   ```bash
   dig @192.168.50.10 www.cardeal.local A
   dig @192.168.50.10 mail.cardeal.local A
   dig @192.168.50.10 cardeal.local MX
   ```
3. Pare a captura e salve como `dns.pcapng`.

### Filtro de exibição
```text
dns
```

### Perguntas respondidas pela captura
- **Qual nome foi consultado?**
  - `www.cardeal.local` (registro `A`), `mail.cardeal.local` (registro `A`) e `cardeal.local` (registro `MX`).
- **Qual servidor respondeu à consulta?**
  - O servidor DNS autoritativo interno **`srv-web` (`192.168.50.10`)**, respondendo na porta UDP `53` para o IP da `cliente` (`192.168.50.100–200`), retornando `192.168.50.10` para `www.cardeal.local`, `192.168.50.20` para `mail.cardeal.local` e `10 mail.cardeal.local` para `MX`.

---

## 3. Captura HTTP (`http.pcapng`)

### Como capturar
1. Inicie a captura no Wireshark na interface da LAN.
2. Limpe o cache ou acesse o portal interno via Firefox ou `curl`:
   ```bash
   curl -v http://www.cardeal.local/
   ```
3. Pare a captura e salve como `http.pcapng`.

### Filtro de exibição
```text
http || (tcp.port == 80 && (tcp.flags.syn == 1 || tcp.flags.fin == 1))
```
*(Ou `tcp.port == 80` para visualizar todos os segmentos TCP + HTTP.)*

### Perguntas respondidas pela captura
- **Como ocorre o handshake TCP?**
  - Três pacotes (Three-Way Handshake) entre `cliente` (`192.168.50.1xx`, porta efêmera) e `srv-web` (`192.168.50.10`, porta `80`):
    1. `SYN` (`cliente` → `192.168.50.10:80`)
    2. `SYN, ACK` (`192.168.50.10:80` → `cliente`)
    3. `ACK` (`cliente` → `192.168.50.10:80`)
- **Qual requisição `GET` e URL são observadas?**
  - Pacote `HTTP GET / HTTP/1.1` com cabeçalho `Host: www.cardeal.local`, correspondendo à URL completa **`http://www.cardeal.local/`**, seguido da resposta `HTTP/1.1 200 OK` contendo o HTML do portal da Cardeal Ltda.

---

## 4. Captura E-mail (`email.pcapng`)

### Como capturar
1. Inicie a captura no Wireshark na interface da LAN.
2. Envie um e-mail de `wesley@cardeal.local` para `gabriel@cardeal.local` e leia a caixa de entrada de `gabriel` pelo **Thunderbird** (configurado com `mail.cardeal.local`, SMTP porta `25` sem SSL/STARTTLS e IMAP porta `143` sem SSL/STARTTLS) ou executando o teste SMTP/IMAP em texto claro.
3. Pare a captura e salve como `email.pcapng`.

### Filtro de exibição
```text
smtp || imap
```
*(Para ver também o handshake TCP subjacente: `tcp.port == 25 || tcp.port == 143`.)*

### Perguntas respondidas pela captura
- **Qual protocolo e qual parte iniciou a troca na camada de aplicação?**
  - Na camada de transporte (TCP), o **cliente** (`192.168.50.1xx`) sempre inicia a conexão enviando o `SYN` para a porta `25` (SMTP) ou `143` (IMAP) de `srv-mail` (`192.168.50.20`).
  - Na **camada de aplicação**, tanto no **SMTP** quanto no **IMAP**, quem envia a primeira mensagem de protocolo após o handshake TCP é o **servidor (`srv-mail` — `192.168.50.20`)**:
    - No **SMTP (TCP 25)**, o Postfix envia o banner inicial `220 mail.cardeal.local ESMTP Postfix (Ubuntu)`, e somente depois o cliente responde com `EHLO` / `MAIL FROM:<wesley@cardeal.local>` / `RCPT TO:<gabriel@cardeal.local>` / `DATA`.
    - No **IMAP (TCP 143)**, o Dovecot envia a saudação `* OK [CAPABILITY IMAP4rev1 ...] Dovecot (Ubuntu) ready.`, e em seguida o cliente envia comandos autenticados em texto claro (`LOGIN gabriel cardeal123`, `SELECT INBOX` / `STATUS INBOX (MESSAGES)`, `FETCH ...`).
