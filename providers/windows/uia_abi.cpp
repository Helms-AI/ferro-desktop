// Typed Windows SDK vtable calls for the Ferro FFI. Output interfaces and
// BSTRs belong to the caller. The provider owns traversal and observation.
#include <windows.h>
#include <UIAutomation.h>

extern "C" {
HRESULT fd_client(IUIAutomation** result) {
    return CoCreateInstance(CLSID_CUIAutomation, nullptr, CLSCTX_INPROC_SERVER, IID_PPV_ARGS(result));
}
HRESULT fd_style_client(IUIAutomation** result) {
    *result = nullptr;
    IUIAutomation2* client = nullptr;
    HRESULT hr = CoCreateInstance(CLSID_CUIAutomation8, nullptr, CLSCTX_INPROC_SERVER, IID_PPV_ARGS(&client));
    if (FAILED(hr)) return hr;
    hr = client->put_ConnectionTimeout(2000);
    if (SUCCEEDED(hr)) hr = client->put_TransactionTimeout(20000);
    if (SUCCEEDED(hr)) hr = client->put_AutoSetFocus(FALSE);
    if (FAILED(hr)) client->Release();
    else *result = client;
    return hr;
}
HRESULT fd_walker(IUIAutomation* client, IUIAutomationTreeWalker** result) {
    return client->get_RawViewWalker(result);
}
BOOL fd_thread_flags(DWORD thread, DWORD* flags) {
    GUITHREADINFO info{};
    info.cbSize = sizeof(info);
    if (!GetGUIThreadInfo(thread, &info)) return FALSE;
    *flags = info.flags;
    return TRUE;
}
HRESULT fd_window_pattern(IUIAutomationElement* element, IUIAutomationWindowPattern** result) {
    return element->GetCurrentPatternAs(UIA_WindowPatternId, IID_PPV_ARGS(result));
}
HRESULT fd_modal(IUIAutomationWindowPattern* pattern, BOOL* value) {
    return pattern->get_CurrentIsModal(value);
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
HRESULT fd_value_pattern(IUIAutomationElement* element, IUIAutomationValuePattern** result) {
    return element->GetCurrentPatternAs(UIA_ValuePatternId, IID_PPV_ARGS(result));
}
HRESULT fd_value(IUIAutomationValuePattern* pattern, BSTR* result) {
    return pattern->get_CurrentValue(result);
}
HRESULT fd_hwnd(IUIAutomationElement* element, UIA_HWND* result) {
    return element->get_CurrentNativeWindowHandle(result);
}
ULONG fd_retain(IUnknown* object) { return object->AddRef(); }
HRESULT fd_set_value(IUIAutomationValuePattern* pattern, BSTR value) {
    return pattern->SetValue(value);
}
HRESULT fd_readonly(IUIAutomationValuePattern* pattern, BOOL* result) {
    return pattern->get_CurrentIsReadOnly(result);
}
ULONG fd_release(IUnknown* object) { return object->Release(); }
}

extern "C" {
HRESULT fd_runtime_id(IUIAutomationElement* element, SAFEARRAY** result) {
    return element->GetRuntimeId(result);
}
HRESULT fd_offscreen(IUIAutomationElement* element, BOOL* result) {
    return element->get_CurrentIsOffscreen(result);
}
BOOL fd_hash(const BYTE* source, DWORD size, BYTE* output, DWORD* capacity) {
    return CryptHashCertificate2(BCRYPT_SHA256_ALGORITHM, 0, nullptr, source, size, output, capacity);
}
LSTATUS fd_session_key(HKEY* result) {
    return RegCreateKeyExW(HKEY_CURRENT_USER, L"Software\\FerroDesktopSessions", 0, nullptr,
                           REG_OPTION_VOLATILE, KEY_QUERY_VALUE | KEY_SET_VALUE, nullptr, result, nullptr);
}
}

extern "C" {
HRESULT fd_focus(IUIAutomationElement* element) { return element->SetFocus(); }
HRESULT fd_current_focus(IUIAutomation* client, IUIAutomationElement** result) {
    return client->GetFocusedElement(result);
}
HRESULT fd_same(IUIAutomation* client, IUIAutomationElement* a, IUIAutomationElement* b, BOOL* result) {
    return client->CompareElements(a, b, result);
}
HRESULT fd_invoke_pattern(IUIAutomationElement* element, IUIAutomationInvokePattern** result) {
    return element->GetCurrentPatternAs(UIA_InvokePatternId, IID_PPV_ARGS(result));
}
HRESULT fd_invoke(IUIAutomationInvokePattern* pattern) { return pattern->Invoke(); }
HRESULT fd_legacy_pattern(IUIAutomationElement* element, IUIAutomationLegacyIAccessiblePattern** result) {
    return element->GetCurrentPatternAs(UIA_LegacyIAccessiblePatternId, IID_PPV_ARGS(result));
}
HRESULT fd_default_name(IUIAutomationLegacyIAccessiblePattern* pattern, BSTR* result) {
    return pattern->get_CurrentDefaultAction(result);
}
HRESULT fd_default_action(IUIAutomationLegacyIAccessiblePattern* pattern) {
    return pattern->DoDefaultAction();
}
HRESULT fd_toggle_pattern(IUIAutomationElement* element, IUIAutomationTogglePattern** result) {
    return element->GetCurrentPatternAs(UIA_TogglePatternId, IID_PPV_ARGS(result));
}
HRESULT fd_toggle(IUIAutomationTogglePattern* pattern) {
    return pattern->Toggle();
}
HRESULT fd_toggle_state(IUIAutomationTogglePattern* pattern, ToggleState* result) {
    return pattern->get_CurrentToggleState(result);
}
HRESULT fd_selection_pattern(IUIAutomationElement* element, IUIAutomationSelectionItemPattern** result) {
    return element->GetCurrentPatternAs(UIA_SelectionItemPatternId, IID_PPV_ARGS(result));
}
HRESULT fd_selected(IUIAutomationSelectionItemPattern* pattern, BOOL* result) {
    return pattern->get_CurrentIsSelected(result);
}
HRESULT fd_expand_pattern(IUIAutomationElement* element, IUIAutomationExpandCollapsePattern** result) {
    return element->GetCurrentPatternAs(UIA_ExpandCollapsePatternId, IID_PPV_ARGS(result));
}
HRESULT fd_expand(IUIAutomationExpandCollapsePattern* pattern) { return pattern->Expand(); }
HRESULT fd_collapse(IUIAutomationExpandCollapsePattern* pattern) { return pattern->Collapse(); }
HRESULT fd_expand_state(IUIAutomationExpandCollapsePattern* pattern, ExpandCollapseState* result) {
    return pattern->get_CurrentExpandCollapseState(result);
}
}

// Adapt the synchronous Win32 callback to a bounded Ferro-owned handle array.
// All monitor observations and ordering remain in the Ferro provider.
struct MonitorBuffer {
    HMONITOR* handles;
    DWORD capacity;
    DWORD count;
};

static BOOL CALLBACK append_monitor(HMONITOR monitor, HDC, LPRECT, LPARAM data) {
    auto& buffer = *reinterpret_cast<MonitorBuffer*>(data);
    if (buffer.count == buffer.capacity) return FALSE;
    buffer.handles[buffer.count++] = monitor;
    return TRUE;
}

extern "C" BOOL fd_monitors(HMONITOR* handles, DWORD capacity, DWORD* count) {
    MonitorBuffer buffer{handles, capacity, 0};
    const BOOL ok = EnumDisplayMonitors(nullptr, nullptr, append_monitor, reinterpret_cast<LPARAM>(&buffer));
    *count = buffer.count;
    return ok;
}

extern "C" {
HRESULT fd_scroll_item(IUIAutomationElement* element, IUIAutomationScrollItemPattern** result) {
    return element->GetCurrentPatternAs(UIA_ScrollItemPatternId, IID_PPV_ARGS(result));
}
HRESULT fd_scroll_into_view(IUIAutomationScrollItemPattern* pattern) {
    return pattern->ScrollIntoView();
}
HRESULT fd_scroll_pattern(IUIAutomationElement* element, IUIAutomationScrollPattern** result) {
    return element->GetCurrentPatternAs(UIA_ScrollPatternId, IID_PPV_ARGS(result));
}
HRESULT fd_parent(IUIAutomationTreeWalker* walker, IUIAutomationElement* child, IUIAutomationElement** parent) {
    return walker->GetParentElement(child, parent);
}
}

extern "C" {
HRESULT fd_element_pid(IUIAutomationElement* element, int* pid) {
    return element->get_CurrentProcessId(pid);
}
BOOL fd_scroll_available(IUIAutomationElement* element) {
    VARIANT value{};
    const HRESULT status = element->GetCurrentPropertyValue(UIA_IsScrollPatternAvailablePropertyId, &value);
    const BOOL available = SUCCEEDED(status) && value.vt == VT_BOOL && value.boolVal == VARIANT_TRUE;
    VariantClear(&value);
    return available;
}
HRESULT fd_scroll_axis(IUIAutomationScrollPattern* pattern, BOOL vertical, BOOL* enabled) {
    return vertical ? pattern->get_CurrentVerticallyScrollable(enabled)
                    : pattern->get_CurrentHorizontallyScrollable(enabled);
}
HRESULT fd_scroll_step(IUIAutomationScrollPattern* pattern, BOOL vertical, BOOL forward) {
    const ScrollAmount step = forward ? ScrollAmount_SmallIncrement : ScrollAmount_SmallDecrement;
    return pattern->Scroll(vertical ? ScrollAmount_NoAmount : step, vertical ? step : ScrollAmount_NoAmount);
}
HRESULT fd_scroll_x(IUIAutomationScrollPattern* pattern, double* percent) {
    return pattern->get_CurrentHorizontalScrollPercent(percent);
}
HRESULT fd_scroll_y(IUIAutomationScrollPattern* pattern, double* percent) {
    return pattern->get_CurrentVerticalScrollPercent(percent);
}
HRESULT fd_view_width(IUIAutomationScrollPattern* pattern, double* percent) {
    return pattern->get_CurrentHorizontalViewSize(percent);
}
HRESULT fd_view_height(IUIAutomationScrollPattern* pattern, double* percent) {
    return pattern->get_CurrentVerticalViewSize(percent);
}
HRESULT fd_set_scroll(IUIAutomationScrollPattern* pattern, double x, double y) {
    return pattern->SetScrollPercent(x, y);
}
}

extern "C" HRESULT fd_framework(IUIAutomationElement* element, BSTR* result) {
    return element->get_CurrentFrameworkId(result);
}

// Preserve UI Automation's character and format units across the FFI.
extern "C" {
HRESULT fd_text_pattern(IUIAutomationElement* element, IUIAutomationTextPattern** result) {
    return element->GetCurrentPatternAs(UIA_TextPatternId, IID_PPV_ARGS(result));
}
HRESULT fd_document(IUIAutomationTextPattern* pattern, IUIAutomationTextRange** result) {
    return pattern->get_DocumentRange(result);
}
HRESULT fd_text_move(IUIAutomationTextRange* range, BOOL end, BOOL format, int count, int* moved) {
    return range->MoveEndpointByUnit(end ? TextPatternRangeEndpoint_End : TextPatternRangeEndpoint_Start,
        format ? TextUnit_Format : TextUnit_Character, count, moved);
}
HRESULT fd_text_align(IUIAutomationTextRange* range, BOOL end, IUIAutomationTextRange* target, BOOL targetEnd) {
    return range->MoveEndpointByRange(end ? TextPatternRangeEndpoint_End : TextPatternRangeEndpoint_Start,
        target, targetEnd ? TextPatternRangeEndpoint_End : TextPatternRangeEndpoint_Start);
}
HRESULT fd_compare_ends(IUIAutomationTextRange* range, IUIAutomationTextRange* other, int* order) {
    return range->CompareEndpoints(TextPatternRangeEndpoint_End, other, TextPatternRangeEndpoint_End, order);
}
HRESULT fd_run_text(IUIAutomationTextRange* range, BSTR* text) {
    return range->GetText(-1, text);
}
// Mixed and unsupported values are COM objects, never scalar attributes.
HRESULT fd_style_integer(IUIAutomationTextRange* range, TEXTATTRIBUTEID id, int* result) {
    VARIANT value{};
    HRESULT hr = range->GetAttributeValue(id, &value);
    if (SUCCEEDED(hr)) {
        if (value.vt == VT_I4) *result = value.lVal;
        else if (value.vt == VT_BOOL) *result = value.boolVal != VARIANT_FALSE;
        else hr = S_FALSE;
    }
    VariantClear(&value);
    return hr;
}
HRESULT fd_style_font(IUIAutomationTextRange* range, BOOL size, BSTR* result) {
    VARIANT value{};
    HRESULT hr = range->GetAttributeValue(size ? UIA_FontSizeAttributeId : UIA_FontNameAttributeId, &value);
    if (SUCCEEDED(hr)) {
        if (size && value.vt == VT_R8) hr = VarBstrFromR8(value.dblVal, LOCALE_INVARIANT, 0, result);
        else if (!size && value.vt == VT_BSTR) {
            *result = value.bstrVal;
            value.vt = VT_EMPTY;
        } else hr = S_FALSE;
    }
    VariantClear(&value);
    return hr;
}
}

extern "C" {
HRESULT fd_font_weight(IUIAutomationTextRange* range, int* value) {
    return fd_style_integer(range, UIA_FontWeightAttributeId, value);
}
HRESULT fd_font_italic(IUIAutomationTextRange* range, int* value) {
    return fd_style_integer(range, UIA_IsItalicAttributeId, value);
}
HRESULT fd_font_underline(IUIAutomationTextRange* range, int* value) {
    return fd_style_integer(range, UIA_UnderlineStyleAttributeId, value);
}
HRESULT fd_font_strike(IUIAutomationTextRange* range, int* value) {
    return fd_style_integer(range, UIA_StrikethroughStyleAttributeId, value);
}
HRESULT fd_font_color(IUIAutomationTextRange* range, int* value) {
    return fd_style_integer(range, UIA_ForegroundColorAttributeId, value);
}
HRESULT fd_text_alignment(IUIAutomationTextRange* range, int* value) {
    return fd_style_integer(range, UIA_HorizontalTextAlignmentAttributeId, value);
}
HRESULT fd_text_bullet(IUIAutomationTextRange* range, int* value) {
    return fd_style_integer(range, UIA_BulletStyleAttributeId, value);
}
}
