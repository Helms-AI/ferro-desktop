$ErrorActionPreference = "Stop"
$locator = Join-Path ${env:ProgramFiles(x86)} "Microsoft Visual Studio/Installer/vswhere.exe"
$vs = & $locator -latest -products '*' -requires Microsoft.VisualStudio.Component.VC.Tools.x86.x64 -property installationPath
if (!$vs) { throw "Visual Studio x64 tools unavailable" }
Import-Module "$vs/Common7/Tools/Microsoft.VisualStudio.DevShell.dll"
Enter-VsDevShell -VsInstallPath $vs -SkipAutomaticLocation -DevCmdArguments '-arch=x64 -host_arch=x64'
New-Item -ItemType Directory -Force plugin/runtime | Out-Null
# Ferro 0.2.0 already declares CloseHandle in the Windows runtime.
# Resolve the provider alias here to avoid a second LLVM declaration.
& link.exe /nologo /machine:x64 /subsystem:console /Brepro /alternatename:win_close=CloseHandle /out:plugin/runtime/ferro-desktop-windows-x86_64.exe .build/desktop.obj libcmt.lib libucrt.lib libvcruntime.lib kernel32.lib user32.lib dwmapi.lib
if ($LASTEXITCODE) { throw "Windows link failed" }
