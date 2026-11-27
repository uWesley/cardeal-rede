#!/usr/bin/env python3
"""
Gera relatorio/relatorio_cardeal.pdf a partir de HTML/CSS estilizado para A4
usando Chrome/Edge headless, incorporando automaticamente figuras de relatorio/figuras/.
"""
import html
import os
import pathlib
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
REL_DIR = ROOT / "relatorio"
FIG_DIR = REL_DIR / "figuras"
OUT_HTML = REL_DIR / "_relatorio_tmp.html"
OUT_PDF = REL_DIR / "relatorio_cardeal.pdf"


def build_figures_html() -> str:
    if not FIG_DIR.is_dir():
        return ""
    exts = {".png", ".jpg", ".jpeg", ".webp"}
    imgs = sorted(p for p in FIG_DIR.iterdir() if p.suffix.lower() in exts and p.is_file())
    if not imgs:
        return ""
    blocks = ["<h3>Evidências Visuais (Capturas de Tela)</h3>"]
    for idx, img in enumerate(imgs, start=1):
        uri = img.as_uri()
        legenda = html.escape(img.stem.replace("_", " ").replace("-", " ").capitalize())
        blocks.append(
            f'<figure class="screenshot">'
            f'<img src="{uri}" alt="{legenda}" />'
            f'<figcaption>Figura {idx + 1}: {legenda} (<code>relatorio/figuras/{html.escape(img.name)}</code>)</figcaption>'
            f'</figure>'
        )
    return "\n".join(blocks)


def find_browser() -> str:
    candidates = [
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
    ]
    for c in candidates:
        if os.path.isfile(c):
            return c
    raise FileNotFoundError("Nenhum navegador Chromium (Chrome/Edge) encontrado para gerar o PDF.")


HTML_TEMPLATE = r"""<!DOCTYPE html>
<html lang="pt-BR">
<head>
<meta charset="UTF-8" />
<title>Relatório Técnico — Infraestrutura de Rede da Cardeal Ltda</title>
<style>
  @page {
    size: A4;
    margin: 20mm 18mm 20mm 18mm;
    @top-left {
      content: "UFPel — Engenharia da Computação | Redes de Computadores (2026/2)";
      font-family: "Segoe UI", Arial, sans-serif;
      font-size: 8pt;
      color: #64748b;
    }
    @top-right {
      content: "Cardeal Ltda";
      font-family: "Segoe UI", Arial, sans-serif;
      font-size: 8pt;
      color: #64748b;
    }
    @bottom-center {
      content: "Página " counter(page) " de " counter(pages);
      font-family: "Segoe UI", Arial, sans-serif;
      font-size: 8.5pt;
      color: #475569;
    }
  }
  @page :first {
    @top-left { content: none; }
    @top-right { content: none; }
    @bottom-center { content: none; }
  }

  * { box-sizing: border-box; }
  body {
    font-family: "Segoe UI", "Liberation Sans", Arial, sans-serif;
    font-size: 10.5pt;
    line-height: 1.5;
    color: #1e293b;
    margin: 0;
    padding: 0;
  }

  /* Capa */
  .cover {
    page-break-after: always;
    display: flex;
    flex-direction: column;
    justify-content: space-between;
    min-height: 252mm;
    text-align: center;
    padding: 12mm 6mm;
  }
  .cover-inst {
    font-size: 12pt;
    font-weight: 700;
    color: #0f172a;
    letter-spacing: 0.4px;
    text-transform: uppercase;
  }
  .cover-subinst {
    font-size: 10.5pt;
    color: #334155;
    margin-top: 4px;
  }
  .cover-title-box {
    border-top: 2.5px solid #1b4f72;
    border-bottom: 2.5px solid #1b4f72;
    padding: 18px 12px;
    margin: 24mm 0 14mm 0;
  }
  .cover-title {
    font-size: 21pt;
    font-weight: 800;
    color: #1b4f72;
    margin: 0 0 10px 0;
  }
  .cover-subtitle {
    font-size: 12pt;
    color: #334155;
    margin: 0;
  }
  .cover-meta-card {
    background: #f1f6fa;
    border: 1px solid #b8d0e4;
    border-radius: 6px;
    padding: 14px 18px;
    text-align: left;
    font-size: 9.8pt;
    margin: 0 auto;
    width: 92%;
  }
  .cover-meta-card p { margin: 5px 0; }
  .cover-authors {
    margin-top: 22mm;
    font-size: 11.5pt;
    color: #0f172a;
  }
  .cover-footer {
    font-size: 10.5pt;
    color: #475569;
    margin-top: 10mm;
  }

  /* Títulos */
  h1 {
    font-size: 14.5pt;
    color: #1b4f72;
    border-bottom: 1.5px solid #cbd5e1;
    padding-bottom: 4px;
    margin-top: 18px;
    margin-bottom: 10px;
    page-break-after: avoid;
  }
  h2 {
    font-size: 12pt;
    color: #1e3a5f;
    margin-top: 14px;
    margin-bottom: 6px;
    page-break-after: avoid;
  }
  h3 {
    font-size: 10.8pt;
    color: #2c5282;
    margin-top: 11px;
    margin-bottom: 5px;
    page-break-after: avoid;
  }

  p { margin: 0 0 8px 0; text-align: justify; }
  ul, ol { margin: 4px 0 10px 0; padding-left: 20px; }
  li { margin-bottom: 4px; text-align: justify; }

  code {
    font-family: "Cascadia Mono", "Consolas", "Courier New", monospace;
    font-size: 9pt;
    background: #f1f5f9;
    padding: 1px 4px;
    border-radius: 3px;
    color: #0f172a;
  }

  pre {
    font-family: "Cascadia Mono", "Consolas", "Courier New", monospace;
    font-size: 8.1pt;
    line-height: 1.38;
    background: #f8fafc;
    border: 1px solid #cbd5e1;
    border-left: 3.5px solid #1b4f72;
    border-radius: 4px;
    padding: 8px 10px;
    white-space: pre-wrap;
    word-break: break-word;
    margin: 6px 0 12px 0;
    break-inside: avoid;
  }

  /* Tabelas */
  table {
    width: 100%;
    border-collapse: collapse;
    margin: 8px 0 14px 0;
    font-size: 8.8pt;
    break-inside: avoid;
  }
  caption {
    font-weight: 700;
    color: #1e3a5f;
    margin-bottom: 5px;
    text-align: left;
    font-size: 9.5pt;
  }
  th, td {
    border: 1px solid #cbd5e1;
    padding: 5px 7px;
    text-align: left;
    vertical-align: top;
  }
  th {
    background: #1b4f72;
    color: #ffffff;
    font-weight: 600;
  }
  tr:nth-child(even) td { background: #f8fafc; }

  /* Figuras */
  figure {
    margin: 10px 0 14px 0;
    text-align: center;
    break-inside: avoid;
  }
  figure.screenshot img {
    max-width: 96%;
    max-height: 135mm;
    border: 1px solid #cbd5e1;
    border-radius: 4px;
  }
  figcaption {
    font-size: 8.8pt;
    color: #475569;
    margin-top: 5px;
    font-style: italic;
  }

  .toc-box {
    background: #f8fafc;
    border: 1px solid #cbd5e1;
    border-radius: 5px;
    padding: 12px 16px;
    margin-bottom: 16px;
    break-inside: avoid;
  }
  .toc-box h2 { margin-top: 0; color: #1b4f72; }
  .toc-list { list-style: none; padding-left: 0; margin: 0; columns: 2; column-gap: 20px; font-size: 9.5pt; }
  .toc-list li { margin-bottom: 4px; text-align: left; }

  .badge-pass {
    display: inline-block;
    background: #dcfce7;
    color: #166534;
    border: 1px solid #86efac;
    border-radius: 4px;
    padding: 1px 6px;
    font-weight: 700;
    font-size: 8.5pt;
  }
</style>
</head>
<body>

<!-- ==================== CAPA ==================== -->
<div class="cover">
  <div>
    <div class="cover-inst">Universidade Federal de Pelotas (UFPel)</div>
    <div class="cover-subinst">Centro de Desenvolvimento Tecnológico (CDTec) — Engenharia da Computação</div>
    <div class="cover-subinst">Disciplina: Redes de Computadores (2026/2)</div>
  </div>

  <div>
    <div class="cover-title-box">
      <h1 class="cover-title" style="border:none; margin:0 0 8px 0;">Infraestrutura de Rede Corporativa Simulada — Cardeal Ltda</h1>
      <p class="cover-subtitle">Projeto, Automação, Provisionamento Modular, Validação Ponta a Ponta e Análise de Protocolos</p>
    </div>

    <div class="cover-meta-card">
      <p><strong>Hipervisor:</strong> Oracle VirtualBox <code>7.2.20r175154</code> (Windows 11 em modo NEM / Hyper-V)</p>
      <p><strong>Sistemas Operacionais:</strong> Ubuntu Server e Ubuntu Desktop <code>26.04.1 LTS</code></p>
      <p><strong>Serviços Implantados:</strong> Gateway/NAT (<code>UFW/iptables</code>), DHCP (<code>isc-dhcp-server</code>), DNS (<code>BIND9</code>), Web (<code>Apache2</code>), Arquivos (<code>Samba</code>), E-mail (<code>Postfix</code> + <code>Dovecot 2.4.2</code>) e Capturas (<code>Wireshark/tshark/dumpcap</code>)</p>
      <p><strong>Validação Automatizada:</strong> <span class="badge-pass">PASS=12 | FAIL=0</span> (<code>tests/validar_infra.sh</code>)</p>
    </div>
  </div>

  <div>
    <div class="cover-authors">
      <strong>Autores:</strong><br/>
      Wesley Raasch<br/>
      Gabriel Muller Fischer
    </div>
    <div class="cover-footer">
      Pelotas — RS<br/>
      Novembro de 2026
    </div>
  </div>
</div>

<!-- ==================== SUMARIO ==================== -->
<div class="toc-box">
  <h2>Sumário</h2>
  <ul class="toc-list">
    <li><strong>1.</strong> Infraestrutura, Versões e Topologia</li>
    <li><strong>2.</strong> Configuração das VMs e Endereçamento IP</li>
    <li><strong>3.</strong> Metodologia Passo a Passo (Fases 1, 2 e 3)</li>
    <li><strong>4.</strong> Pilha de Protocolos (Aplicação à Rede)</li>
    <li><strong>5.</strong> Validação, Evidências e Análise de Pacotes</li>
    <li><strong>6.</strong> Justificativas das Decisões Arquiteturais</li>
    <li><strong>7.</strong> Dificuldades Encontradas e Soluções</li>
    <li><strong>8.</strong> Conclusão</li>
  </ul>
</div>

<!-- ==================== 1. INFRAESTRUTURA E VERSOES ==================== -->
<h1>1. Infraestrutura, Versões e Topologia</h1>

<p>A infraestrutura projetada para a empresa fictícia <strong>Cardeal Ltda</strong> implementa uma rede interna isolada (<code>lan-cardeal</code>, sub-rede <code>192.168.50.0/24</code>) interligada à Internet exclusivamente por meio de um gateway dedicado (<code>gw</code>) com NAT (<code>MASQUERADE</code>). Toda a rede interna utiliza resolução de nomes própria sob o domínio <code>cardeal.local</code>.</p>

<p>O ambiente foi construído com a abordagem de <strong>VMs base limpas</strong> (apenas Ubuntu 26.04.1 LTS, OpenSSH Server, Git e Curl instalados via <code>autoinstall</code>) seguida de <strong>provisionamento modular idempotente via SSH</strong>, mantendo toda a configuração versionada em repositório Git.</p>

<h2>1.1 Topologia da Rede</h2>
<ul>
  <li><strong><code>gw</code> (Gateway + DHCP):</strong> Roteador de borda com encaminhamento IPv4, NAT via UFW/iptables e servidor DHCP (<code>isc-dhcp-server</code>) distribuindo <code>192.168.50.100</code> a <code>192.168.50.200</code>.</li>
  <li><strong><code>srv-web</code> (DNS + Web + Arquivos SMB):</strong> Servidor interno hospedando DNS autoritativo/recursivo (<code>BIND9</code>), portal corporativo (<code>Apache2</code>) e compartilhamento de arquivos (<code>Samba</code>).</li>
  <li><strong><code>srv-mail</code> (Correio Eletrônico):</strong> Servidor dedicado com <code>Postfix</code> (SMTP porta 25) e <code>Dovecot 2.4.2</code> (IMAP porta 143) em texto claro na LAN para análise didática de pacotes.</li>
  <li><strong><code>cliente</code> (Estação de Trabalho):</strong> Ubuntu Desktop 26.04.1 LTS configurado via DHCP para validação como usuário final e capturas Wireshark sem <code>sudo</code>.</li>
</ul>

<figure>
<svg viewBox="0 0 760 320" width="96%" xmlns="http://www.w3.org/2000/svg" style="font-family: 'Segoe UI', Arial, sans-serif;">
  <defs>
    <marker id="arrow" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
      <path d="M 0 1 L 10 5 L 0 9 z" fill="#1b4f72"/>
    </marker>
  </defs>

  <!-- Host / Internet -->
  <ellipse cx="380" cy="34" rx="145" ry="24" fill="#f1f5f9" stroke="#64748b" stroke-width="1.6"/>
  <text x="380" y="30" text-anchor="middle" font-size="11" font-weight="700" fill="#0f172a">Host Windows 11 / Internet</text>
  <text x="380" y="45" text-anchor="middle" font-size="9.5" fill="#475569">NAT VirtualBox (10.0.2.0/24)</text>

  <!-- Link Internet -> gw -->
  <line x1="380" y1="58" x2="380" y2="82" stroke="#1b4f72" stroke-width="1.8" marker-end="url(#arrow)" marker-start="url(#arrow)"/>
  <text x="392" y="74" font-size="9" fill="#334155">Port-Forward 127.0.0.1:2222 → 22</text>

  <!-- gw -->
  <rect x="230" y="84" width="300" height="68" rx="6" fill="#ebf5fb" stroke="#1b4f72" stroke-width="1.8"/>
  <text x="380" y="102" text-anchor="middle" font-size="11.5" font-weight="700" fill="#1b4f72">gw (Ubuntu Server 26.04.1 LTS)</text>
  <text x="380" y="118" text-anchor="middle" font-size="9.5" fill="#1e293b">WAN: 10.0.2.15/24 | LAN: 192.168.50.1/24</text>
  <text x="380" y="134" text-anchor="middle" font-size="9.5" fill="#334155">UFW/iptables (MASQUERADE) + isc-dhcp-server</text>

  <!-- Link gw -> LAN -->
  <line x1="380" y1="152" x2="380" y2="176" stroke="#1b4f72" stroke-width="2" marker-end="url(#arrow)" marker-start="url(#arrow)"/>
  <text x="392" y="168" font-size="9" fill="#334155">enp0s8</text>

  <!-- Barramento lan-cardeal -->
  <rect x="40" y="178" width="680" height="28" rx="4" fill="#d6eaf8" stroke="#1b4f72" stroke-width="1.8"/>
  <text x="380" y="196" text-anchor="middle" font-size="11" font-weight="700" fill="#1b4f72">Rede Interna VirtualBox: lan-cardeal (192.168.50.0/24)</text>

  <!-- Links LAN -> VMs -->
  <line x1="145" y1="206" x2="145" y2="232" stroke="#1b4f72" stroke-width="1.8" marker-end="url(#arrow)" marker-start="url(#arrow)"/>
  <line x1="380" y1="206" x2="380" y2="232" stroke="#1b4f72" stroke-width="1.8" marker-end="url(#arrow)" marker-start="url(#arrow)"/>
  <line x1="615" y1="206" x2="615" y2="232" stroke="#1b4f72" stroke-width="1.8" marker-end="url(#arrow)" marker-start="url(#arrow)"/>

  <!-- srv-web -->
  <rect x="45" y="234" width="200" height="76" rx="6" fill="#ebf5fb" stroke="#1b4f72" stroke-width="1.8"/>
  <text x="145" y="252" text-anchor="middle" font-size="11" font-weight="700" fill="#1b4f72">srv-web</text>
  <text x="145" y="267" text-anchor="middle" font-size="9.5" fill="#1e293b">IP: 192.168.50.10/24</text>
  <text x="145" y="282" text-anchor="middle" font-size="9" fill="#334155">BIND9 (53) • Apache2 (80)</text>
  <text x="145" y="296" text-anchor="middle" font-size="9" fill="#334155">Samba [cardeal] (445)</text>

  <!-- srv-mail -->
  <rect x="280" y="234" width="200" height="76" rx="6" fill="#ebf5fb" stroke="#1b4f72" stroke-width="1.8"/>
  <text x="380" y="252" text-anchor="middle" font-size="11" font-weight="700" fill="#1b4f72">srv-mail</text>
  <text x="380" y="267" text-anchor="middle" font-size="9.5" fill="#1e293b">IP: 192.168.50.20/24</text>
  <text x="380" y="282" text-anchor="middle" font-size="9" fill="#334155">Postfix SMTP (25)</text>
  <text x="380" y="296" text-anchor="middle" font-size="9" fill="#334155">Dovecot 2.4.2 IMAP (143)</text>

  <!-- cliente -->
  <rect x="515" y="234" width="200" height="76" rx="6" fill="#ebf5fb" stroke="#1b4f72" stroke-width="1.8"/>
  <text x="615" y="252" text-anchor="middle" font-size="11" font-weight="700" fill="#1b4f72">cliente (Desktop)</text>
  <text x="615" y="267" text-anchor="middle" font-size="9.5" fill="#1e293b">IP: 192.168.50.100/24 (DHCP)</text>
  <text x="615" y="282" text-anchor="middle" font-size="9" fill="#334155">Firefox • Thunderbird • smbclient</text>
  <text x="615" y="296" text-anchor="middle" font-size="9" fill="#334155">Wireshark / dumpcap / tshark</text>
</svg>
<figcaption>Figura 1: Topologia lógica e física da infraestrutura da Cardeal Ltda.</figcaption>
</figure>

<h2>1.2 Ambiente Host e Versões dos Softwares</h2>

<table>
  <caption>Tabela 1: Versões do ambiente de virtualização, sistemas operacionais e serviços.</caption>
  <thead>
    <tr><th>Componente</th><th>Versão / Especificação</th><th>Função no Projeto</th></tr>
  </thead>
  <tbody>
    <tr><td>Host / Hipervisor</td><td>Windows 11 + VirtualBox <code>7.2.20r175154</code></td><td>Execução das 4 VMs em modo NEM (<code>WinHvPlatform.dll</code> / Hyper-V)</td></tr>
    <tr><td>SO Servidores (<code>gw</code>, <code>srv-web</code>, <code>srv-mail</code>)</td><td>Ubuntu Server <code>26.04.1 LTS</code></td><td>Base limpa para roteamento, DHCP, DNS, Web, SMB e E-mail</td></tr>
    <tr><td>SO Estação (<code>cliente</code>)</td><td>Ubuntu Desktop <code>26.04.1 LTS</code></td><td>Estação de trabalho para testes gráficos, CLI e capturas</td></tr>
    <tr><td>Firewall / NAT</td><td><code>UFW</code> + <code>iptables</code> (<code>MASQUERADE</code>)</td><td>Borda WAN/LAN e encaminhamento IPv4 (<code>ip_forward = 1</code>)</td></tr>
    <tr><td>DHCP / DNS</td><td><code>isc-dhcp-server</code> + <code>BIND9</code> (<code>named</code>)</td><td>Concessão IP na LAN e zona <code>cardeal.local</code> + forwarders</td></tr>
    <tr><td>Web / Arquivos</td><td><code>Apache2</code> + <code>Samba</code> (SMB2/SMB3)</td><td>Portal <code>www.cardeal.local</code> e share autenticado <code>[cardeal]</code></td></tr>
    <tr><td>Correio Eletrônico</td><td><code>Postfix</code> (SMTP) + <code>Dovecot 2.4.2</code> (IMAP)</td><td>Entrega e leitura em texto claro (<code>Maildir</code>, sem TLS)</td></tr>
    <tr><td>Análise e Automação</td><td><code>Wireshark</code> / <code>tshark</code> / <code>dumpcap</code> + PowerShell / Bash / Git</td><td>Captura sem <code>sudo</code>, inspeção de pacotes e orquestração</td></tr>
  </tbody>
</table>

<!-- ==================== 2. HARDWARE E ENDERECAMENTO ==================== -->
<h1>2. Configuração das VMs e Plano de Endereçamento IP</h1>

<table>
  <caption>Tabela 2: Hardware virtual alocado e interfaces configuradas nas 4 VMs.</caption>
  <thead>
    <tr><th>VM</th><th>RAM (Inst. / Oper.)</th><th>vCPUs (Inst. / Oper.)</th><th>Disco VDI</th><th>Vídeo / VRAM</th><th>Interfaces VirtualBox</th></tr>
  </thead>
  <tbody>
    <tr><td><code>gw</code></td><td>3072 MB / 1024 MB</td><td>1 / 2</td><td>20 GB</td><td><code>vboxvga</code> / 32 MB</td><td>Adp 1: NAT (<code>2222→22</code>)<br/>Adp 2: <code>lan-cardeal</code></td></tr>
    <tr><td><code>srv-web</code></td><td>3072 MB / 1024 MB</td><td>1 / 2</td><td>20 GB</td><td><code>vboxvga</code> / 32 MB</td><td>Adp 1: <code>lan-cardeal</code></td></tr>
    <tr><td><code>srv-mail</code></td><td>3072 MB / 1024 MB</td><td>1 / 2</td><td>20 GB</td><td><code>vboxvga</code> / 32 MB</td><td>Adp 1: <code>lan-cardeal</code></td></tr>
    <tr><td><code>cliente</code></td><td>4096 MB / 4096 MB</td><td>1 / 4</td><td>25 GB</td><td><code>vmsvga</code> / 128 MB (3D OFF)</td><td>Adp 1: <code>lan-cardeal</code></td></tr>
  </tbody>
</table>

<table>
  <caption>Tabela 3: Plano de endereçamento IP da rede <code>lan-cardeal</code> (<code>192.168.50.0/24</code>).</caption>
  <thead>
    <tr><th>Host</th><th>Interface / Rede</th><th>Endereço IP</th><th>Gateway</th><th>DNS</th><th>Observações</th></tr>
  </thead>
  <tbody>
    <tr><td><code>gw</code> (WAN)</td><td>Adp 1 (NAT)</td><td><code>10.0.2.15/24</code> (DHCP)</td><td><code>10.0.2.2</code></td><td>NAT VirtualBox</td><td>Port-forward <code>127.0.0.1:2222→22</code></td></tr>
    <tr><td><code>gw</code> (LAN)</td><td>Adp 2 (<code>lan-cardeal</code>)</td><td><code>192.168.50.1/24</code> (estático)</td><td>—</td><td>—</td><td>Escopo DHCP <code>.100</code>–<code>.200</code></td></tr>
    <tr><td><code>srv-web</code></td><td>Adp 1 (<code>lan-cardeal</code>)</td><td><code>192.168.50.10/24</code> (estático)</td><td><code>192.168.50.1</code></td><td><code>192.168.50.10</code></td><td>Zona <code>cardeal.local</code> + forwarders</td></tr>
    <tr><td><code>srv-mail</code></td><td>Adp 1 (<code>lan-cardeal</code>)</td><td><code>192.168.50.20/24</code> (estático)</td><td><code>192.168.50.1</code></td><td><code>192.168.50.10</code></td><td>SMTP 25 e IMAP 143 sem TLS</td></tr>
    <tr><td><code>cliente</code></td><td>Adp 1 (<code>lan-cardeal</code>)</td><td><code>192.168.50.100/24</code> (DHCP)</td><td><code>192.168.50.1</code></td><td><code>192.168.50.10</code></td><td>Concedido por <code>isc-dhcp-server</code></td></tr>
  </tbody>
</table>

<!-- ==================== 3. METODOLOGIA ==================== -->
<h1>3. Metodologia Passo a Passo (Fases 1, 2 e 3)</h1>

<h2>3.1 Fase 1 — Organização Modular e Versionamento Git</h2>
<p>O repositório <code>cardeal-rede</code> foi estruturado por módulos independentes (<code>autoinstall/</code>, <code>virtualbox/</code>, <code>deploy/</code>, <code>gateway/</code>, <code>dhcp/</code>, <code>dns/</code>, <code>web/</code>, <code>smb/</code>, <code>email/</code>, <code>cliente/</code>, <code>tests/</code>, <code>wireshark/</code>, <code>topologia/</code> e <code>relatorio/</code>). O arquivo <code>.gitattributes</code> impôs quebras de linha <code>LF</code> em todos os scripts <code>*.sh</code> e arquivos de configuração Linux editados no Windows.</p>

<h2>3.2 Fase 2 — ISOs <code>cidata</code>, Endurecimento NEM e Snapshots <code>base-limpa</code></h2>
<ol>
  <li><strong>Geração das ISOs <code>autoinstall</code>:</strong> <code>autoinstall/gerar_isos_base.sh</code> gerou quatro imagens <code>cidata-*-base.iso</code> contendo <code>user-data</code> e <code>meta-data</code> para instalar apenas o sistema base, usuário <code>user</code> (senha <code>cardeal123</code>, <code>sudo NOPASSWD</code>), OpenSSH Server, Git e Curl.</li>
  <li><strong>Criação e endurecimento das VMs:</strong> <code>virtualbox/criar_vms.ps1</code> aplicou <code>--x86-hpet on</code>, <code>--rtc-use-utc on</code>, <code>--paravirt-provider kvm</code>, <code>--ioapic on</code>, <code>--x86-pae on</code>, <code>--nested-hw-virt off</code>, <code>--accelerate-3d off</code>, <code>--hostiocache on</code> na controladora SATA, <code>-InstallCpus 1</code>, controlador gráfico <code>vboxvga</code> nos 3 servidores e desativação de áudio/USB nos servidores.</li>
  <li><strong>Snapshots <code>base-limpa</code>:</strong> Concluídas as instalações, <code>virtualbox/snapshots.ps1</code> alterou as VMs para <code>-OperCpus 2</code>, reduziu a RAM dos servidores para <code>1024 MB</code> e registrou o snapshot <code>base-limpa</code> nas 4 máquinas.</li>
</ol>

<h2>3.3 Fase 3 — Provisionamento Modular via SSH e Snapshots <code>02-servicos-ativos</code></h2>
<p>O orquestrador <code>deploy/provisionar_tudo.ps1</code> copiou os diretórios de cada serviço e executou os scripts idempotentes na ordem <code>gw</code> → <code>srv-web</code> → <code>srv-mail</code> → <code>cliente</code> usando a <code>gw</code> (<code>127.0.0.1:2222</code>) como salto SSH (<code>ProxyCommand</code>):</p>
<ul>
  <li><strong><code>gw</code> (<code>gateway/setup.sh</code> + <code>dhcp/setup.sh</code>):</strong> Desabilitou gerenciamento de rede pelo <code>cloud-init</code>, configurou <code>192.168.50.1/24</code>, ativou <code>net.ipv4.ip_forward = 1</code>, executou <code>ufw --force reset</code> antes de inserir o bloco <code>*nat</code> (<code>MASQUERADE</code>) em <code>/etc/ufw/before.rules</code> e subiu o <code>isc-dhcp-server</code> entregando IP, gateway e DNS exclusivo <code>192.168.50.10</code>.</li>
  <li><strong><code>srv-web</code> (<code>dns/</code> + <code>web/</code> + <code>smb/</code>):</strong> Configurou IP estático <code>192.168.50.10/24</code>, zona master <code>cardeal.local</code> no <code>BIND9</code> (<code>ns</code>, <code>gw</code>, <code>www</code>, <code>mail</code> e <code>MX 10 mail.cardeal.local</code>) com forwarders <code>8.8.8.8</code>/<code>1.1.1.1</code>, VirtualHost <code>www.cardeal.local</code> no <code>Apache2</code> e compartilhamento Samba <code>[cardeal]</code> em <code>/srv/cardeal</code> (<code>producao</code>, <code>projetos</code> e <code>README_CARDEAL.txt</code>).</li>
  <li><strong><code>srv-mail</code> (<code>email/00-rede-srv-mail.sh</code> + <code>email/setup.sh</code>):</strong> Configurou IP <code>192.168.50.20/24</code>, <code>Postfix</code> (porta 25, <code>smtpd_tls_security_level = none</code>) e <code>Dovecot 2.4.2</code> (porta 143, <code>ssl = no</code>, <code>mail_driver = maildir</code>, <code>mail_path = ~/Maildir</code>, <code>mail_inbox_path = ~/Maildir</code>), com contas <code>wesley</code>, <code>gabriel</code> e <code>teste</code>.</li>
  <li><strong><code>cliente</code> (<code>cliente/setup.sh</code>):</strong> Instalou Firefox (<code>.deb</code> oficial), Thunderbird, <code>smbclient</code>, <code>dnsutils</code>, <code>wireshark-common</code>, <code>tshark</code> e configurou <code>dumpcap</code> com capacidades <code>cap_net_raw,cap_net_admin=eip</code> para captura sem <code>sudo</code>. Ao final, todas as 4 VMs receberam o snapshot <code>02-servicos-ativos</code>.</li>
</ul>

<!-- ==================== 4. PILHA DE PROTOCOLOS ==================== -->
<h1>4. Pilha de Protocolos (Camada de Aplicação à Rede)</h1>

<table>
  <caption>Tabela 4: Pilha de protocolos TCP/IP por serviço implantado.</caption>
  <thead>
    <tr><th>Serviço</th><th>Camada de Aplicação</th><th>Transporte</th><th>Rede (IPv4)</th><th>Papel na Infraestrutura</th></tr>
  </thead>
  <tbody>
    <tr><td><strong>DHCP</strong></td><td>DHCP (<code>BOOTP/DHCP</code>)</td><td>UDP (<code>68</code> cli / <code>67</code> srv)</td><td><code>0.0.0.0</code> / <code>255.255.255.255</code></td><td>Concessão automática de IP, rota e DNS</td></tr>
    <tr><td><strong>DNS</strong></td><td>DNS (<code>A</code>, <code>MX</code>, <code>NS</code>)</td><td>UDP <code>53</code> / TCP <code>53</code></td><td><code>192.168.50.0/24</code> e externo</td><td>Resolução <code>*.cardeal.local</code> e forwarding</td></tr>
    <tr><td><strong>Web</strong></td><td>HTTP/1.1 (<code>GET /</code>, <code>200 OK</code>)</td><td>TCP (<code>80</code> / efêmera)</td><td><code>192.168.50.100 → .10</code></td><td>Portal corporativo interno</td></tr>
    <tr><td><strong>Arquivos</strong></td><td>SMB2/SMB3 (CIFS/Samba)</td><td>TCP (<code>445</code>)</td><td><code>192.168.50.100 → .10</code></td><td>Compartilhamento autenticado <code>[cardeal]</code></td></tr>
    <tr><td><strong>E-mail (Envio)</strong></td><td>SMTP (<code>220</code>, <code>EHLO</code>, <code>DATA</code>)</td><td>TCP (<code>25</code>, sem TLS)</td><td><code>192.168.50.100 → .20</code></td><td>Submissão e entrega local para <code>cardeal.local</code></td></tr>
    <tr><td><strong>E-mail (Leitura)</strong></td><td>IMAP4rev1 (<code>LOGIN</code>, <code>FETCH</code>)</td><td>TCP (<code>143</code>, sem TLS)</td><td><code>192.168.50.100 → .20</code></td><td>Leitura de mensagens em texto claro</td></tr>
    <tr><td><strong>NAT / Borda</strong></td><td>— (transparente)</td><td>TCP / UDP / ICMP</td><td><code>MASQUERADE</code> LAN → WAN</td><td>Tradução de endereços privados na <code>gw</code></td></tr>
  </tbody>
</table>

<!-- ==================== 5. VALIDACAO E ANALISE ==================== -->
<h1>5. Validação Ponta a Ponta, Evidências e Análise de Pacotes</h1>

<h2>5.1 Bateria Automatizada (<code>tests/validar_infra.sh</code>)</h2>
<pre>======================================================================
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
[PASS] dig www.cardeal.local -&gt; 192.168.50.10
[PASS] dig mail.cardeal.local -&gt; 192.168.50.20
[PASS] dig cardeal.local MX -&gt; 10 mail.cardeal.local.
[PASS] Forwarding DNS externo (example.com) -&gt; 104.20.23.154

--- 4. Servidor Web (HTTP 80) ---
[PASS] GET http://www.cardeal.local/ -&gt; HTTP 200 (conteúdo Cardeal válido)

--- 5. Compartilhamento de Arquivos (SMB 445) ---
[PASS] smbclient //192.168.50.10/cardeal listou 'producao' e 'projetos'

--- 6. Correio Eletrônico (SMTP 25 + IMAP 143) ---
IMAP STATUS: INBOX (MESSAGES 1)
[PASS] Envio SMTP (wesley -&gt; gabriel) e leitura IMAP STATUS INBOX (MESSAGES) validados

--- 7. Captura Wireshark / dumpcap sem sudo ---
[PASS] dumpcap capturou pacotes sem sudo (/tmp/teste_cardeal_8927.pcapng)

======================================================================
 Resumo: PASS=12 | FAIL=0
======================================================================</pre>

<h2>5.2 Evidência SMB (<code>smbclient</code>)</h2>
<pre>$ smbclient //192.168.50.10/cardeal -U user%cardeal123 -c "ls"
  .                                   D        0  Thu Nov 26 20:08:01 2026
  ..                                  D        0  Thu Nov 26 20:08:01 2026
  producao                            D        0  Thu Nov 26 20:08:01 2026
  README_CARDEAL.txt                  N      203  Thu Nov 26 20:08:01 2026
  projetos                            D        0  Thu Nov 26 20:08:01 2026

		20463184 blocks of size 1024. 12128144 blocks available</pre>

<h2>5.3 Análise Real das Capturas Wireshark (<code>tshark</code>)</h2>

<h3>1. DHCP (<code>wireshark/dhcp.pcapng</code> — filtro <code>dhcp || bootp</code>)</h3>
<p>Na reconexão da interface <code>enp0s3</code>, o cliente executou o ciclo <em>INIT-REBOOT</em> (<code>Transaction ID 0xecf88ce</code>): <strong>Request</strong> (<code>0.0.0.0:68 → 255.255.255.255:67</code>) seguido de <strong>ACK</strong> (<code>192.168.50.1:67 → 192.168.50.100:68</code>), entregando IP <code>192.168.50.100</code>, máscara <code>255.255.255.0</code>, Router <code>192.168.50.1</code>, DNS <code>192.168.50.10</code> e domínio <code>cardeal.local</code>.</p>
<pre>    2 0.517993927      0.0.0.0 → 255.255.255.255 DHCP 333 DHCP Request  - Transaction ID 0xecf88ce
    3 0.517993927 192.168.50.1 → 192.168.50.100  DHCP 342 DHCP ACK      - Transaction ID 0xecf88ce</pre>

<h3>2. DNS (<code>wireshark/dns.pcapng</code> — filtro <code>dns</code>)</h3>
<p>Consultas autoritativas internas respondidas em <code>0,000 ms</code> a <code>5,000 ms</code> pelo <code>BIND9</code> (<code>192.168.50.10</code>, UDP 53) e consulta externa (<code>example.com</code>) resolvida via forwarding em <code>24,000 ms</code>:</p>
<pre>    3 2.026986751 192.168.50.100 → 192.168.50.10 DNS 100 Standard query 0x33c6 A www.cardeal.local OPT
    4 2.026986751 192.168.50.10 → 192.168.50.100 DNS 132 Standard query response 0x33c6 A www.cardeal.local A 192.168.50.10 OPT
    7 2.040986659 192.168.50.100 → 192.168.50.10 DNS 101 Standard query 0xbfc4 A mail.cardeal.local OPT
    8 2.045986627 192.168.50.10 → 192.168.50.100 DNS 133 Standard query response 0xbfc4 A mail.cardeal.local A 192.168.50.20 OPT
   11 2.060986528 192.168.50.100 → 192.168.50.10 DNS 96 Standard query 0x936b MX cardeal.local OPT
   12 2.060986528 192.168.50.10 → 192.168.50.100 DNS 149 Standard query response 0x936b MX cardeal.local MX 10 mail.cardeal.local A 192.168.50.20 OPT
   15 2.076986423 192.168.50.100 → 192.168.50.10 DNS 94 Standard query 0xe487 A example.com OPT
   16 2.100986266 192.168.50.10 → 192.168.50.100 DNS 142 Standard query response 0xe487 A example.com A 172.66.147.243 A 104.20.23.154 OPT</pre>

<h3>3. HTTP (<code>wireshark/http.pcapng</code> — filtro <code>http || tcp.port == 80</code>)</h3>
<p>Three-way handshake na porta efêmera <code>41414 → 80</code> (<code>SYN</code>, <code>SYN, ACK</code>, <code>ACK</code>), requisição <code>GET / HTTP/1.1</code> (<code>Seq=1..82</code>), resposta <code>HTTP/1.1 200 OK</code> (<code>Seq=1..4135</code>, 4200 bytes no frame 12) e encerramento <code>FIN, ACK</code>:</p>
<pre>    7 2.014282397 192.168.50.100 → 192.168.50.10 TCP 74 41414 → 80 [SYN] Seq=0 Win=64240 Len=0 MSS=1460
    8 2.014282397 192.168.50.10 → 192.168.50.100 TCP 74 80 → 41414 [SYN, ACK] Seq=0 Ack=1 Win=65160 Len=0 MSS=1460
    9 2.014282397 192.168.50.100 → 192.168.50.10 TCP 66 41414 → 80 [ACK] Seq=1 Ack=1 Win=64512 Len=0
   10 2.014282397 192.168.50.100 → 192.168.50.10 HTTP 147 GET / HTTP/1.1
   12 2.020277285 192.168.50.10 → 192.168.50.100 HTTP 4200 HTTP/1.1 200 OK (text/html)
   14 2.020277285 192.168.50.100 → 192.168.50.10 TCP 66 41414 → 80 [FIN, ACK] Seq=82 Ack=4135</pre>

<h3>4. Correio Eletrônico (<code>wireshark/email.pcapng</code> — filtro <code>smtp || imap</code>)</h3>
<p>Na camada de transporte a <code>cliente</code> inicia as conexões TCP, mas na camada de aplicação o servidor <code>srv-mail</code> (<code>192.168.50.20</code>) envia a primeira saudação (<code>220</code> no SMTP e <code>* OK</code> no IMAP). Sem TLS, o <em>Follow TCP Stream</em> expõe comandos, senha e mensagem em texto claro:</p>
<pre>--- Follow TCP Stream SMTP (tcp.stream eq 0: 192.168.50.100:47648 -&gt; 192.168.50.20:25) ---
220 mail.cardeal.local ESMTP Postfix (Ubuntu)
ehlo [127.0.1.1]
250-mail.cardeal.local
mail from:&lt;wesley@cardeal.local&gt; size=168
250 2.1.0 Ok
rcpt to:&lt;gabriel@cardeal.local&gt;
250 2.1.5 Ok
data
354 End data with &lt;CR&gt;&lt;LF&gt;.&lt;CR&gt;&lt;LF&gt;
From: Wesley &lt;wesley@cardeal.local&gt;
To: Gabriel &lt;gabriel@cardeal.local&gt;
Subject: Teste Wireshark Cardeal

Mensagem de teste em texto claro para captura Wireshark.
.
250 2.0.0 Ok
QUIT
221 2.0.0 Bye

--- Follow TCP Stream IMAP (tcp.stream eq 1: 192.168.50.100:35302 -&gt; 192.168.50.20:143) ---
* OK [CAPABILITY IMAP4rev1 LOGIN-REFERRALS ID ENABLE IDLE SASL-IR LITERAL+ AUTH=PLAIN AUTH=LOGIN] Dovecot ready.
GEMM1 LOGIN gabriel "cardeal123"
GEMM1 OK Logged in
GEMM2 SELECT INBOX
* 2 EXISTS
GEMM2 OK [READ-WRITE] Select completed (0.005 + 0.000 + 0.005 secs).
GEMM4 FETCH 2 (BODY[HEADER.FIELDS (FROM TO SUBJECT)] BODY[TEXT])
* 2 FETCH (FLAGS (\Seen \Recent) BODY[HEADER.FIELDS (FROM TO SUBJECT)] {110}
From: Wesley &lt;wesley@cardeal.local&gt;
To: Gabriel &lt;gabriel@cardeal.local&gt;
Subject: Teste Wireshark Cardeal

 BODY[TEXT] {58}
Mensagem de teste em texto claro para captura Wireshark.
)
GEMM4 OK Fetch completed (0.000 + 0.000 secs).
GEMM5 LOGOUT</pre>

__EXTRA_FIGURES__

<!-- ==================== 6. JUSTIFICATIVAS ==================== -->
<h1>6. Justificativas das Decisões Arquiteturais</h1>
<ol>
  <li><strong>Segmentação em 4 VMs e rede isolada (<code>lan-cardeal</code>):</strong> Isola servidores e estações da rede externa, centralizando NAT e filtragem no <code>gw</code>.</li>
  <li><strong>VMs base limpas + provisionamento modular via SSH:</strong> Permite snapshots limpos (<code>base-limpa</code>) e provisionamento reprodutível e idempotente via Git.</li>
  <li><strong>DNS exclusivo no DHCP (<code>192.168.50.10</code> sem secundário público):</strong> Evita que o <code>systemd-resolved</code> envie consultas <code>*.cardeal.local</code> para servidores públicos (que retornariam <code>NXDOMAIN</code>).</li>
  <li><strong>SMTP/IMAP sem TLS:</strong> Escolha estritamente didática para inspeção dos protocolos e credenciais em texto claro no Wireshark.</li>
  <li><strong>Aceleração 3D desabilitada na <code>cliente</code>:</strong> Evita travamentos gráficos e tela preta no controlador <code>VMSVGA</code> do VirtualBox.</li>
  <li><strong>Redução de RAM pós-instalação (3 GB → 1 GB nos servidores):</strong> O instalador <code>subiquity</code> demanda mais memória na instalação, mas os servidores operam com folga em 1 GB após implantados.</li>
</ol>

<!-- ==================== 7. DIFICULDADES E SOLUCOES ==================== -->
<h1>7. Dificuldades Encontradas e Soluções Aplicadas</h1>
<ol>
  <li><strong>Dovecot 2.4.2 no Ubuntu 26.04.1 LTS (<code>SERVERBUG / Permission denied</code>):</strong> A versão 2.4 substituiu <code>mail_location</code> por <code>mail_driver</code>/<code>mail_path</code> e exige <code>mail_inbox_path = ~/Maildir</code>. <em>Solução:</em> detecção automática da versão em <code>email/setup.sh</code>, aplicação de <code>dovecot-99-cardeal-24.conf</code> e criação prévia de <code>~/Maildir/{cur,new,tmp}</code>.</li>
  <li><strong>Ordem do UFW com NAT (<code>MASQUERADE</code>):</strong> Rodar <code>ufw --force reset</code> após editar <code>/etc/ufw/before.rules</code> apagava o bloco <code>*nat</code>. <em>Solução:</em> executar o reset antes de inserir <code>*nat</code> e ativar <code>ip_forward = 1</code> e <code>DEFAULT_FORWARD_POLICY="ACCEPT"</code>.</li>
  <li><strong>Sobrescrita pelo <code>cloud-init</code> e nomes de interface:</strong> <em>Solução:</em> desabilitação via <code>/etc/cloud/cloud.cfg.d/99-disable-network-config.cfg</code> e detecção dinâmica das interfaces nos scripts.</li>
  <li><strong>Quebras de linha CRLF no Windows:</strong> <em>Solução:</em> <code>.gitattributes</code> forçando <code>eol=lf</code> em <code>*.sh</code> e arquivos Linux.</li>
  <li><strong>Travamentos de boot no modo NEM (Hyper-V/WSL2) do VirtualBox 7.2.20:</strong> Execução sob <code>WinHvPlatform.dll</code> sem HPET gerou desvio de TSC, travamento em <code>Loading essential drivers</code>, dessincronização SMP com 2 vCPUs após <code>e1000</code>/<code>sr*</code> e erro <code>vmwgfx: unsupported hypervisor</code>. <em>Solução:</em> endurecimento em <code>criar_vms.ps1</code> e <code>snapshots.ps1</code> com <code>1</code> vCPU na instalação (retornando a <code>2</code> no snapshot), <code>vboxvga</code> nos servidores, <code>x86-hpet on</code>, <code>rtc-use-utc on</code>, <code>hostiocache on</code>, remoção de áudio/USB e 3072 MB de RAM na instalação.</li>
  <li><strong>Bloqueio de <code>apt-get update</code> no <code>subiquity</code> sem NAT ativo:</strong> <em>Solução:</em> encerramento de <code>/usr/lib/apt/methods/http</code> via <code>tty2</code> na <code>srv-web</code> (fallback offline) e NAT volátil em memória na <code>gw</code> durante a instalação da <code>srv-mail</code>, preservando <code>base-limpa</code>.</li>
  <li><strong>Confirmação do <code>ubuntu-desktop-bootstrap</code> e disco host cheio na <code>cliente</code>:</strong> <em>Solução:</em> confirmação manual na tela do instalador, liberação de <code>31,58 GB</code> em <code>G:\</code> e retomada com <code>VBoxManage controlvm cliente resume</code>.</li>
  <li><strong>Detecção falsa da porta <code>:53</code> pelo <code>systemd-resolved</code>:</strong> <code>ss -tuln | grep ':53 '</code> casava com <code>127.0.0.53:53</code> antes do <code>bind9</code> subir. <em>Solução:</em> verificação combinada de <code>systemctl is-active --quiet named</code> e <code>192.168.50.10:53</code> em <code>dns/00-rede-srv-web.sh</code>.</li>
  <li><strong>OpenSSH no Windows (<code>ProxyJump</code>/aspas) e trava do <code>unattended-upgrades</code>:</strong> <em>Solução:</em> uso de <code>ProxyCommand</code> explícito com <code>UserKnownHostsFile=NUL</code>, envio do script Python via Base64 e <code>DPkg::Lock::Timeout=180</code> em <code>cliente/setup.sh</code>.</li>
  <li><strong>Renovação DHCP via <code>nmcli</code> sem polkit e leitura de <code>.pcapng</code> no <code>tshark</code>:</strong> <em>Solução:</em> execução de <code>sudo nmcli device disconnect/connect enp0s3</code> via <code>VBoxManage guestcontrol cliente run</code> (imune à queda de SSH) e leitura via redirecionamento padrão (<code>tshark -r - &lt; arquivo.pcapng</code>) após <code>chmod 644</code>.</li>
  <li><strong>Travamento do DHCP da <code>cliente</code> em <code>acd pending</code> + ajuste para 4 vCPUs:</strong> Embora <code>gw</code> entregasse o lease <code>192.168.50.100</code>, o <code>NetworkManager</code> ficava preso em <code>acd pending</code> (<code>ipv4.dad-timeout=-1</code>) com dois arquivos Netplan concorrentes. <em>Solução:</em> definição de <code>ipv4.dad-timeout=0</code> em <code>/etc/NetworkManager/conf.d/99-cardeal-dhcp.conf</code>, unificação de <code>/etc/netplan/01-network-manager-all.yaml</code> em <code>enp0s3</code> (persistidos em <code>cliente/setup.sh</code>) e elevação da <code>cliente</code> para <strong>4 vCPUs</strong> em <code>virtualbox/snapshots.ps1</code>, com validação pós-reboot (<code>12/12 PASS</code>).</li>
  <li><strong>Queda de conexão SMTP no Thunderbird (Postfix 3.10.6) e <code>DocumentRoot</code> do portal:</strong> O Postfix 3.10.6 (<code>compatibility_level = 3.9</code>) ativava <code>smtpd_forbid_unauth_pipelining = yes</code>, <code>CHUNKING</code> e <code>smtpd_forbid_bare_newline = normalize</code>, derrubando clientes como o Thunderbird; além disso, o Apache servia <code>/var/www/cardeal</code> (e não <code>/var/www/html</code>). <em>Solução:</em> ajuste explícito em <code>email/setup.sh</code> (desabilitando <code>CHUNKING</code>, <code>forbid_bare_newline</code>, <code>forbid_unauth_pipelining</code> e lookup reverso de peer), inclusão da conta <code>teste@cardeal.local</code> e deploy do portal atualizado em <code>/var/www/cardeal/index.html</code>.</li>
  <li><strong>Perda de IPv4 na <code>cliente</code> após ~10–15 min ligada:</strong> O cliente DHCP interno do NetworkManager 1.54.3 sofreu falha de asserção (<code>sd-event.c:4488</code>) junto a avisos de <code>e1000_watchdog</code> em <code>dmesg</code> ao tentar renovar o lease curto de <code>600 s</code>, expirando o endereço <code>192.168.50.100</code>. <em>Solução:</em> aumento do lease DHCP para 24 h (<code>default-lease-time 86400; max-lease-time 172800;</code> em <code>dhcp/dhcpd.conf</code>), dispatcher <code>/etc/NetworkManager/dispatcher.d/99-cardeal-e1000</code> com <code>ethtool -K enp0s3 tso off gso off gro off</code> e máscara de <code>sleep/suspend/hibernate.target</code> em <code>cliente/setup.sh</code>.</li>
</ol>

<!-- ==================== 8. CONCLUSAO ==================== -->
<h1>8. Conclusão</h1>
<p>A infraestrutura de rede corporativa da <strong>Cardeal Ltda</strong> foi implantada, automatizada e validada integralmente de ponta a ponta no VirtualBox 7.2.20. A combinação de imagens base limpas (<code>base-limpa</code>) com provisionamento modular idempotente via SSH (<code>02-servicos-ativos</code>) garantiu reprodutibilidade total mesmo sob as restrições do modo NEM/Hyper-V. Todos os 12 testes automatizados obtiveram êxito (<code>PASS=12 | FAIL=0</code>) e as quatro capturas Wireshark comprovaram o funcionamento completo da pilha TCP/IP para DHCP, DNS, HTTP, SMTP e IMAP.</p>

</body>
</html>
"""


def main() -> int:
    browser = find_browser()
    figures_html = build_figures_html()
    rendered = HTML_TEMPLATE.replace("__EXTRA_FIGURES__", figures_html)
    OUT_HTML.write_text(rendered, encoding="utf-8")

    cmd = [
        browser,
        "--headless",
        "--disable-gpu",
        "--no-sandbox",
        "--no-pdf-header-footer",
        f"--print-to-pdf={OUT_PDF}",
        OUT_HTML.as_uri(),
    ]
    res = subprocess.run(cmd, capture_output=True, text=True)
    if res.returncode != 0 or not OUT_PDF.is_file():
        print("ERRO ao gerar PDF:", res.stderr, file=sys.stderr)
        return 1

    if OUT_HTML.is_file():
        OUT_HTML.unlink()

    print(f"PDF gerado com sucesso: {OUT_PDF} ({OUT_PDF.stat().st_size} bytes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
