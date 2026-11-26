<#
.SYNOPSIS
    Cria e configura as 4 máquinas virtuais do projeto Cardeal Ltda no VirtualBox.
.DESCRIPTION
    Cria as VMs gw, srv-web, srv-mail e cliente com a topologia definida no
    parecer técnico, anexando as ISOs do Ubuntu 26.04.1 LTS e as respectivas
    ISOs cidata-*-base.iso geradas em autoinstall/.
#>
[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)]
    [string]$UbuntuServerIso,

    [Parameter(Mandatory = $true)]
    [string]$UbuntuDesktopIso,

    [string]$VmBaseDir = (Join-Path $env:USERPROFILE "VirtualBox VMs"),
    [string]$CidataDir = (Join-Path $PSScriptRoot "..\autoinstall"),
    [string]$InternalNet = "lan-cardeal",
    [int]$ServerInstallRamMB = 3072,
    [int]$InstallCpus = 1,
    [switch]$Force
)

$ErrorActionPreference = "Stop"

function Resolve-VBoxManage {
    $cmd = Get-Command VBoxManage.exe -ErrorAction SilentlyContinue
    if ($cmd) { return $cmd.Source }
    $defaultPath = "C:\Program Files\Oracle\VirtualBox\VBoxManage.exe"
    if (Test-Path $defaultPath) { return $defaultPath }
    throw "VBoxManage.exe não encontrado. Verifique a instalação do VirtualBox."
}

function Invoke-VBox {
    param([string[]]$Arguments)
    & $script:VBoxManage @Arguments
    if ($LASTEXITCODE -ne 0) {
        throw "Falha ao executar: VBoxManage $($Arguments -join ' ')"
    }
}

$script:VBoxManage = Resolve-VBoxManage

if (-not (Test-Path $UbuntuServerIso)) {
    throw "ISO do Ubuntu Server não encontrada: $UbuntuServerIso"
}
if (-not (Test-Path $UbuntuDesktopIso)) {
    throw "ISO do Ubuntu Desktop não encontrada: $UbuntuDesktopIso"
}

$UbuntuServerIso = (Resolve-Path $UbuntuServerIso).Path
$UbuntuDesktopIso = (Resolve-Path $UbuntuDesktopIso).Path
$CidataDir = (Resolve-Path $CidataDir).Path

$vms = @(
    @{
        Name       = "gw"
        RamMB      = $ServerInstallRamMB
        Cpus       = $InstallCpus
        DiskMB     = 20480
        VramMB     = 32
        Gfx        = "vboxvga"
        Accel3D    = "off"
        IsServer   = $true
        InstallIso = $UbuntuServerIso
        CidataIso  = (Join-Path $CidataDir "cidata-gw-base.iso")
        IsGateway  = $true
    },
    @{
        Name       = "srv-web"
        RamMB      = $ServerInstallRamMB
        Cpus       = $InstallCpus
        DiskMB     = 20480
        VramMB     = 32
        Gfx        = "vboxvga"
        Accel3D    = "off"
        IsServer   = $true
        InstallIso = $UbuntuServerIso
        CidataIso  = (Join-Path $CidataDir "cidata-srv-web-base.iso")
        IsGateway  = $false
    },
    @{
        Name       = "srv-mail"
        RamMB      = $ServerInstallRamMB
        Cpus       = $InstallCpus
        DiskMB     = 20480
        VramMB     = 32
        Gfx        = "vboxvga"
        Accel3D    = "off"
        IsServer   = $true
        InstallIso = $UbuntuServerIso
        CidataIso  = (Join-Path $CidataDir "cidata-srv-mail-base.iso")
        IsGateway  = $false
    },
    @{
        Name       = "cliente"
        RamMB      = 4096
        Cpus       = $InstallCpus
        DiskMB     = 25600
        VramMB     = 128
        Gfx        = "vmsvga"
        Accel3D    = "off"
        IsServer   = $false
        InstallIso = $UbuntuDesktopIso
        CidataIso  = (Join-Path $CidataDir "cidata-cliente-base.iso")
        IsGateway  = $false
    }
)

foreach ($vm in $vms) {
    if (-not (Test-Path $vm.CidataIso)) {
        throw "ISO autoinstall não encontrada: $($vm.CidataIso). Execute autoinstall/gerar_isos_base.sh no WSL primeiro."
    }
}

$existingList = & $script:VBoxManage list vms

foreach ($vm in $vms) {
    $name = $vm.Name
    if ($existingList -match "`"$([regex]::Escape($name))`"") {
        if (-not $Force) {
            throw "A VM '$name' já existe no VirtualBox. Use -Force para recriar ou remova-a manualmente."
        }
        Write-Host "[VirtualBox] Removendo VM existente '$name'..." -ForegroundColor Yellow
        & $script:VBoxManage controlvm $name poweroff 2>$null | Out-Null
        Start-Sleep -Seconds 2
        Invoke-VBox @("unregistervm", $name, "--delete")
    }

    $vmFolder = Join-Path $VmBaseDir $name
    $vdiPath = Join-Path $vmFolder "$name.vdi"

    Write-Host "[VirtualBox] Criando VM '$name'..." -ForegroundColor Cyan
    Invoke-VBox @("createvm", "--name", $name, "--ostype", "Ubuntu_64", "--basefolder", $VmBaseDir, "--register")

    Invoke-VBox @(
        "modifyvm", $name,
        "--memory", "$($vm.RamMB)",
        "--cpus", "$($vm.Cpus)",
        "--vram", "$($vm.VramMB)",
        "--graphicscontroller", $vm.Gfx,
        "--accelerate-3d", $vm.Accel3D,
        "--ioapic", "on",
        "--x86-pae", "on",
        "--x86-hpet", "on",
        "--rtc-use-utc", "on",
        "--paravirt-provider", "kvm",
        "--nested-hw-virt", "off",
        "--boot1", "disk",
        "--boot2", "dvd",
        "--boot3", "none",
        "--boot4", "none"
    )

    if ($vm.IsServer) {
        Invoke-VBox @(
            "modifyvm", $name,
            "--audio-enabled", "off",
            "--audio-driver", "none",
            "--usb-ohci", "off",
            "--usb-ehci", "off",
            "--usb-xhci", "off",
            "--mouse", "ps2",
            "--keyboard", "ps2"
        )
    }

    if ($name -eq "cliente") {
        Invoke-VBox @("modifyvm", $name, "--clipboard-mode", "bidirectional", "--draganddrop", "bidirectional")
    }

    if ($vm.IsGateway) {
        Invoke-VBox @(
            "modifyvm", $name,
            "--nic1", "nat",
            "--nictype1", "82540EM",
            "--natpf1", "ssh-gw,tcp,127.0.0.1,2222,,22",
            "--nic2", "intnet",
            "--intnet2", $InternalNet,
            "--nictype2", "82540EM"
        )
    } else {
        Invoke-VBox @(
            "modifyvm", $name,
            "--nic1", "intnet",
            "--intnet1", $InternalNet,
            "--nictype1", "82540EM"
        )
    }

    Invoke-VBox @("createmedium", "disk", "--filename", $vdiPath, "--size", "$($vm.DiskMB)", "--format", "VDI", "--variant", "Standard")

    Invoke-VBox @("storagectl", $name, "--name", "SATA", "--add", "sata", "--controller", "IntelAhci", "--portcount", "4", "--hostiocache", "on")
    Invoke-VBox @("storageattach", $name, "--storagectl", "SATA", "--port", "0", "--device", "0", "--type", "hdd", "--medium", $vdiPath)
    Invoke-VBox @("storageattach", $name, "--storagectl", "SATA", "--port", "1", "--device", "0", "--type", "dvddrive", "--medium", $vm.InstallIso)
    Invoke-VBox @("storageattach", $name, "--storagectl", "SATA", "--port", "2", "--device", "0", "--type", "dvddrive", "--medium", $vm.CidataIso)

    Write-Host "[VirtualBox] VM '$name' configurada com sucesso." -ForegroundColor Green
}

Write-Host "`nTodas as 4 VMs foram criadas com $InstallCpus vCPU para instalação estável sob Hyper-V/NEM!" -ForegroundColor Green
Write-Host "O Ubuntu Server detecta o disco 'cidata' automaticamente; após instalar todas, execute .\virtualbox\snapshots.ps1 para restaurar 2 vCPUs e 1 GB RAM." -ForegroundColor Yellow
Write-Host "Contingência GRUB (se necessário na 'cliente' ou servidoras): pressione 'e' e adicione 'clocksource=hpet nomodeset' antes de '---'." -ForegroundColor Yellow
