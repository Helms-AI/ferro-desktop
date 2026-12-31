$ErrorActionPreference = "Stop"
$locator = Join-Path ${env:ProgramFiles(x86)} "Microsoft Visual Studio/Installer/vswhere.exe"
$vs = & $locator -latest -products '*' -requires Microsoft.VisualStudio.Component.VC.Tools.x86.x64 -property installationPath
if (!$vs) { throw "Visual Studio x64 tools unavailable" }
Import-Module "$vs/Common7/Tools/Microsoft.VisualStudio.DevShell.dll"
Enter-VsDevShell -VsInstallPath $vs -SkipAutomaticLocation -DevCmdArguments '-arch=x64 -host_arch=x64'
New-Item -ItemType Directory -Force plugin/runtime | Out-Null
# Ferro 0.2.0 already declares CloseHandle in the Windows runtime.
# Resolve the provider alias here to avoid a second LLVM declaration.
& cl.exe /nologo /c /W4 /WX /O2 /MT /Fo.build/uia.obj providers/windows/uia_abi.cpp
if ($LASTEXITCODE) { throw "Windows SDK interface compilation failed" }
[string[]]$desktopLink = @(
    '/nologo', '/machine:x64', '/subsystem:console', '/MANIFEST:EMBED'
    '/MANIFESTINPUT:providers/windows/utf8.manifest', '/Brepro', '/alternatename:win_close=CloseHandle', '.build/desktop.obj'
    '.build/uia.obj', 'ole32.lib', 'oleaut32.lib', 'uiautomationcore.lib'
    'uuid.lib', 'libcmt.lib', 'libucrt.lib', 'libvcruntime.lib'
    'kernel32.lib', 'user32.lib', 'shcore.lib', 'dwmapi.lib'
    'winsqlite3.lib', 'advapi32.lib', 'bcrypt.lib', 'crypt32.lib'
)
& link.exe @desktopLink /out:plugin/runtime/ferro-desktop-windows-x86_64.exe
if ($LASTEXITCODE) { throw "Windows link failed" }

# Build the negative-origin fixture separately from the shipped executable.
& cl.exe /nologo /c /W4 /WX /O2 /MT /Fo.build/negative_cursor.obj tests/fixtures/negative_cursor.c
if ($LASTEXITCODE) { throw "Cursor fixture compilation failed" }
& link.exe .build/negative_cursor.obj @desktopLink /out:.build/negative-cursor.exe
if ($LASTEXITCODE) { throw "Cursor fixture link failed" }

# The production executable above contains only the ordinary UIA adapter.
& cl.exe /nologo /c /W4 /WX /O2 /MT /Fo.build/unavailable.obj tests/fixtures/UnavailableState.cpp
if ($LASTEXITCODE) { throw "Unavailable-state fixture compilation failed" }
[string[]]$unavailableLink = $desktopLink -replace '^\.build/uia\.obj$', '.build/unavailable.obj'
& link.exe @unavailableLink /out:.build/unavailable-state.exe
if ($LASTEXITCODE) { throw "Unavailable-state fixture link failed" }

# Keep formatting failures outside the plugin runtime.
& cl.exe /nologo /c /W4 /WX /O2 /MT /Fo.build/interrupted.obj tests/fixtures/InterruptedStyles.cpp
if ($LASTEXITCODE) { throw "Style fixture compilation failed" }
[string[]]$styleLink = $desktopLink -replace '^\.build/uia\.obj$', '.build/interrupted.obj'
& link.exe @styleLink /out:.build/interrupted-styles.exe
if ($LASTEXITCODE) { throw "Style fixture link failed" }
