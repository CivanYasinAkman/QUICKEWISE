# QUAKEWISE: iki ayrı Windows uygulaması (.exe) üretir.  Depo kökünden çalıştırın:
#   powershell -ExecutionPolicy Bypass -File tools\build_exe.ps1
# Gereken: Python 3.11 + PySide6 + pyinstaller  (aşağıda otomatik kurulur)
$ErrorActionPreference = "Stop"
$py = "C:\Users\yasin\AppData\Local\Programs\Python\Python311\python.exe"
if (-not (Test-Path $py)) { $py = "python" }
$root = Split-Path -Parent $PSScriptRoot
Set-Location $root

& $py -m pip install --quiet PySide6 pyinstaller
if ($LASTEXITCODE -ne 0) { throw "Paket kurulumu basarisiz" }

$common = @("--noconfirm", "--clean", "--onefile", "--windowed", "--paths", ".")

# Operatör: senaryo ve sensör verisi pakete gömülür.
& $py -m PyInstaller @common --name "QUAKEWISE-Operator" `
    --add-data "data\scenario;data\scenario" --add-data "data\sensor;data\sensor" `
    src\app\operator_main.py
if ($LASTEXITCODE -ne 0) { throw "Operator derlemesi basarisiz" }

# Vatandaş: veri gömülmez; her şeyi operatörden alır.
& $py -m PyInstaller @common --name "QUAKEWISE-Vatandas" src\app\citizen_main.py
if ($LASTEXITCODE -ne 0) { throw "Vatandas derlemesi basarisiz" }

Write-Host ""
Write-Host "Hazir:"
Get-ChildItem dist\*.exe | ForEach-Object { Write-Host ("  " + $_.FullName + "  (" + [math]::Round($_.Length/1MB) + " MB)") }
