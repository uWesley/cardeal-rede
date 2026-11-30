#!/usr/bin/env python3
"""
Gera o diagrama simplificado e legivel da topologia de rede da Cardeal Ltda:
- topologia/topologia.dot (Graphviz)
- topologia/topologia.svg (Vetor com fontes grandes)
- topologia/topologia.png (PNG com fontes grandes e nitidas para visualizacao no relatorio)
"""
from __future__ import annotations

import platform
import shutil
import subprocess
import tempfile
from pathlib import Path

OUT_DIR = Path(__file__).resolve().parent
DOT_PATH = OUT_DIR / "topologia.dot"
SVG_PATH = OUT_DIR / "topologia.svg"
PNG_PATH = OUT_DIR / "topologia.png"

DOT_CONTENT = r"""digraph CardealTopology {
    graph [rankdir=TB, splines=ortho, fontname="Segoe UI", bgcolor="#f8fafc", pad="0.4"];
    node [shape=box, style="rounded,filled", fontname="Segoe UI", fontsize=16, margin="0.25,0.2"];
    edge [fontname="Segoe UI", fontsize=15, color="#475569", penwidth=2.5];

    internet [
        label="Internet\nNAT VirtualBox (10.0.2.0/24)",
        fillcolor="#e2e8f0", color="#64748b"
    ];

    gw [
        label="gw — Gateway e DHCP\nUbuntu Server • 1 vCPU • 1 GB RAM\nAdp 1 (WAN): NAT (DHCP)\nAdp 2 (LAN): 192.168.50.1/24\nRoteamento IPv4 + NAT + DHCP (.100–.200)",
        fillcolor="#dbeafe", color="#1d4ed8"
    ];

    lan [
        shape=box, style="filled", fillcolor="#0f172a", fontcolor="#ffffff", color="#0f172a",
        label="Rede Interna: lan-cardeal (192.168.50.0/24)  •  Domínio: cardeal.local"
    ];

    srv_web [
        label="srv-web — Serviços Internos\nUbuntu Server • 1 vCPU • 1 GB RAM\nIP: 192.168.50.10/24\nDNS (53) • Web (80) • Samba (445)",
        fillcolor="#dcfce7", color="#15803d"
    ];

    srv_mail [
        label="srv-mail — E-mail\nUbuntu Server • 1 vCPU • 1 GB RAM\nIP: 192.168.50.20/24\nSMTP (25) • IMAP (143) • Sem TLS",
        fillcolor="#fef3c7", color="#b45309"
    ];

    cliente [
        label="cliente — Estação Desktop\nUbuntu Desktop • 4 vCPUs • 4 GB RAM\nIP: DHCP (.100 a .200)\nFirefox • Thunderbird • Wireshark",
        fillcolor="#ede9fe", color="#6d28d9"
    ];

    internet -> gw [label="Adp 1 (NAT)"];
    gw -> lan [label="192.168.50.1"];
    lan -> srv_web [label="192.168.50.10"];
    lan -> srv_mail [label="192.168.50.20"];
    lan -> cliente [label="DHCP .100–.200"];
}
"""

SVG_CONTENT = """<svg xmlns="http://www.w3.org/2000/svg" width="1500" height="960" viewBox="0 0 1500 960">
  <defs>
    <style>
      .title { font: 700 34px 'Segoe UI', Arial, sans-serif; fill: #0f172a; }
      .card-title { font: 700 26px 'Segoe UI', Arial, sans-serif; fill: #ffffff; }
      .card-sub { font: 600 19px 'Segoe UI', Arial, sans-serif; fill: #f1f5f9; }
      .ip-badge { font: 700 23px Consolas, 'Courier New', monospace; fill: #0f172a; }
      .body-text { font: 600 22px 'Segoe UI', Arial, sans-serif; fill: #1e293b; }
      .bus-text { font: 700 25px 'Segoe UI', Arial, sans-serif; fill: #ffffff; }
      .edge-text { font: 700 20px Consolas, 'Courier New', monospace; fill: #1e293b; }
      .net-title { font: 700 28px 'Segoe UI', Arial, sans-serif; fill: #0f172a; }
      .net-sub { font: 600 22px 'Segoe UI', Arial, sans-serif; fill: #334155; }
      .net-ip { font: 700 22px Consolas, 'Courier New', monospace; fill: #0f172a; }
    </style>
  </defs>
  <rect width="1500" height="960" fill="#f8fafc"/>
  <text x="35" y="55" class="title">Topologia de Rede — Cardeal Ltda</text>

  <!-- Internet -->
  <rect x="35" y="105" width="320" height="200" rx="16" fill="#e2e8f0" stroke="#64748b" stroke-width="3"/>
  <text x="195" y="165" text-anchor="middle" class="net-title">Internet</text>
  <text x="195" y="212" text-anchor="middle" class="net-sub">NAT VirtualBox</text>
  <text x="195" y="258" text-anchor="middle" class="net-ip">10.0.2.0/24</text>

  <!-- Cabo Internet -> gw -->
  <line x1="355" y1="205" x2="495" y2="205" stroke="#475569" stroke-width="5"/>
  <text x="425" y="185" text-anchor="middle" class="edge-text">Adp 1</text>

  <!-- gw Card -->
  <rect x="495" y="80" width="750" height="250" rx="16" fill="#ffffff" stroke="#1d4ed8" stroke-width="3.5"/>
  <rect x="495" y="80" width="750" height="90" rx="16" fill="#1d4ed8"/>
  <text x="525" y="122" class="card-title">gw — Gateway + DHCP (2 Placas)</text>
  <text x="525" y="154" class="card-sub">Ubuntu Server 26.04 • 1 vCPU • 1 GB RAM</text>
  <text x="525" y="210" class="ip-badge">WAN: NAT (DHCP)  |  LAN: 192.168.50.1/24</text>
  <text x="525" y="254" class="body-text">• Roteamento IPv4 + NAT (MASQUERADE)</text>
  <text x="525" y="296" class="body-text">• Servidor DHCP (192.168.50.100–.200)</text>

  <!-- Cabo gw -> LAN -->
  <line x1="750" y1="330" x2="750" y2="405" stroke="#1d4ed8" stroke-width="5"/>
  <text x="770" y="375" class="edge-text">192.168.50.1/24</text>

  <!-- LAN Bus -->
  <rect x="35" y="405" width="1430" height="65" rx="14" fill="#0f172a"/>
  <text x="750" y="446" text-anchor="middle" class="bus-text">Rede Interna: lan-cardeal (192.168.50.0/24)  •  Domínio: cardeal.local</text>

  <!-- Cabos LAN -> Servidores / Cliente -->
  <line x1="265" y1="470" x2="265" y2="540" stroke="#15803d" stroke-width="5"/>
  <line x1="750" y1="470" x2="750" y2="540" stroke="#b45309" stroke-width="5"/>
  <line x1="1235" y1="470" x2="1235" y2="540" stroke="#6d28d9" stroke-width="5"/>

  <text x="280" y="512" class="edge-text">192.168.50.10</text>
  <text x="765" y="512" class="edge-text">192.168.50.20</text>
  <text x="1250" y="512" class="edge-text">DHCP</text>

  <!-- Card 1: srv-web -->
  <rect x="35" y="540" width="455" height="380" rx="16" fill="#ffffff" stroke="#15803d" stroke-width="3.5"/>
  <rect x="35" y="540" width="455" height="95" rx="16" fill="#15803d"/>
  <text x="60" y="582" class="card-title">srv-web — Serviços</text>
  <text x="60" y="615" class="card-sub">Ubuntu Server • 1 vCPU • 1 GB RAM</text>
  <rect x="60" y="652" width="405" height="48" rx="10" fill="#f0fdf4" stroke="#86efac" stroke-width="2"/>
  <text x="262" y="684" text-anchor="middle" class="ip-badge">IP: 192.168.50.10/24</text>
  <text x="60" y="742" class="body-text">• DNS — BIND9 (porta 53)</text>
  <text x="60" y="796" class="body-text">• Web — Apache2 (porta 80)</text>
  <text x="60" y="850" class="body-text">• Arquivos — Samba (445)</text>

  <!-- Card 2: srv-mail -->
  <rect x="522" y="540" width="455" height="380" rx="16" fill="#ffffff" stroke="#b45309" stroke-width="3.5"/>
  <rect x="522" y="540" width="455" height="95" rx="16" fill="#b45309"/>
  <text x="547" y="582" class="card-title">srv-mail — E-mail</text>
  <text x="547" y="615" class="card-sub">Ubuntu Server • 1 vCPU • 1 GB RAM</text>
  <rect x="547" y="652" width="405" height="48" rx="10" fill="#fffbeb" stroke="#fcd34d" stroke-width="2"/>
  <text x="750" y="684" text-anchor="middle" class="ip-badge">IP: 192.168.50.20/24</text>
  <text x="547" y="742" class="body-text">• SMTP — Postfix (porta 25)</text>
  <text x="547" y="796" class="body-text">• IMAP — Dovecot (porta 143)</text>
  <text x="547" y="850" class="body-text">• Sem TLS (texto claro)</text>

  <!-- Card 3: cliente -->
  <rect x="1010" y="540" width="455" height="380" rx="16" fill="#ffffff" stroke="#6d28d9" stroke-width="3.5"/>
  <rect x="1010" y="540" width="455" height="95" rx="16" fill="#6d28d9"/>
  <text x="1035" y="582" class="card-title">cliente — Desktop</text>
  <text x="1035" y="615" class="card-sub">Ubuntu Desktop • 4 vCPUs • 4 GB RAM</text>
  <rect x="1035" y="652" width="405" height="48" rx="10" fill="#f5f3ff" stroke="#c4b5fd" stroke-width="2"/>
  <text x="1237" y="684" text-anchor="middle" class="ip-badge">IP: DHCP (.100–.200)</text>
  <text x="1035" y="742" class="body-text">• Firefox e Thunderbird</text>
  <text x="1035" y="796" class="body-text">• Acesso ao Samba (arquivos)</text>
  <text x="1035" y="850" class="body-text">• Wireshark (captura na LAN)</text>
</svg>
"""


def render_png_windows(png_path: Path) -> bool:
    ps_script = f"""
Add-Type -AssemblyName System.Drawing

$w = 1500
$h = 960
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

# FONTES GRANDES PARA MAXIMA LEGIBILIDADE NO RELATORIO
$fTitle     = New-Object System.Drawing.Font("Segoe UI", 28, [System.Drawing.FontStyle]::Bold)
$fCardTitle = New-Object System.Drawing.Font("Segoe UI", 23, [System.Drawing.FontStyle]::Bold)
$fCardSub   = New-Object System.Drawing.Font("Segoe UI", 17, [System.Drawing.FontStyle]::Bold)
$fIp        = New-Object System.Drawing.Font("Consolas", 20, [System.Drawing.FontStyle]::Bold)
$fIpSmall   = New-Object System.Drawing.Font("Consolas", 18, [System.Drawing.FontStyle]::Bold)
$fBody      = New-Object System.Drawing.Font("Segoe UI", 20, [System.Drawing.FontStyle]::Regular)
$fBus       = New-Object System.Drawing.Font("Segoe UI", 22, [System.Drawing.FontStyle]::Bold)
$fEdge      = New-Object System.Drawing.Font("Consolas", 18, [System.Drawing.FontStyle]::Bold)
$fNetTitle  = New-Object System.Drawing.Font("Segoe UI", 25, [System.Drawing.FontStyle]::Bold)

$bDark  = New-Object System.Drawing.SolidBrush ([System.Drawing.ColorTranslator]::FromHtml("#0f172a"))
$bSlate = New-Object System.Drawing.SolidBrush ([System.Drawing.ColorTranslator]::FromHtml("#334155"))
$bBody  = New-Object System.Drawing.SolidBrush ([System.Drawing.ColorTranslator]::FromHtml("#1e293b"))
$bWhite = [System.Drawing.Brushes]::White
$bLight = New-Object System.Drawing.SolidBrush ([System.Drawing.ColorTranslator]::FromHtml("#f1f5f9"))

$sfCenter = New-Object System.Drawing.StringFormat
$sfCenter.Alignment = [System.Drawing.StringAlignment]::Center
$sfCenter.LineAlignment = [System.Drawing.StringAlignment]::Center

# Titulo principal
$g.DrawString("Topologia de Rede — Cardeal Ltda", $fTitle, $bDark, 35, 20)

# Internet / NAT
Fill-Rounded 35 105 320 200 16 "#e2e8f0" "#64748b" 3.5
$g.DrawString("Internet", $fNetTitle, $bDark, (New-Object System.Drawing.RectangleF 35, 120, 320, 46), $sfCenter)
$g.DrawString("NAT VirtualBox", $fBody, $bSlate, (New-Object System.Drawing.RectangleF 35, 175, 320, 40), $sfCenter)
$g.DrawString("10.0.2.0/24", $fIp, $bDark, (New-Object System.Drawing.RectangleF 35, 228, 320, 42), $sfCenter)

# Conexao Internet <-> gw
$pNet = New-Object System.Drawing.Pen ([System.Drawing.ColorTranslator]::FromHtml("#475569")), 5
$g.DrawLine($pNet, 355, 205, 495, 205)
$g.DrawString("Adp 1", $fEdge, $bSlate, (New-Object System.Drawing.RectangleF 355, 160, 140, 36), $sfCenter)

# gw card (2 placas)
Fill-Rounded 495 80 750 250 16 "#ffffff" "#1d4ed8" 3.5
Draw-HeaderBand 495 80 750 92 16 "#1d4ed8"
$g.DrawString("gw — Gateway + DHCP (2 Placas)", $fCardTitle, $bWhite, 520, 92)
$g.DrawString("Ubuntu Server 26.04 • 1 vCPU • 1 GB RAM", $fCardSub, $bLight, 520, 134)
$g.DrawString("WAN: NAT (DHCP)  |  LAN: 192.168.50.1/24", $fIpSmall, $bDark, 520, 186)
$g.DrawString("• Roteamento IPv4 + NAT (MASQUERADE)", $fBody, $bBody, 520, 230)
$g.DrawString("• Servidor DHCP (192.168.50.100–.200)", $fBody, $bBody, 520, 274)

# Conexao gw -> LAN
$pGw = New-Object System.Drawing.Pen ([System.Drawing.ColorTranslator]::FromHtml("#1d4ed8")), 5
$g.DrawLine($pGw, 750, 330, 750, 405)
$g.DrawString("192.168.50.1/24", $fEdge, $bSlate, 768, 354)

# Barramento LAN
Fill-Rounded 35 405 1430 65 14 "#0f172a" $null 0
$g.DrawString("Rede Interna: lan-cardeal (192.168.50.0/24)   •   Domínio: cardeal.local", $fBus, $bWhite, (New-Object System.Drawing.RectangleF 35, 405, 1430, 65), $sfCenter)

# Conectores LAN -> 3 VMs
$pWeb  = New-Object System.Drawing.Pen ([System.Drawing.ColorTranslator]::FromHtml("#15803d")), 5
$pMail = New-Object System.Drawing.Pen ([System.Drawing.ColorTranslator]::FromHtml("#b45309")), 5
$pCli  = New-Object System.Drawing.Pen ([System.Drawing.ColorTranslator]::FromHtml("#6d28d9")), 5

$g.DrawLine($pWeb,  265, 470, 265, 540)
$g.DrawLine($pMail, 750, 470, 750, 540)
$g.DrawLine($pCli, 1235, 470, 1235, 540)

$g.DrawString("192.168.50.10", $fEdge, $bSlate, 280, 492)
$g.DrawString("192.168.50.20", $fEdge, $bSlate, 765, 492)
$g.DrawString("DHCP", $fEdge, $bSlate, 1250, 492)

# Card 1: srv-web
Fill-Rounded 35 540 455 380 16 "#ffffff" "#15803d" 3.5
Draw-HeaderBand 35 540 455 96 16 "#15803d"
$g.DrawString("srv-web — Serviços", $fCardTitle, $bWhite, 55, 552)
$g.DrawString("Ubuntu Server • 1 vCPU • 1 GB RAM", $fCardSub, $bLight, 55, 595)
Fill-Rounded 55 650 415 50 10 "#f0fdf4" "#86efac" 2
$g.DrawString("IP: 192.168.50.10/24", $fIp, $bDark, (New-Object System.Drawing.RectangleF 55, 650, 415, 50), $sfCenter)
$g.DrawString("• DNS — BIND9 (porta 53)", $fBody, $bBody, 58, 725)
$g.DrawString("• Web — Apache2 (porta 80)", $fBody, $bBody, 58, 778)
$g.DrawString("• Arquivos — Samba (445)", $fBody, $bBody, 58, 831)

# Card 2: srv-mail
Fill-Rounded 522 540 455 380 16 "#ffffff" "#b45309" 3.5
Draw-HeaderBand 522 540 455 96 16 "#b45309"
$g.DrawString("srv-mail — E-mail", $fCardTitle, $bWhite, 542, 552)
$g.DrawString("Ubuntu Server • 1 vCPU • 1 GB RAM", $fCardSub, $bLight, 542, 595)
Fill-Rounded 542 650 415 50 10 "#fffbeb" "#fcd34d" 2
$g.DrawString("IP: 192.168.50.20/24", $fIp, $bDark, (New-Object System.Drawing.RectangleF 542, 650, 415, 50), $sfCenter)
$g.DrawString("• SMTP — Postfix (porta 25)", $fBody, $bBody, 545, 725)
$g.DrawString("• IMAP — Dovecot (porta 143)", $fBody, $bBody, 545, 778)
$g.DrawString("• Sem TLS (texto claro)", $fBody, $bBody, 545, 831)

# Card 3: cliente
Fill-Rounded 1010 540 455 380 16 "#ffffff" "#6d28d9" 3.5
Draw-HeaderBand 1010 540 455 96 16 "#6d28d9"
$g.DrawString("cliente — Desktop", $fCardTitle, $bWhite, 1030, 552)
$g.DrawString("Ubuntu Desktop • 4 vCPUs • 4 GB RAM", $fCardSub, $bLight, 1030, 595)
Fill-Rounded 1030 650 415 50 10 "#f5f3ff" "#c4b5fd" 2
$g.DrawString("IP: DHCP (.100–.200)", $fIp, $bDark, (New-Object System.Drawing.RectangleF 1030, 650, 415, 50), $sfCenter)
$g.DrawString("• Firefox e Thunderbird", $fBody, $bBody, 1033, 725)
$g.DrawString("• Acesso ao Samba (arquivos)", $fBody, $bBody, 1033, 778)
$g.DrawString("• Wireshark (captura LAN)", $fBody, $bBody, 1033, 831)

$bmp.Save("{str(png_path)}", [System.Drawing.Imaging.ImageFormat]::Png)
$g.Dispose()
$bmp.Dispose()
"""
    with tempfile.NamedTemporaryFile(
        mode="w", suffix=".ps1", encoding="utf-8-sig", delete=False
    ) as tmp:
        tmp.write(ps_script)
        tmp_path = Path(tmp.name)
    try:
        res = subprocess.run(
            ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(tmp_path)],
            capture_output=True,
            text=True,
        )
    finally:
        tmp_path.unlink(missing_ok=True)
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
