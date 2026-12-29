$ErrorActionPreference = "Stop"
$env:DO_NOT_TRACK = "1"
$env:AGENT_DESKTOP_HOME = Join-Path $PWD ".build/agent-home"
New-Item -ItemType Directory -Force .build/pin | Out-Null
$archive = "agent-desktop-v1.3.1-x86_64-pc-windows-msvc.tar.gz"
Invoke-WebRequest "https://github.com/vercel-labs/agent-desktop/releases/download/v1.3.1/$archive" -OutFile ".build/$archive"
if ((Get-FileHash ".build/$archive").Hash -ne "6ee4b1e078f4e78792e79f16e32e4a78b9919464aa3c55629b7e27ed53a08c13") {
    throw "Unexpected agent-desktop binary"
}
tar -xzf ".build/$archive" -C .build/pin
if ($LASTEXITCODE) { throw "Could not unpack pin" }
python -B ci/test_windows.py -v
if ($LASTEXITCODE) { throw "Windows comparison failed" }
