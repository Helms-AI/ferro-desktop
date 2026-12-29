// Typed Windows SDK vtable calls for the Ferro FFI. Output interfaces and
// BSTRs belong to the caller. The provider owns traversal and observation.
#include <windows.h>
#include <UIAutomation.h>

extern "C" {
HRESULT fd_client(IUIAutomation** result) {
    return CoCreateInstance(CLSID_CUIAutomation, nullptr, CLSCTX_INPROC_SERVER, IID_PPV_ARGS(result));
}
HRESULT fd_walker(IUIAutomation* client, IUIAutomationTreeWalker** result) {
    return client->get_ControlViewWalker(result);
}
HRESULT fd_root(IUIAutomation* client, HWND window, IUIAutomationElement** result) {
    return client->ElementFromHandle(window, result);
}
HRESULT fd_child(IUIAutomationTreeWalker* walker, IUIAutomationElement* parent, IUIAutomationElement** result) {
    return walker->GetFirstChildElement(parent, result);
}
HRESULT fd_next(IUIAutomationTreeWalker* walker, IUIAutomationElement* current, IUIAutomationElement** result) {
    return walker->GetNextSiblingElement(current, result);
}
HRESULT fd_role(IUIAutomationElement* element, CONTROLTYPEID* result) {
    return element->get_CurrentControlType(result);
}
HRESULT fd_password(IUIAutomationElement* element, BOOL* result) {
    return element->get_CurrentIsPassword(result);
}
HRESULT fd_enabled(IUIAutomationElement* element, BOOL* result) {
    return element->get_CurrentIsEnabled(result);
}
HRESULT fd_focused(IUIAutomationElement* element, BOOL* result) {
    return element->get_CurrentHasKeyboardFocus(result);
}
HRESULT fd_name(IUIAutomationElement* element, BSTR* result) {
    return element->get_CurrentName(result);
}
HRESULT fd_description(IUIAutomationElement* element, BSTR* result) {
    return element->get_CurrentHelpText(result);
}
HRESULT fd_native(IUIAutomationElement* element, BSTR* result) {
    return element->get_CurrentAutomationId(result);
}
HRESULT fd_kind(IUIAutomationElement* element, BSTR* result) {
    return element->get_CurrentLocalizedControlType(result);
}
HRESULT fd_rect(IUIAutomationElement* element, RECT* result) {
    return element->get_CurrentBoundingRectangle(result);
}
HRESULT fd_pattern(IUIAutomationElement* element, PATTERNID pattern, IUnknown** result) {
    return element->GetCurrentPattern(pattern, result);
}
HRESULT fd_value_pattern(IUIAutomationElement* element, IUIAutomationValuePattern** result) {
    return element->GetCurrentPatternAs(UIA_ValuePatternId, IID_PPV_ARGS(result));
}
HRESULT fd_value(IUIAutomationValuePattern* pattern, BSTR* result) {
    return pattern->get_CurrentValue(result);
}
ULONG fd_release(IUnknown* object) { return object->Release(); }
}
