# Infraestrutura de Rede — Cardeal Ltda

Projeto acadêmico da disciplina **Redes de Computadores (2026/2)** — **Universidade Federal de Pelotas (UFPel / CDTec)**.

- **Autores:** Wesley Raasch e Gabriel Muller Fischer
- **Abordagem:** 4 máquinas virtuais no VirtualBox instaladas de forma limpa (apenas Ubuntu 26.04.1 LTS + OpenSSH + Git + Curl), com provisionamento modular idempotente posterior via SSH/ProxyJump a partir deste repositório.

---

## 1. Topologia e Plano de Endereçamento

Rede interna isolada (`lan-cardeal`): `192.168.50.0/24`

| VM | SO | RAM (Inst. / Oper.) | CPUs | Disco | Interfaces | IP | Serviços |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `gw` | Ubuntu Server 26.04.1 LTS | 2 GB / 1 GB | 2 | 20 GB | Adp 1: NAT (`127.0.0.1:2222 -> 22`)<br>Adp 2: `lan-cardeal` | DHCP (NAT)<br>`192.168.50.1/24` | Roteamento IPv4, NAT (`MASQUERADE`), DHCP (`isc-dhcp-server`) |
| `srv-web` | Ubuntu Server 26.04.1 LTS | 2 GB / 1 GB | 2 | 20 GB | Adp 1: `lan-cardeal` | `192.168.50.10/24` | DNS (`BIND9`), Web (`Apache2`), Arquivos (`Samba`) |
| `srv-mail` | Ubuntu Server 26.04.1 LTS | 2 GB / 1 GB | 2 | 20 GB | Adp 1: `lan-cardeal` | `192.168.50.20/24` | SMTP (`Postfix` TCP 25), IMAP (`Dovecot` TCP 143) |
| `cliente` | Ubuntu Desktop 26.04.1 LTS | 4 GB / 4 GB | 2 | 25 GB | Adp 1: `lan-cardeal` | DHCP (`192.168.50.100–200`) | Firefox, Thunderbird, Wireshark, `smbclient`, `dnsutils`, `curl` |

Diagrama completo em [topologia/topologia.png](topologia/topologia.png).

**Credenciais padrão de laboratório:** usuário `user` / senha `cardeal123`.  
**Contas de e-mail:** `ana@cardeal.local` e `joao@cardeal.local` (senha `cardeal123`).

---

## 2. Estrutura do Repositório

```text
cardeal-rede/
├── .gitattributes              # Garante LF em scripts/configs Linux
├── .gitignore
├── README.md
├── autoinstall/
│   └── gerar_isos_base.sh      # Gera ISOs cidata-*-base.iso via WSL
├── virtualbox/
│   ├── criar_vms.ps1           # Cria e configura as 4 VMs via VBoxManage
│   └── snapshots.ps1           # Eject ISOs, reduz RAM p/ 1 GB e cria snapshot limpo
├── gateway/                    # IP forwarding, Netplan, UFW + NAT MASQUERADE
├── dhcp/                       # isc-dhcp-server (192.168.50.100-200)
├── dns/                        # Rede estática srv-web + BIND9 (cardeal.local)
├── web/                        # Apache2 + portal interno Cardeal Ltda
├── smb/                        # Samba [cardeal] em /srv/cardeal
├── email/                      # Rede estática srv-mail + Postfix + Dovecot 2.4/2.3
├── cliente/                    # Softwares desktop e permissões Wireshark
├── deploy/
│   └── provisionar_tudo.ps1    # Orquestrador SSH via ProxyJump (Windows -> VMs)
├── tests/
│   └── validar_infra.sh        # Bateria de testes ponta a ponta na cliente
├── topologia/
│   ├── gerar_topologia.py      # Gerador do diagrama de topologia
│   └── topologia.png           # Diagrama da infraestrutura
├── wireshark/
│   └── README.md               # Roteiro e filtros das capturas .pcapng
└── relatorio/
    └── relatorio.md            # Relatório técnico completo
```

---

## 3. Ordem de Execução

### Fase 1 — Gerar ISOs Base (`autoinstall`) no WSL
```bash
cd /mnt/g/VMs/cardeal-rede
bash autoinstall/gerar_isos_base.sh
```
Serão geradas 4 ISOs em `autoinstall/`:
- `cidata-gw-base.iso`
- `cidata-srv-web-base.iso`
- `cidata-srv-mail-base.iso`
- `cidata-cliente-base.iso`

### Fase 2 — Criar as 4 VMs no VirtualBox (PowerShell no Windows)
```powershell
cd g:\VMs\cardeal-rede
.\virtualbox\criar_vms.ps1 `
  -UbuntuServerIso "C:\caminho\ubuntu-26.04.1-live-server-amd64.iso" `
  -UbuntuDesktopIso "C:\caminho\ubuntu-26.04.1-desktop-amd64.iso"
```

### Fase 3 — Instalar Ubuntu Base e Criar Snapshots Limpos
1. As 4 VMs são criadas com **1 vCPU** (`-InstallCpus 1`) durante a instalação (e `vboxvga` nos servidores) para evitar travamentos SMP/TSC no VirtualBox em modo NEM (Hyper-V/WSL2).
2. Inicie a VM `gw` primeiro (para concluir o `autoinstall` com internet via NAT). O Ubuntu Server detecta automaticamente o volume `cidata-gw-base.iso` e desliga ao concluir.
3. Inicie `srv-web`, `srv-mail` e `cliente` e aguarde o desligamento automático de cada uma.
   > **Contingência (se o menu GRUB não iniciar o `autoinstall` ou travar vídeo na `cliente`):** pressione `e` no GRUB e adicione `autoinstall clocksource=hpet nomodeset` antes de `---` (`Ctrl+X` / `F10`). Em último caso, a instalação interativa manual criando apenas o usuário `user` (`cardeal123`) com OpenSSH Server produz exatamente a mesma base limpa para os scripts da Fase 4.
4. Após todas instaladas e desligadas, execute:
   ```powershell
   .\virtualbox\snapshots.ps1
   ```
   Isso ejeta as ISOs, restaura **2 vCPUs** nas 4 VMs (`-OperCpus 2`), reduz a RAM de `gw`, `srv-web` e `srv-mail` para **1 GB** e cria o snapshot `base-limpa`. *(Se o host em modo NEM apresentar instabilidade com 2 vCPUs em operação, utilize `-OperCpus 1`.)*

### Fase 4 — Provisionamento Modular via SSH (Ordem Obrigatória)
Inicie as 4 VMs e execute o orquestrador no Windows:
```powershell
.\deploy\provisionar_tudo.ps1
```
Ordem aplicada: `gw` → `srv-web` → `srv-mail` → `cliente`.

### Fase 5 — Validação e Capturas
Na VM `cliente`:
```bash
bash ~/tests/validar_infra.sh
```
Em seguida, siga [wireshark/README.md](wireshark/README.md) para gerar `dhcp.pcapng`, `dns.pcapng`, `http.pcapng` e `email.pcapng`.

---

## 4. Comandos SSH Úteis (a partir do host Windows)

Acesso direto ao Gateway (`gw`):
```powershell
ssh -p 2222 user@127.0.0.1
```

Acesso aos servidores internos via `ProxyJump` (`-J`):
```powershell
# srv-web (192.168.50.10)
ssh -J user@127.0.0.1:2222 user@192.168.50.10

# srv-mail (192.168.50.20)
ssh -J user@127.0.0.1:2222 user@192.168.50.20

# cliente (substitua pelo IP DHCP exibido no gateway ou na própria VM)
ssh -J user@127.0.0.1:2222 user@192.168.50.100
```
