// Separate fixture binary. Preserve real UIA resolution while the
// enabled-state getter simulates a disconnected automation element.
#define fd_enabled fixture_original_enabled
#include "../../providers/windows/uia_abi.cpp"
#undef fd_enabled

extern "C" HRESULT fd_enabled(IUIAutomationElement*, BOOL* output) {
    *output = FALSE;
    return UIA_E_ELEMENTNOTAVAILABLE;
}
