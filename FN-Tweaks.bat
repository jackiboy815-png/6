<# :
@echo off
title FN-Tweaks
set "FN_SELF=%~f0"
powershell.exe -NoProfile -ExecutionPolicy Bypass -Command "Invoke-Expression ([IO.File]::ReadAllText($env:FN_SELF, [Text.Encoding]::UTF8))"
if errorlevel 1 pause
exit /b
#>
# FN-Tweaks: weniger Input-Delay / stabilere FPS in Fortnite. Einfach doppelklicken.
# Braucht keine Admin-Rechte und fasst weder Spiel noch Anti-Cheat an.
$ErrorActionPreference = 'Stop'

$BackupDir  = Join-Path $env:LOCALAPPDATA 'FN-Tweaks'
$BackupFile = Join-Path $BackupDir 'backup.json'
$UltimatePlan = 'e9a42b02-d5df-448d-aa00-03f14749eb61'
$HighPerfPlan = '8c5e7fda-e8bf-4a96-9a85-a6e23a8c635c'
$GpuPrefKey = 'Software\Microsoft\DirectX\UserGpuPreferences'

# --- Zugriff auf Registry / System (nur HKEY_CURRENT_USER wird geschrieben) ---
function Get-Reg($Key, $Name) {
    $k = [Microsoft.Win32.Registry]::CurrentUser.OpenSubKey($Key)
    if (-not $k) { return $null }
    try {
        if ($k.GetValueNames() -notcontains $Name) { return $null }
        [pscustomobject]@{ Value = $k.GetValue($Name); Kind = "$($k.GetValueKind($Name))" }
    } finally { $k.Close() }
}
function Set-Reg($Key, $Name, $Value, $Kind) {
    $k = [Microsoft.Win32.Registry]::CurrentUser.CreateSubKey($Key)
    try {
        if ($Kind -eq 'DWord') { $Value = [int]$Value }
        $k.SetValue($Name, $Value, [Microsoft.Win32.RegistryValueKind]$Kind)
    } finally { $k.Close() }
}
function Remove-Reg($Key, $Name) {
    $k = [Microsoft.Win32.Registry]::CurrentUser.OpenSubKey($Key, $true)
    if ($k) { try { $k.DeleteValue($Name, $false) } finally { $k.Close() } }
}
function Invoke-PowerCfg([string[]]$Arguments) {
    # 2>&1 würde in PowerShell 5.1 mit 'Stop' abbrechen, daher hier 'Continue'
    $ErrorActionPreference = 'Continue'
    $out = & powercfg.exe @Arguments 2>&1 | Out-String
    [pscustomobject]@{ Ok = ($LASTEXITCODE -eq 0); Text = $out }
}
function Get-ActivePlan {
    $r = Invoke-PowerCfg @('/getactivescheme')
    if ($r.Text -match '[0-9a-fA-F]{8}(-[0-9a-fA-F]{4}){3}-[0-9a-fA-F]{12}') { $Matches[0] }
}
function Get-Hw($Class) { @(Get-CimInstance $Class -ErrorAction SilentlyContinue) }

function Find-Fortnite {
    $rel = 'FortniteGame\Binaries\Win64\FortniteClient-Win64-Shipping.exe'
    $dat = Join-Path $env:ProgramData 'Epic\UnrealEngineLauncher\LauncherInstalled.dat'
    if (Test-Path -LiteralPath $dat) {
        $app = (Get-Content -LiteralPath $dat -Raw | ConvertFrom-Json).InstallationList |
            Where-Object { $_.AppName -eq 'Fortnite' } | Select-Object -First 1
        if ($app) {
            $exe = $app.InstallLocation.Replace('/', '\').TrimEnd('\') + '\' + $rel
            if (Test-Path -LiteralPath $exe) { return $exe }
        }
    }
}

# Grund, warum der Energieplan NICHT geändert werden soll (oder nichts)
function Get-PlanSkipReason {
    if (Get-Hw 'Win32_Battery') {
        return 'Laptop erkannt: nimm stattdessen den Leistungsmodus vom Hersteller-Tool und spiel am Netzteil.'
    }
    $cpu = (Get-Hw 'Win32_Processor' | Select-Object -First 1).Name
    if ($cpu -match '(79[05]0|7945|99[05]0|9955)(HX|X)3D') {
        return 'Ryzen X3D mit zwei CCDs erkannt: braucht den Plan "Ausbalanciert", damit Spiele auf dem Cache-CCD laufen.'
    }
}

function Set-GpuPreference([string]$Current) {
    # andere Einträge (z.B. AutoHDREnable) im selben Wert behalten
    $rest = @($Current -split ';' | Where-Object { $_ -and $_ -notmatch '^GpuPreference=' })
    (@($rest) + 'GpuPreference=2') -join ';' | ForEach-Object { "$_;" }
}

# --- Modi ---
function Show-Check {
    Write-Host "`n== Dein PC ==" -ForegroundColor Cyan
    Get-Hw 'Win32_Processor' | ForEach-Object { Write-Host "CPU:         $($_.Name.Trim())" }
    Get-Hw 'Win32_VideoController' | ForEach-Object {
        Write-Host "GPU:         $($_.Name) (Treiber $($_.DriverVersion))"
        if ($_.CurrentRefreshRate) { Write-Host "  Monitor:   läuft mit $($_.CurrentRefreshRate) Hz  -> muss das Maximum deines Monitors sein" }
    }
    $ram = @(Get-Hw 'Win32_PhysicalMemory')
    $ram | ForEach-Object {
        Write-Host "RAM:         $([math]::Round($_.Capacity / 1GB)) GB, läuft mit $($_.ConfiguredClockSpeed) MT/s ($("$($_.PartNumber)".Trim()))"
    }
    if ($ram) { Write-Host '  -> niedriger als auf der Packung? Dann ist XMP/EXPO im BIOS aus.' }
    if ($ram.Count -eq 1) { Write-Host '  -> nur EIN Riegel erkannt: Single-Channel kostet in Fortnite spürbar FPS.' -ForegroundColor Yellow }
    Get-Hw 'Win32_BaseBoard' | ForEach-Object { Write-Host "Mainboard:   $($_.Manufacturer) $($_.Product)" }
    Get-Hw 'Win32_BIOS' | ForEach-Object { Write-Host "BIOS:        $($_.SMBIOSBIOSVersion)" }
    $sb = Get-ItemProperty 'HKLM:\SYSTEM\CurrentControlSet\Control\SecureBoot\State' -ErrorAction SilentlyContinue
    $sbText = if ($sb -and $sb.UEFISecureBootEnabled -eq 1) { 'an' } else { 'aus/unbekannt (für Fortnite-Turniere nötig)' }
    Write-Host "Secure Boot: $sbText"
    $exe = Find-Fortnite
    Write-Host "Fortnite:    $(if ($exe) { $exe } else { 'nicht gefunden' })"
    Write-Host "Tweaks:      $(if (Test-Path -LiteralPath $BackupFile) { 'aktiv' } else { 'nicht aktiv' })"
}

function Invoke-Apply {
    if (Test-Path -LiteralPath $BackupFile) {
        Write-Warning 'Die Tweaks sind schon aktiv. Zum Neu-Anwenden zuerst Punkt 3 (Rückgängig) ausführen.'
        return
    }
    $tweaks = @(
        @{ Key = 'Software\Microsoft\GameBar'; Name = 'AutoGameModeEnabled'; Value = 1; Kind = 'DWord'; Text = 'Windows-Spielmodus an' }
        @{ Key = 'System\GameConfigStore'; Name = 'GameDVR_Enabled'; Value = 0; Kind = 'DWord'; Text = 'Game DVR aus' }
        @{ Key = 'Software\Microsoft\Windows\CurrentVersion\GameDVR'; Name = 'AppCaptureEnabled'; Value = 0; Kind = 'DWord'; Text = 'Hintergrund-Aufnahme aus' }
        @{ Key = 'Control Panel\Mouse'; Name = 'MouseSpeed'; Value = '0'; Kind = 'String'; Text = 'Mausbeschleunigung aus' }
        @{ Key = 'Control Panel\Mouse'; Name = 'MouseThreshold1'; Value = '0'; Kind = 'String'; Text = 'Maus-Schwelle 1 auf 0' }
        @{ Key = 'Control Panel\Mouse'; Name = 'MouseThreshold2'; Value = '0'; Kind = 'String'; Text = 'Maus-Schwelle 2 auf 0' }
        @{ Key = 'Software\Microsoft\Windows\CurrentVersion\Themes\Personalize'; Name = 'EnableTransparency'; Value = 0; Kind = 'DWord'; Text = 'Transparenz-Effekte aus' }
    )
    $exe = Find-Fortnite
    if ($exe) {
        $old = Get-Reg $GpuPrefKey $exe
        $tweaks += @{ Key = $GpuPrefKey; Name = $exe; Value = (Set-GpuPreference $old.Value); Kind = 'String'; Text = 'Fortnite nutzt die schnelle Grafikkarte' }
    } else {
        Write-Warning 'Fortnite nicht gefunden, GPU-Einstellung übersprungen.'
    }

    $skip = Get-PlanSkipReason
    $plan = $null
    if (-not $skip) {
        $active = Get-ActivePlan
        if ($active) { $plan = @{ Old = $active; New = [guid]::NewGuid().ToString() } }
        else { $skip = 'Aktiver Energieplan konnte nicht gelesen werden.' }
    }

    # Erst sichern, dann ändern
    $saved = foreach ($t in $tweaks) {
        $o = Get-Reg $t.Key $t.Name
        @{ Key = $t.Key; Name = $t.Name; Existed = [bool]$o; Value = $o.Value; Kind = $o.Kind }
    }
    New-Item -ItemType Directory -Force -Path $BackupDir | Out-Null
    @{ Registry = @($saved); Plan = $plan } | ConvertTo-Json -Depth 5 | Set-Content -LiteralPath $BackupFile -Encoding UTF8

    foreach ($t in $tweaks) {
        try { Set-Reg $t.Key $t.Name $t.Value $t.Kind; Write-Host "[OK] $($t.Text)" -ForegroundColor Green }
        catch { Write-Warning "$($t.Text): $($_.Exception.Message)" }
    }

    if ($skip) { Write-Host "[--] Energieplan bleibt: $skip" -ForegroundColor Yellow }
    else {
        $r = Invoke-PowerCfg @('/duplicatescheme', $UltimatePlan, $plan.New)
        if (-not $r.Ok) { $r = Invoke-PowerCfg @('/duplicatescheme', $HighPerfPlan, $plan.New) }
        if ($r.Ok) {
            Invoke-PowerCfg @('/changename', $plan.New, 'FN-Tweaks') | Out-Null
            # USB: selektives Energiesparen aus (nur in diesem Plan)
            $usb = Invoke-PowerCfg @('/setacvalueindex', $plan.New, '2a737441-1930-4402-8d77-b2bebba308a3', '48e6b7a6-50f5-4782-a5d4-53bb8f07e226', '0')
            if (-not $usb.Ok) { Write-Warning 'USB-Energiesparen konnte nicht abgeschaltet werden.' }
            $r = Invoke-PowerCfg @('/setactive', $plan.New)
        }
        if ($r.Ok) { Write-Host '[OK] Energieplan "FN-Tweaks" (Höchstleistung) aktiv' -ForegroundColor Green }
        else { Write-Warning "Energieplan nicht geändert: $($r.Text.Trim())" }
    }
    Write-Host "`nFertig. Bitte PC neu starten. Sicherung: $BackupFile"
}

function Invoke-Undo {
    if (-not (Test-Path -LiteralPath $BackupFile)) { Write-Host 'Keine Sicherung gefunden, nichts zu tun.'; return }
    $b = Get-Content -LiteralPath $BackupFile -Raw -Encoding UTF8 | ConvertFrom-Json
    $failed = $false
    foreach ($e in $b.Registry) {
        try {
            if ($e.Existed) { Set-Reg $e.Key $e.Name $e.Value $e.Kind } else { Remove-Reg $e.Key $e.Name }
            Write-Host "[OK] zurückgesetzt: $($e.Name)" -ForegroundColor Green
        } catch { $failed = $true; Write-Warning "$($e.Name): $($_.Exception.Message)" }
    }
    if ($b.Plan) {
        # Nur zurückschalten, wenn unser Plan noch aktiv ist
        if ((Get-ActivePlan) -eq $b.Plan.New) {
            $r = Invoke-PowerCfg @('/setactive', $b.Plan.Old)
            if (-not $r.Ok) { $failed = $true; Write-Warning "Energieplan: $($r.Text.Trim())" }
        }
        if ((Invoke-PowerCfg @('/list')).Text -match $b.Plan.New) {
            $r = Invoke-PowerCfg @('/delete', $b.Plan.New)
            if (-not $r.Ok) { $failed = $true; Write-Warning "Energieplan löschen: $($r.Text.Trim())" }
        }
    }
    if ($failed) { Write-Warning "Nicht alles ging zurück. Sicherung bleibt liegen: $BackupFile"; return }
    Remove-Item -LiteralPath $BackupFile
    Write-Host "`nAlles zurückgesetzt. Bitte PC neu starten."
}

$Guide = @'

== BIOS (Entf oder F2 beim Start) ==
VORHER: alle Seiten mit dem Handy abfotografieren, immer nur EINE Sache ändern.
Mit BitLocker/Geräteverschlüsselung zuerst den Wiederherstellungsschlüssel sichern:
account.microsoft.com/devices/recoverykey

 1. XMP (Intel) / EXPO oder DOCP (AMD): Profil 1
    Bringt am meisten, wenn der RAM bisher zu langsam lief.
 2. Above 4G Decoding + Resizable BAR (SAM): An
    Braucht CSM aus. CSM nur ausschalten, wenn msinfo32 "BIOS-Modus: UEFI"
    zeigt, sonst startet Windows nicht mehr.
 3. Precision Boost Overdrive (nur AMD): Auto oder Enabled, nur mit guter Kühlung
 4. Lüfterkurve der CPU früher hochdrehen, falls sie heiß wird

 ANLASSEN: Secure Boot, TPM 2.0 (PTT/fTPM), IOMMU (VT-d/AMD-Vi).
           Epic verlangt alle drei für Fortnite-Turniere.
 FINGER WEG: Spannungen, CPU-Kerne oder C-States abschalten.
 PC startet nach XMP/EXPO nicht? Ein paar Minuten warten (RAM-Training),
 sonst CMOS-Reset laut Mainboard-Handbuch.
 XMP/EXPO ist Übertakten und kann die Garantie betreffen.

== FORTNITE ==
 Fenstermodus: Vollbild          V-Sync: Aus
 Rendering-Modus: Leistung       3D-Auflösung: 100 %
 Schatten/Effekte/Post: Aus      Meshes: Niedrig
 Sichtweite: Mittel oder Nah     Replays: alle Aus
 NVIDIA Reflex: An + Boost
 Bildratenlimit: mindestens Monitor-Hz, und nur so hoch, wie der PC es hält

== WINDOWS / HARDWARE ==
 Monitor: Einstellungen > System > Bildschirm > Erweiterte Anzeige > höchste Hz
 Monitorkabel in die Grafikkarte, nicht ins Mainboard
 NVIDIA: Energieverwaltung für Fortnite auf "Maximale Leistung bevorzugen"
 AMD: Anti-Lag testen
 Maus: 1000 Hz Polling (4000/8000 Hz kosten CPU-Leistung)
 LAN-Kabel statt WLAN, unnötigen Autostart und Overlays aus
'@

# --- Menü ---
while ($true) {
    Write-Host "`n===== FN-Tweaks =====" -ForegroundColor Cyan
    Write-Host ' 1  PC-Check (ändert nichts)'
    Write-Host ' 2  Tweaks anwenden (sichert vorher alles, schaltet auch Game-Bar-Aufnahme aus)'
    Write-Host ' 3  Rückgängig machen'
    Write-Host ' 4  Anleitung: BIOS, Fortnite, Windows'
    Write-Host ' 0  Beenden'
    $choice = "$(Read-Host 'Auswahl')".Trim()
    if ($choice -eq '0') { break }
    try {
        switch ($choice) {
            '1' { Show-Check }
            '2' { Invoke-Apply }
            '3' { Invoke-Undo }
            '4' { Write-Host $Guide }
            default { Write-Host 'Bitte 0 bis 4 eingeben.' }
        }
    } catch { Write-Warning "Fehler: $($_.Exception.Message)" }
}
