#!/usr/bin/env python3
"""
Gera o diagrama de topologia da infraestrutura Cardeal Ltda:
- topologia/topologia.dot (Graphviz)
- topologia/topologia.svg (Vetor limpo)
- topologia/topologia.png (Imagem rasterizada de alta legibilidade)
"""
from __future__ import annotations

import os
import platform
import shutil
import subprocess
from pathlib import Path

OUT_DIR = Path(__file__).resolve().parent
DOT_PATH = OUT_DIR / "topologia.dot"
SVG_PATH = OUT_DIR / "topologia.svg"
PNG_PATH = OUT_DIR / "topologia.png"

DOT_CONTENT = r"""digraph CardealTopology {
    graph [rankdir=TB, splines=ortho, fontname="Segoe UI", bgcolor="#f8fafc", pad="0.4"];
    node [shape=box, style="rounded,filled", fontname="Segoe UI", fontsize=11, margin="0.22,0.16"];
    edge [fontname="Segoe UI", fontsize=10, color="#475569", penwidth=1.8];

    internet [
        label="Internet / Rede Externa\n(NAT VirtualBox 10.0.2.0/24)\nSSH Host: 127.0.0.1:2222 -> gw:22",
        fillcolor="#e2e8f0", color="#64748b"
    ];

    gw [
        label="gw (Gateway + DHCP)\nUbuntu Server 26.04.1 LTS | 1 GB RAM | 2 vCPU | 20 GB\nAdp1 (NAT): DHCP | Adp2 (lan-cardeal): 192.168.50.1/24\nServiços: IPv4 Forward, NAT MASQUERADE, isc-dhcp-server (UDP 67)",
        fillcolor="#dbeafe", color="#1d4ed8"
    ];

    lan [
        shape=box, style="filled", fillcolor="#1e293b", fontcolor="#ffffff", color="#0f172a",
        label="Rede Interna VirtualBox: lan-cardeal (192.168.50.0/24) | Domínio: cardeal.local"
    ];

    srv_web [
        label="srv-web (DNS + Web + SMB)\nUbuntu Server 26.04.1 LTS | 1 GB RAM | 2 vCPU | 20 GB\nAdp1: 192.168.50.10/24 (GW .1, DNS .10)\nBIND9 (53) | Apache2 (80) | Samba [cardeal] (445)",
        fillcolor="#dcfce7", color="#15803d"
    ];

    srv_mail [
        label="srv-mail (Correio Eletrônico)\nUbuntu Server 26.04.1 LTS | 1 GB RAM | 2 vCPU | 20 GB\nAdp1: 192.168.50.20/24 (GW .1, DNS .10)\nPostfix SMTP (25) | Dovecot IMAP (143, sem TLS)",
        fillcolor="#fef3c7", color="#b45309"
    ];

    cliente [
        label="cliente (Estação de Trabalho)\nUbuntu Desktop 26.04.1 LTS | 4 GB RAM | 2 vCPU | 128 MB VRAM (VMSVGA)\nAdp1: DHCP (192.168.50.100-200, GW .1, DNS .10)\nFirefox, Thunderbird, Wireshark (sem sudo), smbclient, dig, curl",
        fillcolor="#ede9fe", color="#6d28d9"
    ];

    internet -> gw [label="NAT"];
    gw -> lan [label="192.168.50.1"];
    lan -> srv_web [label="192.168.50.10"];
    lan -> srv_mail [label="192.168.50.20"];
    lan -> cliente [label="192.168.50.100-200"];
}
"""

SVG_CONTENT = """<svg xmlns="http://www.w3.org/2000/svg" width="1600" height="920" viewBox="0 0 1600 920">
  <defs>
    <style>
      .title { font: 700 28px 'Segoe UI', Arial, sans-serif; fill: #0f172a; }
      .subtitle { font: 400 15px 'Segoe UI', Arial, sans-serif; fill: #475569; }
      .card-title { font: 700 18px 'Segoe UI', Arial, sans-serif; fill: #ffffff; }
      .card-sub { font: 600 13px 'Segoe UI', Arial, sans-serif; fill: #e2e8f0; }
      .body { font: 400 13.5px 'Segoe UI', Arial, sans-serif; fill: #1e293b; }
      .mono { font: 600 13px Consolas, 'Courier New', monospace; fill: #0f172a; }
      .bus { font: 700 16px 'Segoe UI', Arial, sans-serif; fill: #ffffff; }
      .edge-lbl { font: 600 12.5px Consolas, 'Courier New', monospace; fill: #334155; }
    </style>
  </defs>
  <rect width="1600" height="920" fill="#f8fafc"/>
  <text x="60" y="54" class="title">Infraestrutura de Rede — Cardeal Ltda</text>
  <text x="60" y="80" class="subtitle">UFPel / CDTec — Redes de Computadores 2026/2 • 4 VMs VirtualBox • Rede Interna lan-cardeal (192.168.50.0/24)</text>

  <!-- Internet -->
  <rect x="110" y="135" width="380" height="115" rx="14" fill="#e2e8f0" stroke="#64748b" stroke-width="2.5"/>
  <text x="135" y="172" class="mono">Internet / NAT VirtualBox</text>
  <text x="135" y="198" class="body">Rede externa NAT: 10.0.2.0/24</text>
  <text x="135" y="222" class="body">Port Forward SSH: 127.0.0.1:2222 -&gt; gw:22</text>

  <line x1="490" y1="192" x2="620" y2="192" stroke="#475569" stroke-width="3"/>
  <text x="512" y="182" class="edge-lbl">Adp1 NAT</text>

  <!-- gw -->
  <rect x="620" y="110" width="560" height="225" rx="14" fill="#ffffff" stroke="#1d4ed8" stroke-width="2.5"/>
  <rect x="620" y="110" width="560" height="52" rx="14" fill="#1d4ed8"/>
  <text x="642" y="138" class="card-title">gw — Gateway + DHCP</text>
  <text x="642" y="155" class="card-sub">Ubuntu Server 26.04.1 LTS • 1 GB RAM (2 GB inst.) • 2 vCPU • 20 GB</text>
  <text x="642" y="190" class="mono">Adp 1 (NAT): DHCP | SSH: 127.0.0.1:2222 -&gt; :22</text>
  <text x="642" y="216" class="mono">Adp 2 (lan-cardeal): 192.168.50.1/24</text>
  <text x="642" y="246" class="body">• Roteamento IPv4 (net.ipv4.ip_forward = 1)</text>
  <text x="642" y="270" class="body">• NAT MASQUERADE via UFW / iptables</text>
  <text x="642" y="294" class="body">• DHCP (isc-dhcp-server, UDP 67): 192.168.50.100–200</text>
  <text x="642" y="318" class="body">• Anuncia GW 192.168.50.1, DNS 192.168.50.10, cardeal.local</text>

  <line x1="900" y1="335" x2="900" y2="415" stroke="#1d4ed8" stroke-width="3.5"/>
  <text x="914" y="382" class="edge-lbl">192.168.50.1/24</text>

  <!-- LAN Bus -->
  <rect x="80" y="415" width="1440" height="48" rx="10" fill="#0f172a"/>
  <text x="800" y="445" text-anchor="middle" class="bus">Rede Interna VirtualBox: lan-cardeal (192.168.50.0/24) • Domínio: cardeal.local</text>

  <!-- Connectors to 3 VMs -->
  <line x1="280" y1="463" x2="280" y2="535" stroke="#15803d" stroke-width="3.5"/>
  <line x1="800" y1="463" x2="800" y2="535" stroke="#b45309" stroke-width="3.5"/>
  <line x1="1320" y1="463" x2="1320" y2="535" stroke="#6d28d9" stroke-width="3.5"/>

  <text x="292" y="505" class="edge-lbl">192.168.50.10/24</text>
  <text x="812" y="505" class="edge-lbl">192.168.50.20/24</text>
  <text x="1332" y="505" class="edge-lbl">DHCP .100-.200</text>

  <!-- srv-web -->
  <rect x="60" y="535" width="460" height="320" rx="14" fill="#ffffff" stroke="#15803d" stroke-width="2.5"/>
  <rect x="60" y="535" width="460" height="54" rx="14" fill="#15803d"/>
  <text x="82" y="563" class="card-title">srv-web — DNS + Web + SMB</text>
  <text x="82" y="581" class="card-sub">Ubuntu Server 26.04.1 LTS • 1 GB RAM • 2 vCPU • 20 GB</text>
  <text x="82" y="616" class="mono">Adp 1 (lan-cardeal): 192.168.50.10/24</text>
  <text x="82" y="640" class="body">GW: 192.168.50.1 | DNS: 192.168.50.10</text>
  <text x="82" y="672" class="body">• DNS BIND9 (UDP/TCP 53): zona cardeal.local</text>
  <text x="82" y="696" class="body">  ns/www/@ -&gt; .10 | mail + MX 10 -&gt; .20 | gw -&gt; .1</text>
  <text x="82" y="720" class="body">  Forwarders externos: 8.8.8.8 e 1.1.1.1</text>
  <text x="82" y="750" class="body">• Web Apache2 (HTTP TCP 80): www.cardeal.local</text>
  <text x="82" y="780" class="body">• Arquivos Samba (SMB TCP 445): [cardeal]</text>
  <text x="82" y="804" class="body">  Caminho /srv/cardeal (user / cardeal123)</text>
  <text x="82" y="832" class="mono">UFW: 22/tcp, 53, 80/tcp, 445/tcp</text>

  <!-- srv-mail -->
  <rect x="570" y="535" width="460" height="320" rx="14" fill="#ffffff" stroke="#b45309" stroke-width="2.5"/>
  <rect x="570" y="535" width="460" height="54" rx="14" fill="#b45309"/>
  <text x="592" y="563" class="card-title">srv-mail — Correio Eletrônico</text>
  <text x="592" y="581" class="card-sub">Ubuntu Server 26.04.1 LTS • 1 GB RAM • 2 vCPU • 20 GB</text>
  <text x="592" y="616" class="mono">Adp 1 (lan-cardeal): 192.168.50.20/24</text>
  <text x="592" y="640" class="body">GW: 192.168.50.1 | DNS: 192.168.50.10</text>
  <text x="592" y="672" class="body">• SMTP Postfix (TCP 25): mail.cardeal.local</text>
  <text x="592" y="696" class="body">  Maildir/ | smtpd_tls_security_level = none</text>
  <text x="592" y="726" class="body">• IMAP Dovecot 2.4 (TCP 143): texto claro</text>
  <text x="592" y="750" class="body">  mail_driver=maildir | mail_inbox_path=~/Maildir</text>
  <text x="592" y="780" class="body">• Contas: ana@cardeal.local, joao@cardeal.local</text>
  <text x="592" y="804" class="body">  (senha padrão: cardeal123)</text>
  <text x="592" y="832" class="mono">UFW: 22/tcp, 25/tcp, 143/tcp</text>

  <!-- cliente -->
  <rect x="1080" y="535" width="460" height="320" rx="14" fill="#ffffff" stroke="#6d28d9" stroke-width="2.5"/>
  <rect x="1080" y="535" width="460" height="54" rx="14" fill="#6d28d9"/>
  <text x="1102" y="563" class="card-title">cliente — Estação de Trabalho</text>
  <text x="1102" y="581" class="card-sub">Ubuntu Desktop 26.04.1 LTS • 4 GB RAM • 2 vCPU • 25 GB</text>
  <text x="1102" y="616" class="mono">Adp 1 (lan-cardeal): DHCP (192.168.50.100-200)</text>
  <text x="1102" y="640" class="body">VMSVGA • 128 MB VRAM • Aceleração 3D: OFF</text>
  <text x="1102" y="672" class="body">• Navegador: Firefox (nativo .deb)</text>
  <text x="1102" y="696" class="body">• Cliente E-mail: Thunderbird (SMTP 25 / IMAP 143)</text>
  <text x="1102" y="720" class="body">• Análise de Tráfego: Wireshark (dumpcap sem sudo)</text>
  <text x="1102" y="750" class="body">• Utilitários: smbclient, cifs-utils, dnsutils, curl</text>
  <text x="1102" y="780" class="body">• Adicionais: virtualbox-guest-utils / x11</text>
  <text x="1102" y="832" class="mono">Testes: validar_infra.sh + capturas .pcapng</text>
</svg>
"""


def render_png_windows(png_path: Path) -> bool:
    ps_script = f"""
Add-Type -AssemblyName System.Drawing

$w = 1600
$h = 920
$bmp = New-Object System.Drawing.Bitmap $w, $h
$g = [System.Drawing.Graphics]::FromImage($bmp)
$g.SmoothingMode = [System.Drawing.Drawing2D.SmoothingMode]::AntiAlias
$g.TextRenderingHint = [System.Drawing.Text.TextRenderingHint]::AntiAliasGridFit
$g.Clear([System.Drawing.ColorTranslator]::FromHtml("#f8fafc"))

function New-RoundedRect([float]$x, [float]$y, [float]$rw, [float]$rh, [float]$r) {{
    $path = New-Object System.Drawing.Drawing2D.GraphicsPath
    $d = $r * 2
    $path.AddArc($x, $y, $d, $d, 180, 90)
    $path.AddArc($x + $rw - $d, $y, $d, $d, 270, 90)
    $path.AddArc($x + $rw - $d, $y + $rh - $d, $d, $d, 0, 90)
    $path.AddArc($x, $y + $rh - $d, $d, $d, 90, 90)
    $path.CloseFigure()
    return $path
}}

function Fill-Rounded([float]$x, [float]$y, [float]$rw, [float]$rh, [float]$r, [string]$fillHex, [string]$strokeHex, [float]$penW) {{
    $path = New-RoundedRect $x $y $rw $rh $r
    $brush = New-Object System.Drawing.SolidBrush ([System.Drawing.ColorTranslator]::FromHtml($fillHex))
    $g.FillPath($brush, $path)
    $brush.Dispose()
    if ($strokeHex) {{
        $pen = New-Object System.Drawing.Pen ([System.Drawing.ColorTranslator]::FromHtml($strokeHex)), $penW
        $g.DrawPath($pen, $path)
        $pen.Dispose()
    }}
    $path.Dispose()
}}

function Draw-HeaderBand([float]$x, [float]$y, [float]$rw, [float]$rh, [float]$r, [string]$hex) {{
    $path = New-Object System.Drawing.Drawing2D.GraphicsPath
    $d = $r * 2
    $path.AddArc($x, $y, $d, $d, 180, 90)
    $path.AddArc($x + $rw - $d, $y, $d, $d, 270, 90)
    $path.AddLine($x + $rw, $y + $rh, $x, $y + $rh)
    $path.CloseFigure()
    $brush = New-Object System.Drawing.SolidBrush ([System.Drawing.ColorTranslator]::FromHtml($hex))
    $g.FillPath($brush, $path)
    $brush.Dispose()
    $path.Dispose()
}}

$fTitle = New-Object System.Drawing.Font("Segoe UI", 21, [System.Drawing.FontStyle]::Bold)
$fSub = New-Object System.Drawing.Font("Segoe UI", 11, [System.Drawing.FontStyle]::Regular)
$fCardTitle = New-Object System.Drawing.Font("Segoe UI", 13.5, [System.Drawing.FontStyle]::Bold)
$fCardSub = New-Object System.Drawing.Font("Segoe UI", 9.5, [System.Drawing.FontStyle]::Bold)
$fBody = New-Object System.Drawing.Font("Segoe UI", 10, [System.Drawing.FontStyle]::Regular)
$fMono = New-Object System.Drawing.Font("Consolas", 9.5, [System.Drawing.FontStyle]::Bold)
$fBus = New-Object System.Drawing.Font("Segoe UI", 12, [System.Drawing.FontStyle]::Bold)

$bDark = New-Object System.Drawing.SolidBrush ([System.Drawing.ColorTranslator]::FromHtml("#0f172a"))
$bSlate = New-Object System.Drawing.SolidBrush ([System.Drawing.ColorTranslator]::FromHtml("#475569"))
$bBody = New-Object System.Drawing.SolidBrush ([System.Drawing.ColorTranslator]::FromHtml("#1e293b"))
$bWhite = [System.Drawing.Brushes]::White
$bLight = New-Object System.Drawing.SolidBrush ([System.Drawing.ColorTranslator]::FromHtml("#e2e8f0"))

$g.DrawString("Infraestrutura de Rede — Cardeal Ltda", $fTitle, $bDark, 55, 24)
$g.DrawString("UFPel / CDTec — Redes de Computadores 2026/2 • 4 VMs VirtualBox • Rede Interna lan-cardeal (192.168.50.0/24)", $fSub, $bSlate, 57, 62)

# Internet / NAT box
Fill-Rounded 100 130 390 120 14 "#e2e8f0" "#64748b" 2.5
$g.DrawString("Internet / NAT VirtualBox", $fMono, $bDark, 122, 152)
$g.DrawString("Rede externa NAT: 10.0.2.0/24", $fBody, $bBody, 122, 180)
$g.DrawString("SSH Port Forward: 127.0.0.1:2222 -> gw:22", $fBody, $bBody, 122, 206)

$pNet = New-Object System.Drawing.Pen ([System.Drawing.ColorTranslator]::FromHtml("#475569")), 3
$g.DrawLine($pNet, 490, 190, 610, 190)
$g.DrawString("Adp1 NAT", $fMono, $bSlate, 514, 166)

# gw card
Fill-Rounded 610 105 580 230 14 "#ffffff" "#1d4ed8" 2.5
Draw-HeaderBand 610 105 580 54 14 "#1d4ed8"
$g.DrawString("gw — Gateway + DHCP", $fCardTitle, $bWhite, 632, 114)
$g.DrawString("Ubuntu Server 26.04.1 LTS • 1 GB RAM (2 GB inst.) • 2 vCPU • 20 GB", $fCardSub, $bLight, 632, 137)
$g.DrawString("Adp 1 (NAT): DHCP   |   Adp 2 (lan-cardeal): 192.168.50.1/24", $fMono, $bDark, 632, 174)
$g.DrawString("• Roteamento IPv4 (net.ipv4.ip_forward = 1)", $fBody, $bBody, 632, 204)
$g.DrawString("• NAT MASQUERADE via UFW / iptables", $fBody, $bBody, 632, 228)
$g.DrawString("• DHCP (isc-dhcp-server, UDP 67): 192.168.50.100–200", $fBody, $bBody, 632, 252)
$g.DrawString("• Anuncia GW 192.168.50.1, DNS 192.168.50.10 e dominio cardeal.local", $fBody, $bBody, 632, 276)
$g.DrawString("UFW: 22/tcp, 67/udp (LAN), route LAN -> WAN", $fMono, $bSlate, 632, 304)

# gw -> LAN bus
$pGw = New-Object System.Drawing.Pen ([System.Drawing.ColorTranslator]::FromHtml("#1d4ed8")), 3.5
$g.DrawLine($pGw, 900, 335, 900, 412)
$g.DrawString("192.168.50.1/24", $fMono, $bSlate, 914, 364)

# LAN Bus
Fill-Rounded 60 412 1480 48 10 "#0f172a" $null 0
$sfCenter = New-Object System.Drawing.StringFormat
$sfCenter.Alignment = [System.Drawing.StringAlignment]::Center
$sfCenter.LineAlignment = [System.Drawing.StringAlignment]::Center
$g.DrawString("Rede Interna VirtualBox: lan-cardeal (192.168.50.0/24)  •  Dominio: cardeal.local", $fBus, $bWhite, (New-Object System.Drawing.RectangleF 60, 412, 1480, 48), $sfCenter)

# Connectors
$pWeb = New-Object System.Drawing.Pen ([System.Drawing.ColorTranslator]::FromHtml("#15803d")), 3.5
$pMail = New-Object System.Drawing.Pen ([System.Drawing.ColorTranslator]::FromHtml("#b45309")), 3.5
$pCli = New-Object System.Drawing.Pen ([System.Drawing.ColorTranslator]::FromHtml("#6d28d9")), 3.5

$g.DrawLine($pWeb, 290, 460, 290, 530)
$g.DrawLine($pMail, 800, 460, 800, 530)
$g.DrawLine($pCli, 1310, 460, 1310, 530)

$g.DrawString("192.168.50.10/24", $fMono, $bSlate, 302, 486)
$g.DrawString("192.168.50.20/24", $fMono, $bSlate, 812, 486)
$g.DrawString("DHCP .100-.200", $fMono, $bSlate, 1322, 486)

# srv-web
Fill-Rounded 60 530 460 335 14 "#ffffff" "#15803d" 2.5
Draw-HeaderBand 60 530 460 56 14 "#15803d"
$g.DrawString("srv-web — DNS + Web + SMB", $fCardTitle, $bWhite, 80, 539)
$g.DrawString("Ubuntu Server 26.04.1 LTS • 1 GB RAM • 2 vCPU • 20 GB", $fCardSub, $bLight, 80, 563)
$g.DrawString("Adp 1 (lan-cardeal): 192.168.50.10/24", $fMono, $bDark, 80, 600)
$g.DrawString("Gateway: 192.168.50.1  |  DNS: 192.168.50.10", $fBody, $bSlate, 80, 622)
$g.DrawString("• DNS BIND9 (UDP/TCP 53): zona cardeal.local", $fBody, $bBody, 80, 656)
$g.DrawString("  ns/www/@ -> .10  |  mail + MX 10 -> .20  |  gw -> .1", $fBody, $bBody, 80, 680)
$g.DrawString("  Forwarders externos: 8.8.8.8 e 1.1.1.1", $fBody, $bBody, 80, 704)
$g.DrawString("• Web Apache2 (HTTP TCP 80): www.cardeal.local", $fBody, $bBody, 80, 734)
$g.DrawString("• Arquivos Samba (SMB TCP 445): [cardeal]", $fBody, $bBody, 80, 764)
$g.DrawString("  Diretorio /srv/cardeal (user / cardeal123)", $fBody, $bBody, 80, 788)
$g.DrawString("UFW: 22/tcp, 53, 80/tcp, 445/tcp", $fMono, $bSlate, 80, 828)

# srv-mail
Fill-Rounded 570 530 460 335 14 "#ffffff" "#b45309" 2.5
Draw-HeaderBand 570 530 460 56 14 "#b45309"
$g.DrawString("srv-mail — Correio Eletronico", $fCardTitle, $bWhite, 590, 539)
$g.DrawString("Ubuntu Server 26.04.1 LTS • 1 GB RAM • 2 vCPU • 20 GB", $fCardSub, $bLight, 590, 563)
$g.DrawString("Adp 1 (lan-cardeal): 192.168.50.20/24", $fMono, $bDark, 590, 600)
$g.DrawString("Gateway: 192.168.50.1  |  DNS: 192.168.50.10", $fBody, $bSlate, 590, 622)
$g.DrawString("• SMTP Postfix (TCP 25): mail.cardeal.local", $fBody, $bBody, 590, 656)
$g.DrawString("  home_mailbox = Maildir/ | TLS desativado (none)", $fBody, $bBody, 590, 680)
$g.DrawString("• IMAP Dovecot 2.4 (TCP 143): texto claro", $fBody, $bBody, 590, 710)
$g.DrawString("  mail_driver=maildir | mail_inbox_path=~/Maildir", $fBody, $bBody, 590, 734)
$g.DrawString("• Contas locais: ana@cardeal.local,", $fBody, $bBody, 590, 764)
$g.DrawString("  joao@cardeal.local (senha: cardeal123)", $fBody, $bBody, 590, 788)
$g.DrawString("UFW: 22/tcp, 25/tcp, 143/tcp", $fMono, $bSlate, 590, 828)

# cliente
Fill-Rounded 1080 530 460 335 14 "#ffffff" "#6d28d9" 2.5
Draw-HeaderBand 1080 530 460 56 14 "#6d28d9"
$g.DrawString("cliente — Estacao de Trabalho", $fCardTitle, $bWhite, 1100, 539)
$g.DrawString("Ubuntu Desktop 26.04.1 LTS • 4 GB RAM • 2 vCPU • 25 GB", $fCardSub, $bLight, 1100, 563)
$g.DrawString("Adp 1 (lan-cardeal): DHCP (192.168.50.100-200)", $fMono, $bDark, 1100, 600)
$g.DrawString("VMSVGA • 128 MB VRAM • Aceleracao 3D: OFF", $fBody, $bSlate, 1100, 622)
$g.DrawString("• Navegador: Firefox (nativo .deb)", $fBody, $bBody, 1100, 656)
$g.DrawString("• E-mail: Thunderbird (SMTP 25 / IMAP 143)", $fBody, $bBody, 1100, 680)
$g.DrawString("• Captura: Wireshark / dumpcap sem sudo", $fBody, $bBody, 1100, 710)
$g.DrawString("• Utilitarios: smbclient, cifs-utils, dnsutils, curl", $fBody, $bBody, 1100, 740)
$g.DrawString("• Guest Additions: virtualbox-guest-utils / x11", $fBody, $bBody, 1100, 770)
$g.DrawString("Validacao: tests/validar_infra.sh + .pcapng", $fMono, $bSlate, 1100, 828)

$bmp.Save("{str(png_path)}", [System.Drawing.Imaging.ImageFormat]::Png)
$g.Dispose()
$bmp.Dispose()
"""
    res = subprocess.run(
        ["powershell", "-NoProfile", "-Command", ps_script],
        capture_output=True,
        text=True,
    )
    if res.returncode != 0:
        print(res.stderr)
        return False
    return png_path.exists()


def main() -> None:
    DOT_PATH.write_text(DOT_CONTENT, encoding="utf-8", newline="\n")
    SVG_PATH.write_text(SVG_CONTENT, encoding="utf-8", newline="\n")

    if platform.system() == "Windows" and render_png_windows(PNG_PATH):
        print(f"Gerado com sucesso: {PNG_PATH}")
        return

    dot_bin = shutil.which("dot")
    if dot_bin:
        subprocess.run([dot_bin, "-Tpng", "-Gdpi=180", str(DOT_PATH), "-o", str(PNG_PATH)], check=True)
        print(f"Gerado via Graphviz: {PNG_PATH}")
        return

    raise SystemExit("Não foi possível gerar topologia.png (sem System.Drawing nem Graphviz 'dot').")


if __name__ == "__main__":
    main()
