# Relatório Técnico — Infraestrutura de Rede da Cardeal Ltda

**Instituição:** Universidade Federal de Pelotas (UFPel) — Centro de Desenvolvimento Tecnológico (CDTec)  
**Disciplina:** Redes de Computadores (2026/2)  
**Autores:** Wesley Raasch e Gabriel Muller Fischer  
**Ambiente:** VirtualBox com 4 Máquinas Virtuais Ubuntu 26.04.1 LTS  

---

## a. Infraestrutura e Topologia

A infraestrutura projetada para a empresa fictícia **Cardeal Ltda** adota uma rede interna isolada (`lan-cardeal`, sub-rede `192.168.50.0/24`) interligada à Internet exclusivamente por meio de um gateway dedicado (`gw`) com NAT (`MASQUERADE`). Toda a rede interna utiliza resolução de nomes própria sob o domínio `cardeal.local`.

A topologia é composta por **4 máquinas virtuais**:
1. **`gw`**: Gateway de borda com roteamento IPv4, NAT via UFW/iptables e servidor DHCP (`isc-dhcp-server`).
2. **`srv-web`**: Servidor multifunção interno hospedando DNS autoritativo/recursivo (`BIND9`), portal corporativo (`Apache2`) e servidor de arquivos (`Samba`).
3. **`srv-mail`**: Servidor dedicado de correio eletrônico (`Postfix` SMTP + `Dovecot` IMAP) operando em texto claro na LAN para fins de inspeção didática de pacotes.
4. **`cliente`**: Estação de trabalho Ubuntu Desktop utilizada para validar os serviços como usuário final e realizar capturas de tráfego com o Wireshark.

![Topologia da Rede Cardeal Ltda](../topologia/topologia.png)

---

## b. Configuração das VMs

Todas as máquinas foram criadas no VirtualBox a partir de instalações base limpas (apenas Ubuntu 26.04.1 LTS + OpenSSH Server + Git + Curl), automatizadas via `autoinstall` (`cidata-*-base.iso`) e provisionadas posteriormente via SSH/ProxyJump a partir do repositório Git versionado.

| VM | Sistema Operacional | RAM (Instalação / Operação) | vCPUs | Disco (VDI) | Vídeo / Extras | Interfaces VirtualBox |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **`gw`** | Ubuntu Server 26.04.1 LTS | 2 GB / 1 GB | 2 | 20 GB | VMSVGA / 16 MB | Adp 1: NAT (`127.0.0.1:2222 -> 22`)<br>Adp 2: Rede Interna `lan-cardeal` |
| **`srv-web`** | Ubuntu Server 26.04.1 LTS | 2 GB / 1 GB | 2 | 20 GB | VMSVGA / 16 MB | Adp 1: Rede Interna `lan-cardeal` |
| **`srv-mail`** | Ubuntu Server 26.04.1 LTS | 2 GB / 1 GB | 2 | 20 GB | VMSVGA / 16 MB | Adp 1: Rede Interna `lan-cardeal` |
| **`cliente`** | Ubuntu Desktop 26.04.1 LTS | 4 GB / 4 GB | 2 | 25 GB | VMSVGA / 128 MB / Aceleração 3D OFF | Adp 1: Rede Interna `lan-cardeal` |

---

## c. Endereçamento IP

A rede `lan-cardeal` opera no bloco privado `192.168.50.0/24` (máscara `255.255.255.0`, broadcast `192.168.50.255`):

| Host | Interface / Rede | Endereço IP | Gateway | DNS | Observações |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **`gw`** (WAN) | Adp 1 (NAT) | DHCP VirtualBox (`10.0.2.15/24`) | `10.0.2.2` | NAT VirtualBox | Port-forward `127.0.0.1:2222 -> 22` |
| **`gw`** (LAN) | Adp 2 (`lan-cardeal`) | `192.168.50.1/24` (estático) | — | — | Servidor DHCP (`192.168.50.100–200`) |
| **`srv-web`** | Adp 1 (`lan-cardeal`) | `192.168.50.10/24` (estático) | `192.168.50.1` | `192.168.50.10` | Zona `cardeal.local` + forwarders `8.8.8.8`, `1.1.1.1` |
| **`srv-mail`** | Adp 1 (`lan-cardeal`) | `192.168.50.20/24` (estático) | `192.168.50.1` | `192.168.50.10` | SMTP 25 e IMAP 143 sem TLS |
| **`cliente`** | Adp 1 (`lan-cardeal`) | DHCP (`192.168.50.100–200/24`) | `192.168.50.1` | `192.168.50.10` | Obtido automaticamente via `isc-dhcp-server` |

---

## d. Testes Realizados

Os testes ponta a ponta foram executados a partir da VM `cliente` utilizando o script `tests/validar_infra.sh`, cobrindo concessão DHCP, roteamento NAT para a Internet, resolução DNS interna e externa (`dig`), acesso HTTP (`curl`), listagem SMB (`smbclient`), envio SMTP + leitura IMAP e captura `dumpcap` sem `sudo`.

### Saída da bateria automatizada (`tests/validar_infra.sh`)
```text
======================================================================
 Validação de Infraestrutura — Cardeal Ltda (executado em cliente)
 Data: 2026-11-26 20:20:32
======================================================================

--- 1. Rede / DHCP / Rota / DNS ---
[PASS] IP DHCP na faixa esperada (192.168.50.100-200): 192.168.50.100
[PASS] Gateway padrão correto: 192.168.50.1
[PASS] DNS configurado para 192.168.50.10

--- 2. Conectividade Externa (NAT na gw) ---
[PASS] Ping externo para 8.8.8.8 bem-sucedido

--- 3. Resolução DNS (BIND9 @192.168.50.10) ---
[PASS] dig www.cardeal.local -> 192.168.50.10
[PASS] dig mail.cardeal.local -> 192.168.50.20
[PASS] dig cardeal.local MX -> 10 mail.cardeal.local.
[PASS] Forwarding DNS externo (example.com) -> 104.20.23.154

--- 4. Servidor Web (HTTP 80) ---
[PASS] GET http://www.cardeal.local/ -> HTTP 200 (conteúdo Cardeal válido)

--- 5. Compartilhamento de Arquivos (SMB 445) ---
[PASS] smbclient //192.168.50.10/cardeal listou 'producao' e 'projetos'

--- 6. Correio Eletrônico (SMTP 25 + IMAP 143) ---
IMAP STATUS: INBOX (MESSAGES 1)
[PASS] Envio SMTP (ana -> joao) e leitura IMAP STATUS INBOX (MESSAGES) validados

--- 7. Captura Wireshark / dumpcap sem sudo ---
[PASS] dumpcap capturou pacotes sem sudo (/tmp/teste_cardeal_8927.pcapng)

======================================================================
 Resumo: PASS=12 | FAIL=0
======================================================================
```

### Evidências individuais (Firefox, Thunderbird e SMB no Ubuntu Desktop)
- **Acesso ao portal `http://www.cardeal.local` no Firefox:**  
  `[INSERIR PRINT / SAÍDA REAL]`
- **Acesso ao compartilhamento `smb://192.168.50.10/cardeal` / `smbclient`:**  
  `[INSERIR PRINT / SAÍDA REAL]`
- **Troca de mensagens entre `ana@cardeal.local` e `joao@cardeal.local` no Thunderbird:**  
  `[INSERIR PRINT / SAÍDA REAL]`

---

## e. Pilha de Protocolos (Camada de Aplicação até Camada de Rede)

A tabela a seguir detalha os protocolos envolvidos da Camada de Aplicação até a Camada de Rede (modelo TCP/IP) para cada serviço implantado na infraestrutura:

| Serviço | Camada de Aplicação | Camada de Transporte | Camada de Rede | Papel na Infraestrutura |
| :--- | :--- | :--- | :--- | :--- |
| **DHCP** | DHCP (`BOOTP/DHCP`, DORA) | UDP (portas `68` cliente / `67` servidor) | IPv4 (`0.0.0.0`, `255.255.255.255` e `192.168.50.0/24`) | Concessão automática de IP, máscara, gateway e DNS à `cliente` |
| **DNS** | DNS (queries/responses A, MX, NS) | UDP `53` (consultas padrão) / TCP `53` | IPv4 (`192.168.50.0/24` e `8.8.8.8`/`1.1.1.1`) | Resolução interna de `*.cardeal.local` e forwarding externo |
| **Web** | HTTP/1.1 (`GET /`, `200 OK`) | TCP (porta `80` servidor / efêmera cliente) | IPv4 (`192.168.50.x -> 192.168.50.10`) | Entrega do portal corporativo interno da Cardeal Ltda |
| **Arquivos** | SMB2/SMB3 (CIFS/Samba) | TCP (porta `445`) | IPv4 (`192.168.50.x -> 192.168.50.10`) | Compartilhamento autenticado `[cardeal]` (`/srv/cardeal`) |
| **E-mail (Envio)** | SMTP (`220`, `EHLO`, `MAIL FROM`, `RCPT TO`, `DATA`) | TCP (porta `25`, sem TLS) | IPv4 (`192.168.50.x -> 192.168.50.20`) | Submissão e entrega local de e-mails para `cardeal.local` |
| **E-mail (Leitura)** | IMAP4rev1 (`LOGIN`, `SELECT`, `STATUS`, `FETCH`) | TCP (porta `143`, sem TLS) | IPv4 (`192.168.50.x -> 192.168.50.20`) | Leitura e sincronização de caixas postais (`Maildir`) |
| **NAT / Borda** | — (transparente à aplicação) | TCP / UDP / ICMP (Conntrack) | IPv4 (`MASQUERADE` `192.168.50.0/24 -> WAN`) | Tradução de endereços privados da LAN para acesso à Internet |

---

## f. Capturas Wireshark

As capturas foram realizadas diretamente na interface Ethernet da VM `cliente` sem necessidade de `sudo` (usuário adicionado ao grupo `wireshark` e capacidades `cap_net_raw,cap_net_admin=eip` no `dumpcap`):

1. **`wireshark/dhcp.pcapng`** — Renovação de concessão DHCP (ciclo DORA).  
   `[INSERIR PRINT / SAÍDA REAL]`
2. **`wireshark/dns.pcapng`** — Consultas DNS para `www.cardeal.local`, `mail.cardeal.local` e registro `MX`.  
   `[INSERIR PRINT / SAÍDA REAL]`
3. **`wireshark/http.pcapng`** — Handshake TCP e requisição `HTTP GET /` para `www.cardeal.local`.  
   `[INSERIR PRINT / SAÍDA REAL]`
4. **`wireshark/email.pcapng`** — Envio SMTP (porta 25) e leitura IMAP (porta 143) em texto claro.  
   `[INSERIR PRINT / SAÍDA REAL]`

---

## g. Análise das Capturas

### 1. Análise DHCP (`dhcp.pcapng` — filtro `dhcp || bootp`)
- **Endereços IP observados:**
  - *Discover:* Origem `0.0.0.0:68` → Destino `255.255.255.255:67` (`[INSERIR PRINT / SAÍDA REAL]`).
  - *Offer:* Origem `192.168.50.1:67` → Destino `[INSERIR PRINT / SAÍDA REAL]`.
  - *Request:* Origem `0.0.0.0:68` → Destino `255.255.255.255:67`.
  - *ACK:* Origem `192.168.50.1:67` → Destino `[INSERIR PRINT / SAÍDA REAL]`.
- **Parâmetros entregues (Options):** Máscara `255.255.255.0`, Router `192.168.50.1`, DNS `192.168.50.10`, Domain Name `cardeal.local`.

### 2. Análise DNS (`dns.pcapng` — filtro `dns`)
- **Nome(s) consultado(s):** `www.cardeal.local` (`A`), `mail.cardeal.local` (`A`), `cardeal.local` (`MX`).
- **Servidor respondente:** `192.168.50.10` (UDP porta `53`), retornando `192.168.50.10` (`www`), `192.168.50.20` (`mail`) e `10 mail.cardeal.local` (`MX`).
- **Tempo de resposta e detalhes reais observados:** `[INSERIR PRINT / SAÍDA REAL]`

### 3. Análise HTTP (`http.pcapng` — filtro `http || tcp.port == 80`)
- **Handshake TCP:** `SYN` (`cliente` → `192.168.50.10:80`), `SYN, ACK` (`192.168.50.10:80` → `cliente`), `ACK` (`cliente` → `192.168.50.10:80`).
- **Requisição `GET` e URL:** `GET / HTTP/1.1` com `Host: www.cardeal.local` (URL `http://www.cardeal.local/`), respondida com `HTTP/1.1 200 OK`.
- **Números de sequência / portas efêmeras reais observadas:** `[INSERIR PRINT / SAÍDA REAL]`

### 4. Análise E-mail (`email.pcapng` — filtro `smtp || imap`)
- **Quem iniciou a troca:** Na camada de transporte (TCP), a `cliente` inicia a conexão (`SYN` para porta `25` ou `143`). Na **camada de aplicação**, em ambos os protocolos é o **servidor `srv-mail` (`192.168.50.20`)** quem envia o primeiro comando/saudação:
  - **SMTP (porta 25):** `220 mail.cardeal.local ESMTP Postfix (Ubuntu)`, seguido por `EHLO`, `MAIL FROM:<ana@cardeal.local>`, `RCPT TO:<joao@cardeal.local>`, `DATA` e `250 2.0.0 Ok`.
  - **IMAP (porta 143):** `* OK [CAPABILITY ...] Dovecot (Ubuntu) ready.`, seguido pela autenticação em texto claro (`LOGIN`) e leitura da `INBOX`.
- **Trecho real do *Follow TCP Stream*:** `[INSERIR PRINT / SAÍDA REAL]`

---

## h. Justificativas das Decisões

1. **Separação em 4 VMs e rede interna isolada (`lan-cardeal`):** Simula um ambiente corporativo segmentado onde estações e servidores internos não ficam expostos diretamente à rede externa, centralizando o controle de borda e NAT no `gw`.
2. **Abordagem de VMs base limpas + provisionamento modular via SSH/ProxyJump:** Reduz a complexidade e falhas durante a instalação do sistema operacional, permite criar snapshots limpos (`base-limpa`) após o setup básico e garante reprodutibilidade e idempotência por meio de scripts e arquivos de configuração versionados no Git.
3. **DNS exclusivo no DHCP (`option domain-name-servers 192.168.50.10` sem secundário público):** Evita que o `systemd-resolved` do Ubuntu Desktop envie consultas de nomes internos (`*.cardeal.local`) para servidores públicos como `8.8.8.8` (que retornariam `NXDOMAIN`), delegando o encaminhamento externo exclusivamente aos `forwarders` do BIND9 na `srv-web`.
4. **SMTP/IMAP sem TLS (`smtpd_tls_security_level = none` e `ssl = no`):** Decisão estritamente didática para viabilizar a inspeção dos comandos SMTP, credenciais IMAP e corpo das mensagens em texto claro no Wireshark (em produção, STARTTLS/IMAPS seria obrigatório).
5. **Desabilitação da aceleração 3D na `cliente`:** Previne travamentos gráficos e telas pretas comuns no VirtualBox com controlador `VMSVGA` em distribuições Ubuntu Desktop modernas.
6. **Redução de RAM pós-instalação (2 GB → 1 GB nos servidores):** O instalador `subiquity` do Ubuntu Server 26.04.1 LTS exige mais memória durante a extração e instalação; após concluir, os servidores operam com folga em 1 GB de RAM, economizando recursos do host Windows.

---

## i. Dificuldades Encontradas e Soluções Aplicadas

1. **Dovecot 2.4 no Ubuntu 26.04.1 LTS (`SERVERBUG / Permission denied`):**  
   - *Causa:* O Dovecot 2.4 alterou a sintaxe de configuração (`mail_location` substituído por `mail_driver` e `mail_path`) e exige explicitamente `mail_inbox_path = ~/Maildir` para não tentar gravar a INBOX em `/var/mail/`.  
   - *Solução:* Detecção automática da versão do Dovecot em `email/setup.sh`, aplicação do arquivo `dovecot-99-cardeal-24.conf` com `mail_driver = maildir`, `mail_path = ~/Maildir` e `mail_inbox_path = ~/Maildir`, além da criação prévia de `~/Maildir/{cur,new,tmp}` com permissões corretas.
2. **Ordem de configuração do UFW com NAT (`MASQUERADE`) no `gw`:**  
   - *Causa:* Executar `ufw --force reset` após editar `/etc/ufw/before.rules` sobrescreve o bloco `*nat`, removendo o mascaramento da LAN.  
   - *Solução:* Executar `ufw --force reset` obrigatoriamente **antes** de inserir o bloco `*nat` no topo de `/etc/ufw/before.rules`, somado à ativação de `net.ipv4.ip_forward = 1` em `/etc/sysctl.d/` e `/etc/ufw/sysctl.conf` e `DEFAULT_FORWARD_POLICY="ACCEPT"`.
3. **Conflitos do `cloud-init` no Netplan e nomes de interface:**  
   - *Causa:* Alterações manuais no Netplan podem ser sobrescritas no reboot pelo `cloud-init`, e os nomes das placas (`enp0s3`, `enp0s8`, etc.) podem variar conforme a controladora.  
   - *Solução:* Criação de `/etc/cloud/cloud.cfg.d/99-disable-network-config.cfg` (`network: {config: disabled}`) e detecção dinâmica das interfaces nos scripts de rede.
4. **Quebras de linha CRLF ao editar arquivos no Windows:**  
   - *Causa:* Scripts Bash salvos com CRLF falham no Linux com erros como `\r: command not found`.  
   - *Solução:* Configuração de `.gitattributes` forçando `eol=lf` em `*.sh` e arquivos de configuração Linux.
5. **Travamento no boot do Ubuntu Server 26.04.1 LTS sob VirtualBox em modo NEM (Hyper-V / WSL2):**  
   - *Causa (Etapa 1 — `Loading essential drivers`):* Conforme evidenciado em `VBox.log` (`HM: HMR3Init: Attempting fall back to NEM: AMD-V is not available`, `NEMR3Init: Snail execution mode is active!` e `TM: Host/VM is not suitable for using TSC mode 'RealTSCOffset'`), a execução sob `WinHvPlatform.dll` (Hyper-V/WSL2 ativo no Windows) sem HPET causou desvio de `TSC` (`clocksource: 'tsc' skewed`), atrasos de reset AHCI (~8 s na Port 2) e travamento na etapa `Begin: Loading essential drivers ...`.  
   - *Causa (Etapa 2 — Pós-detecção de `e1000` e `sr*` com timestamps fora de ordem e erro `vmwgfx`):* Mesmo após ativar HPET e Host I/O Cache, o uso simultâneo de **2 vCPUs** sob NEM provocou dessincronização de relógio entre núcleos (timestamps fora de ordem como `5.35s`, `14.15s`, `16.20s`) e travamento logo após a enumeração das placas `e1000` e unidades `sr*`. Além disso, em testes *headless*, observou-se o erro `vmwgfx 0000:00:02.0: [drm] *ERROR* vmwgfx seems to be running on an unsupported hypervisor` ao combinar `VMSVGA` com `paravirt-provider kvm`.  
   - *Solução:* Endurecimento completo das VMs em `virtualbox/criar_vms.ps1` e `virtualbox/snapshots.ps1`: uso de **`1` vCPU durante a instalação (`-InstallCpus 1`)** com retorno automático para **`2` vCPUs no pós-instalação (`-OperCpus 2`)**, controlador gráfico **`vboxvga`** nos 3 servidores (`gw`, `srv-web`, `srv-mail`, eliminando o erro do `vmwgfx`), `x86-hpet on`, `rtc-use-utc on`, `paravirt-provider kvm`, `ioapic on`, `x86-pae on`, `nested-hw-virt off`, `accelerate-3d off`, `hostiocache on` na SATA, remoção de áudio/USB nos servidores e elevação da RAM de instalação dos servidores para `3072 MB` (reduzida para `1024 MB` no snapshot). Após instaladas em disco, todas as 4 VMs iniciaram normalmente com `2` vCPUs sob Hyper-V/NEM.
6. **Bloqueio de `apt-get update` no `subiquity` sem NAT ativo (`srv-web`):**  
   - *Causa:* Durante a instalação base da `srv-web` (com a `gw` ainda em imagem base sem NAT configurado), o `subiquity` (`Drivers/_list_drivers/wait_apt`) ficou retido em `/usr/lib/apt/methods/http` tentando alcançar os repositórios externos por haver rota padrão configurada.  
   - *Solução:* Encerramento do processo órfão `/usr/lib/apt/methods/http` via `tty2` para acionar o `fallback: offline-install` na `srv-web` e, para a `srv-mail`, ativação de NAT volátil **apenas em memória** na `gw` (`ip addr` + `ip_forward=1` + `iptables MASQUERADE`, sem persistência em disco para preservar o snapshot `base-limpa`), permitindo instalação limpa sem bloqueios.
7. **Confirmação interativa do `ubuntu-desktop-bootstrap` e disco host cheio (`cliente`):**  
   - *Causa:* Na instalação do Ubuntu Desktop 26.04.1 LTS (`cliente`), o instalador exibiu a tela de revisão de `cidata-cliente-base.iso` aguardando clique/confirmação em **Install**; além disso, durante a cópia da imagem para o disco virtual, a unidade `G:\` do host atingiu `0 GB` livres e o VirtualBox suspendeu a VM (`DrvVD_DISKFULL`).  
   - *Solução:* Confirmação da instalação, liberação de espaço no host (`31,58 GB` livres em `G:\`) e retomada exata do ponto de pausa com `VBoxManage controlvm cliente resume`.
8. **Detecção falsa de porta `:53` ocupada pelo `systemd-resolved` em `dns/00-rede-srv-web.sh`:**  
   - *Causa:* O script verificava apenas `ss -tuln | grep ':53 '`, que casava com o stub local do `systemd-resolved` (`127.0.0.53:53`) antes mesmo de o `bind9` estar instalado, removendo o DNS temporário `8.8.8.8` e impedindo o `apt-get` de resolver `archive.ubuntu.com`.  
   - *Solução:* Ajuste em `dns/00-rede-srv-web.sh` para verificar `systemctl is-active --quiet named` aliado a `192.168.50.10:53`, além de ajustar o `sed` em `dns/setup.sh` para fixar `[192.168.50.10]` somente após o `named` subir.
9. **OpenSSH no Windows (`ProxyJump`, `known_hosts` e aspas no `CreateProcess`) + trava do `unattended-upgrades` na `cliente`:**  
   - *Causa:* O `-J` (`ProxyJump`) do OpenSSH no Windows não repassava `UserKnownHostsFile=/dev/null` ao processo filho de salto e o `CreateProcess` removia aspas internas no comando Python de consulta DHCP; além disso, o `unattended-upgrades` bloqueou `/var/lib/dpkg/lock-frontend` durante a instalação do Firefox `.deb` em `cliente/setup.sh`.  
   - *Solução:* Substituição de `-J` por `ProxyCommand` explícito com `UserKnownHostsFile=NUL` e envio do script Python via Base64 em `deploy/provisionar_tudo.ps1`, além de `DPkg::Lock::Timeout=180` nos comandos `apt-get` de `cliente/setup.sh`.
