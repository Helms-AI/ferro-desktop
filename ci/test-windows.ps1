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
if ($env:GITHUB_ACTIONS -eq 'true' -and $env:RUNNER_ENVIRONMENT -eq 'github-hosted') {
    $cua = "cua-driver-rs-0.87.0-windows-x86_64-binary.zip"
    Invoke-WebRequest "https://github.com/trycua/cua/releases/download/cua-driver-rs-v0.87.0/$cua" -OutFile ".build/$cua"
    if ((Get-FileHash ".build/$cua").Hash -ne "5a0ceb799f8d7660f9479e47ade86c0c8b255886147d075bcec2581b87d63f78") {
        throw "Unexpected Cua Driver binary"
    }
    Expand-Archive -LiteralPath ".build/$cua" -DestinationPath ".build/cua-0.87.0" -Force
}
# The original comparison pin predates text-styles. Isolate the additional reference.
$styles = "agent-desktop-v1.4.1-x86_64-pc-windows-msvc.tar.gz"
New-Item -ItemType Directory -Force .build/styles-pin | Out-Null
Invoke-WebRequest "https://github.com/vercel-labs/agent-desktop/releases/download/v1.4.1/$styles" -OutFile ".build/$styles"
if ((Get-FileHash ".build/$styles").Hash -ne "6eedf935ad62b73bd8fe2ce029d870694455f9a0b26bc5a548d4e0eebf8a0f7d") {
    throw "Unexpected text formatting reference"
}
tar -xzf ".build/$styles" -C .build/styles-pin
if ($LASTEXITCODE) { throw "Could not unpack the text formatting reference" }
python -B ci/test_windows.py -v
if ($LASTEXITCODE) { throw "Windows comparison failed" }
