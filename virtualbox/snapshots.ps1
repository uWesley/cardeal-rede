<#
.SYNOPSIS
    Finaliza o pós-instalação das 4 VMs: ejeta ISOs, restaura 2 vCPUs, reduz RAM dos servidores para 1 GB e cria snapshots limpos.
#>
[CmdletBinding()]
param(
    [string]$SnapshotName = "base-limpa",
    [int]$ServerOperRamMB = 1024,
    [int]$OperCpus = 2,
    [int]$ClienteOperCpus = 4,
    [switch]$PowerOff
)

$ErrorActionPreference = "Stop"

function Resolve-VBoxManage {
    $cmd = Get-Command VBoxManage.exe -ErrorAction SilentlyContinue
    if ($cmd) { return $cmd.Source }
    $defaultPath = "C:\Program Files\Oracle\VirtualBox\VBoxManage.exe"
    if (Test-Path $defaultPath) { return $defaultPath }
    throw "VBoxManage.exe não encontrado."
}

function Invoke-VBox {
    param([string[]]$Arguments)
    & $script:VBoxManage @Arguments
    if ($LASTEXITCODE -ne 0) {
        throw "Falha ao executar: VBoxManage $($Arguments -join ' ')"
    }
}

$script:VBoxManage = Resolve-VBoxManage
$servers = @("gw", "srv-web", "srv-mail")
$allVms = @("gw", "srv-web", "srv-mail", "cliente")

$running = & $script:VBoxManage list runningvms

foreach ($vm in $allVms) {
    if ($running -match "`"$([regex]::Escape($vm))`"") {
        if ($PowerOff) {
            Write-Host "[Snapshots] Desligando VM '$vm' via ACPI..." -ForegroundColor Yellow
            & $script:VBoxManage controlvm $vm acpipowerbutton | Out-Null
            $deadline = (Get-Date).AddSeconds(60)
            while ((& $script:VBoxManage list runningvms) -match "`"$([regex]::Escape($vm))`"") {
                if ((Get-Date) -gt $deadline) {
                    throw "Tempo esgotado aguardando desligamento gracioso de '$vm'."
                }
                Start-Sleep -Seconds 2
            }
        } else {
            throw "A VM '$vm' ainda está em execução. Desligue-a antes ou execute com -PowerOff."
        }
    }
}

foreach ($vm in $allVms) {
    Write-Host "[Snapshots] Ejetando mídias DVD de '$vm'..." -ForegroundColor Cyan
    & $script:VBoxManage storageattach $vm --storagectl "SATA" --port 1 --device 0 --type dvddrive --medium emptydrive 2>$null
    & $script:VBoxManage storageattach $vm --storagectl "SATA" --port 2 --device 0 --type dvddrive --medium emptydrive 2>$null

    $targetCpus = if ($vm -eq "cliente") { $ClienteOperCpus } else { $OperCpus }
    Write-Host "[Snapshots] Ajustando CPUs de '$vm' para $targetCpus vCPUs..." -ForegroundColor Cyan
    Invoke-VBox @("modifyvm", $vm, "--cpus", "$targetCpus")

    if ($servers -contains $vm) {
        Write-Host "[Snapshots] Ajustando RAM de '$vm' para $ServerOperRamMB MB..." -ForegroundColor Cyan
        Invoke-VBox @("modifyvm", $vm, "--memory", "$ServerOperRamMB")
    }

    Write-Host "[Snapshots] Criando snapshot '$SnapshotName' em '$vm'..." -ForegroundColor Green
    Invoke-VBox @("snapshot", $vm, "take", $SnapshotName, "--description", "Ubuntu 26.04.1 LTS base limpa (SSH + Git)")
}

Write-Host "`nSnapshots '$SnapshotName' criados com sucesso: $OperCpus vCPUs em todas as VMs e ${ServerOperRamMB} MB de RAM nos servidores." -ForegroundColor Green
