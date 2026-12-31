// Inject a single failed UI Automation read in a separate test executable.
#define fd_run_text original_run_text
#include "../../providers/windows/uia_abi.cpp"
#undef fd_run_text

extern "C" HRESULT fd_run_text(IUIAutomationTextRange* range, BSTR* text) {
    static unsigned calls = 0;
    ++calls;
    WCHAR mode[16]{};
    const DWORD size = GetEnvironmentVariableW(L"FIXTURE_STYLE_ERROR",mode,16);
    if (size > 0 && size < 16) {
        if ((calls == 1 && lstrcmpW(mode,L"early") == 0) ||
            (calls == 2 && lstrcmpW(mode,L"late") == 0)) return UIA_E_TIMEOUT;
        if (calls == 2 && lstrcmpW(mode,L"unavailable") == 0) return UIA_E_ELEMENTNOTAVAILABLE;
    }
    return original_run_text(range,text);
}
