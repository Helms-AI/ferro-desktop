$ErrorActionPreference = "Stop"
# FERRO_BUILT is a folder that ferro-kit build made with --preview, so it also holds the test programs.
if (!$env:FERRO_BUILT) { throw "Set FERRO_BUILT to a preview build" }
# Git for Windows has its own tar, which cannot read a path that starts with a drive letter.
$tar = Join-Path $env:SystemRoot "System32/tar.exe"
New-Item -ItemType Directory -Force plugin/runtime, .build | Out-Null
Copy-Item "$env:FERRO_BUILT/plugin/runtime/ferro-desktop-windows-x86_64.exe" plugin/runtime/
foreach ($name in "negative-cursor", "unavailable-state", "interrupted-styles") {
    Copy-Item "$env:FERRO_BUILT/tests/ferro-desktop-$name.exe" ".build/$name.exe"
}
$env:FERRO_VERSION = (Get-Content "$env:FERRO_BUILT/build.json" -Raw | ConvertFrom-Json).version
$env:DO_NOT_TRACK = "1"
$env:AGENT_DESKTOP_HOME = Join-Path $PWD ".build/agent-home"
New-Item -ItemType Directory -Force .build/pin | Out-Null
$archive = "agent-desktop-v1.3.1-x86_64-pc-windows-msvc.tar.gz"
Invoke-WebRequest "https://github.com/vercel-labs/agent-desktop/releases/download/v1.3.1/$archive" -OutFile ".build/$archive"
if ((Get-FileHash ".build/$archive").Hash -ne "6ee4b1e078f4e78792e79f16e32e4a78b9919464aa3c55629b7e27ed53a08c13") {
    throw "Unexpected agent-desktop binary"
}
& $tar -xzf ".build/$archive" -C .build/pin
if ($LASTEXITCODE) { throw "Could not unpack pin" }
if ($env:GITHUB_ACTIONS -eq 'true' -and $env:RUNNER_ENVIRONMENT -eq 'github-hosted') {
    $cua = "cua-driver-rs-0.87.0-windows-x86_64-binary.zip"
    Invoke-WebRequest "https://github.com/trycua/cua/releases/download/cua-driver-rs-v0.87.0/$cua" -OutFile ".build/$cua"
    if ((Get-FileHash ".build/$cua").Hash -ne "5a0ceb799f8d7660f9479e47ade86c0c8b255886147d075bcec2581b87d63f78") {
        throw "Unexpected Cua Driver binary"
    }
    Expand-Archive -LiteralPath ".build/$cua" -DestinationPath ".build/cua-0.87.0" -Force
}
# Text styles landed after v1.4.1. Keep this test reference separate from the release pin.
$revision = "8b256fa03b012b605d99cb41831a88fcafebfe5f"
$source = Join-Path $PWD ".build/styles-pin"
New-Item -ItemType Directory -Force $source | Out-Null
Invoke-WebRequest "https://codeload.github.com/vercel-labs/agent-desktop/tar.gz/$revision" -OutFile ".build/styles-src.tar.gz"
if ((Get-FileHash ".build/styles-src.tar.gz").Hash -ne "d7f652059f060656b4c47e513fe2656f05bf1d4e7dbafb826d0d3c4ef017ec00") {
    throw "Unexpected text formatting reference source"
}
& $tar -xzf ".build/styles-src.tar.gz" -C $source --strip-components=1
if ($LASTEXITCODE) { throw "Could not unpack the formatting reference" }
Push-Location $source
try {
    $env:CARGO_PROFILE_DEV_DEBUG = "0"
    cargo build --locked -p agent-desktop --bin agent-desktop
    if ($LASTEXITCODE) { throw "Failed to build the Windows formatting reference" }
} finally {
    Pop-Location
}
python -B ci/test_windows.py -v
if ($LASTEXITCODE) { throw "Windows comparison failed" }
