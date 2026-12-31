param(
    [string]$Version = "0.1.13",
    [string]$PythonPath = "",
    [switch]$SkipInstaller,
    [switch]$Sign,
    [string]$SignToolPath = "",
    [string]$TimestampUrl = "http://timestamp.digicert.com",
    [string]$CertThumbprint = "",
    [string]$CertSubject = "",
    [switch]$SkipSignatureVerify
)

$ErrorActionPreference = "Stop"

$ProjectRoot = Split-Path -Parent $PSScriptRoot
Set-Location $ProjectRoot

$VenvDir = Join-Path $ProjectRoot ".venv-build"
$PythonExe = Join-Path $VenvDir "Scripts\python.exe"
$PipExe = Join-Path $VenvDir "Scripts\pip.exe"
$IsccUser = Join-Path $env:LOCALAPPDATA "Programs\Inno Setup 6\ISCC.exe"
$IsccDefault = "C:\Program Files (x86)\Inno Setup 6\ISCC.exe"
$IsccAlt = "C:\Program Files\Inno Setup 6\ISCC.exe"

Write-Host "==> Project root: $ProjectRoot"
Write-Host "==> Version: $Version"

function Resolve-SignToolPath {
    param(
        [string]$UserPath
    )

    if ($UserPath -and -not [string]::IsNullOrWhiteSpace($UserPath)) {
        if (Test-Path $UserPath) {
            return $UserPath
        }
        throw "SignTool not found at provided path: $UserPath"
    }

    $candidates = @()
    $kitsRoot = "C:\Program Files (x86)\Windows Kits\10\bin"
    if (Test-Path $kitsRoot) {
        $candidates += Get-ChildItem $kitsRoot -Recurse -Filter signtool.exe -ErrorAction SilentlyContinue |
            Where-Object { $_.FullName -match "\\x64\\signtool\.exe$" } |
            Sort-Object FullName -Descending |
            Select-Object -ExpandProperty FullName
    }

    if ($candidates.Count -gt 0) {
        return $candidates[0]
    }

    $cmd = Get-Command signtool.exe -ErrorAction SilentlyContinue
    if ($cmd -and $cmd.Source) {
        return $cmd.Source
    }

    throw "signtool.exe not found. Install Windows SDK Signing Tools or provide -SignToolPath."
}

if (!(Test-Path $PythonExe)) {
    Write-Host "==> Creating build virtualenv"
    $FallbackPython = Join-Path $env:LOCALAPPDATA "Programs\Python\Python313\python.exe"
    $ProjectPython = Join-Path $ProjectRoot ".venv\Scripts\python.exe"
    if ($PythonPath -and -not [string]::IsNullOrWhiteSpace($PythonPath)) {
        if (-not (Test-Path $PythonPath)) {
            throw "Python not found at provided path: $PythonPath"
        }
        & $PythonPath -m venv $VenvDir
    } elseif (Get-Command py -ErrorAction SilentlyContinue) {
        py -3 -m venv $VenvDir
    } elseif (Test-Path $FallbackPython) {
        & $FallbackPython -m venv $VenvDir
    } elseif (Get-Command python -ErrorAction SilentlyContinue) {
        python -m venv $VenvDir
    } elseif (Get-Command python3 -ErrorAction SilentlyContinue) {
        python3 -m venv $VenvDir
    } elseif (Test-Path $ProjectPython) {
        & $ProjectPython -m venv $VenvDir
    } else {
        throw "Python launcher not found. Install Python, add it to PATH, or pass -PythonPath."
    }
}

Write-Host "==> Installing build dependencies"
if (-not (Test-Path $PipExe)) {
    Write-Host "==> Repairing pip in build virtualenv"
    & $PythonExe -m ensurepip --upgrade
    if ($LASTEXITCODE -ne 0) {
        throw "Failed to install pip in $VenvDir"
    }
}
& $PythonExe -m pip install --upgrade pip
& $PythonExe -m pip install -r requirements-build.txt

Write-Host "==> Cleaning old build outputs"
if (Test-Path ".\build") { Remove-Item ".\build" -Recurse -Force }
if (Test-Path ".\dist") { Remove-Item ".\dist" -Recurse -Force }
if (Test-Path ".\release") { Remove-Item ".\release" -Recurse -Force }

Write-Host "==> Generating Windows icon"
& $PythonExe .\scripts\generate-icon.py

Write-Host "==> Building executable bundle (PyInstaller)"
& $PythonExe -m PyInstaller --noconfirm --clean ".\vovoci.spec"

$DistAppExe = Join-Path $ProjectRoot "dist\VOVOCI\VOVOCI.exe"
if (!(Test-Path $DistAppExe)) {
    throw "Build failed: $DistAppExe not found."
}

Write-Host "==> Checking that the packaged app can start its HTTPS and speech parts"
$SelfTest = Start-Process -FilePath $DistAppExe -ArgumentList "--self-test" -Wait -PassThru
if ($SelfTest.ExitCode -ne 0) {
    throw "The packaged app failed its self-test. Build with a standard Python from python.org."
}

if ($SkipInstaller) {
    Write-Host "==> SkipInstaller set. EXE bundle ready at dist\VOVOCI"
    exit 0
}

$Iscc = $null
if (Test-Path $IsccUser) {
    $Iscc = $IsccUser
} elseif (Test-Path $IsccDefault) {
    $Iscc = $IsccDefault
} elseif (Test-Path $IsccAlt) {
    $Iscc = $IsccAlt
} else {
    throw "Inno Setup compiler (ISCC.exe) not found. Install Inno Setup 6 first."
}

Write-Host "==> Building installer (Inno Setup)"
& $Iscc "/DMyAppVersion=$Version" ".\installer\vovoci.iss"

if ($Sign) {
    $InstallerPath = Join-Path $ProjectRoot ("release\VOVOCI-Setup-{0}.exe" -f $Version)
    if (!(Test-Path $InstallerPath)) {
        throw "Installer not found for signing: $InstallerPath"
    }

    $ResolvedSignTool = Resolve-SignToolPath -UserPath $SignToolPath
    Write-Host "==> Signing installer with: $ResolvedSignTool"

    $signArgs = @("sign", "/fd", "SHA256", "/td", "SHA256", "/tr", $TimestampUrl)
    if ($CertThumbprint -and -not [string]::IsNullOrWhiteSpace($CertThumbprint)) {
        $signArgs += @("/sha1", $CertThumbprint)
    } elseif ($CertSubject -and -not [string]::IsNullOrWhiteSpace($CertSubject)) {
        $signArgs += @("/n", $CertSubject)
    } else {
        $signArgs += "/a"
    }
    $signArgs += $InstallerPath

    & $ResolvedSignTool @signArgs
    if ($LASTEXITCODE -ne 0) {
        throw "signtool sign failed with exit code $LASTEXITCODE"
    }

    if (-not $SkipSignatureVerify) {
        Write-Host "==> Verifying signature"
        & $ResolvedSignTool verify /pa /v $InstallerPath
        if ($LASTEXITCODE -ne 0) {
            throw "signtool verify failed with exit code $LASTEXITCODE"
        }
    }
}

Write-Host "==> Done. Installer output folder: .\release"
