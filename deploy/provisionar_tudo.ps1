<#
.SYNOPSIS
    Orquestra o provisionamento modular via SSH na ordem: gw -> srv-web -> srv-mail -> cliente.
.DESCRIPTION
    Copia apenas os diretórios necessários deste repositório para cada VM via
    SCP/SSH (usando gw em 127.0.0.1:2222 como ProxyJump para a rede interna) e
    executa os scripts setup.sh de forma idempotente.
#>
[CmdletBinding()]
param(
    [string]$GwHost = "127.0.0.1",
    [int]$GwPort = 2222,
    [string]$User = "user",
    [string]$SrvWebIP = "192.168.50.10",
    [string]$SrvMailIP = "192.168.50.20",
    [string]$ClienteIP = "",
    [string]$SshKeyPath = "",
    [string]$SshPassword = "",
    [switch]$SkipCliente,
    [switch]$OnlyCliente
)

$ErrorActionPreference = "Stop"

$RepoRoot = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path

foreach ($tool in @("ssh", "scp")) {
    if (-not (Get-Command $tool -ErrorAction SilentlyContinue)) {
        throw "Cliente OpenSSH ('$tool') não encontrado no Windows."
    }
}

$AskPassFile = $null
if ($SshPassword) {
    $AskPassFile = Join-Path $env:TEMP ("cardeal_askpass_" + [guid]::NewGuid().ToString("N") + ".cmd")
    Set-Content -Path $AskPassFile -Value "@echo off`r`necho $SshPassword" -Encoding ASCII
    $env:SSH_ASKPASS = $AskPassFile
    $env:SSH_ASKPASS_REQUIRE = "force"
    $env:DISPLAY = "1"
}

$CommonSshOpts = @(
    "-o", "StrictHostKeyChecking=no",
    "-o", "UserKnownHostsFile=NUL",
    "-o", "LogLevel=ERROR"
)
$ProxyKeyOpt = ""
if ($SshKeyPath) {
    if (-not (Test-Path $SshKeyPath)) {
        throw "Chave SSH não encontrada: $SshKeyPath"
    }
    $CommonSshOpts += @("-i", $SshKeyPath)
    $ProxyKeyOpt = "-i `"$SshKeyPath`" "
}

$ProxyCmd = "ssh -o StrictHostKeyChecking=no -o UserKnownHostsFile=NUL -o LogLevel=ERROR ${ProxyKeyOpt}-W %h:%p -p $GwPort ${User}@${GwHost}"

function Invoke-SshGw {
    param([string]$RemoteCmd)
    & ssh @CommonSshOpts -p $GwPort "${User}@${GwHost}" $RemoteCmd
    if ($LASTEXITCODE -ne 0) {
        throw "Erro executando comando na VM gw: $RemoteCmd"
    }
}

function Invoke-SshLan {
    param([string]$TargetIP, [string]$RemoteCmd)
    & ssh @CommonSshOpts -o "ProxyCommand=$ProxyCmd" "${User}@${TargetIP}" $RemoteCmd
    if ($LASTEXITCODE -ne 0) {
        throw "Erro executando comando em ${TargetIP}: $RemoteCmd"
    }
}

function Copy-DirsToGw {
    param([string[]]$Dirs)
    Invoke-SshGw "rm -rf /tmp/cardeal-deploy && mkdir -p /tmp/cardeal-deploy"
    foreach ($dir in $Dirs) {
        $localPath = Join-Path $RepoRoot $dir
        & scp @CommonSshOpts -P $GwPort -r $localPath "${User}@${GwHost}:/tmp/cardeal-deploy/"
        if ($LASTEXITCODE -ne 0) {
            throw "Falha ao copiar '$dir' para gw."
        }
    }
}

function Copy-DirsToLan {
    param([string]$TargetIP, [string[]]$Dirs)
    Invoke-SshLan $TargetIP "rm -rf /tmp/cardeal-deploy && mkdir -p /tmp/cardeal-deploy"
    foreach ($dir in $Dirs) {
        $localPath = Join-Path $RepoRoot $dir
        & scp @CommonSshOpts -o "ProxyCommand=$ProxyCmd" -r $localPath "${User}@${TargetIP}:/tmp/cardeal-deploy/"
        if ($LASTEXITCODE -ne 0) {
            throw "Falha ao copiar '$dir' para $TargetIP."
        }
    }
}

function Find-ClienteDhcpIP {
    Write-Host "[Deploy] Consultando leases DHCP no gateway para localizar a VM 'cliente'..." -ForegroundColor Cyan
    $py = @'
import re, pathlib
p = pathlib.Path("/var/lib/dhcp/dhcpd.leases")
text = p.read_text(encoding="utf-8", errors="ignore") if p.exists() else ""
leases = re.findall(r"lease\s+([0-9.]+)\s*\{(.*?)\}", text, re.S)
pref = [ip for ip, body in leases if 'client-hostname "cliente"' in body]
active = [ip for ip, body in leases if "binding state active" in body]
print(pref[-1] if pref else (active[-1] if active else ""))
'@
    $b64 = [Convert]::ToBase64String([System.Text.Encoding]::UTF8.GetBytes($py))
    $ip = ((& ssh @CommonSshOpts -p $GwPort "${User}@${GwHost}" "echo $b64 | base64 -d | python3") | Out-String).Trim()
    return $ip
}

try {
    if (-not $OnlyCliente) {
        Write-Host "=== [1/4] Provisionando GW (Roteamento + NAT + DHCP) ===" -ForegroundColor Green
        Copy-DirsToGw @("gateway", "dhcp")
        Invoke-SshGw "sudo bash /tmp/cardeal-deploy/gateway/setup.sh && sudo bash /tmp/cardeal-deploy/dhcp/setup.sh"

        Write-Host "`n=== [2/4] Provisionando SRV-WEB (Rede + DNS + Apache2 + Samba) ===" -ForegroundColor Green
        Copy-DirsToLan $SrvWebIP @("dns", "web", "smb")
        Invoke-SshLan $SrvWebIP "sudo bash /tmp/cardeal-deploy/dns/00-rede-srv-web.sh && sudo bash /tmp/cardeal-deploy/dns/setup.sh && sudo bash /tmp/cardeal-deploy/web/setup.sh && sudo bash /tmp/cardeal-deploy/smb/setup.sh"

        Write-Host "`n=== [3/4] Provisionando SRV-MAIL (Rede + Postfix + Dovecot) ===" -ForegroundColor Green
        Copy-DirsToLan $SrvMailIP @("email")
        Invoke-SshLan $SrvMailIP "sudo bash /tmp/cardeal-deploy/email/00-rede-srv-mail.sh && sudo bash /tmp/cardeal-deploy/email/setup.sh"
    }

    if (-not $SkipCliente) {
        Write-Host "`n=== [4/4] Provisionando CLIENTE (Estação de Trabalho + Testes) ===" -ForegroundColor Green
        if (-not $ClienteIP) {
            $ClienteIP = Find-ClienteDhcpIP
        }
        if (-not $ClienteIP) {
            Write-Warning "Não foi possível descobrir automaticamente o IP DHCP da VM 'cliente'."
            $ClienteIP = Read-Host "Informe o IP atual da VM 'cliente' (ex: 192.168.50.100)"
        }
        Write-Host "[Deploy] Alvo cliente: $ClienteIP" -ForegroundColor Cyan
        Copy-DirsToLan $ClienteIP @("cliente", "tests")
        Invoke-SshLan $ClienteIP "sudo bash /tmp/cardeal-deploy/cliente/setup.sh && mkdir -p ~/tests && cp -f /tmp/cardeal-deploy/tests/validar_infra.sh ~/tests/validar_infra.sh && chmod +x ~/tests/validar_infra.sh"
    }

    Write-Host "`nProvisionamento concluído com sucesso!" -ForegroundColor Green
    Write-Host "Para validar na VM cliente, execute: bash ~/tests/validar_infra.sh" -ForegroundColor Yellow
}
finally {
    if ($AskPassFile -and (Test-Path $AskPassFile)) {
        Remove-Item -Force $AskPassFile -ErrorAction SilentlyContinue
    }
}
