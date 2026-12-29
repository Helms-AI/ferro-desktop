#include <ApplicationServices/ApplicationServices.h>

// Exercise the unpositioned container case without changing the actual window.
AXError fixtureShapeRead(AXUIElementRef node, CFStringRef attribute, CFTypeRef *out) {
    if (CFEqual(attribute, CFSTR("AXPosition")) || CFEqual(attribute, CFSTR("AXSize"))) {
        CFTypeRef role = NULL;
        if (AXUIElementCopyAttributeValue(node, CFSTR("AXRole"), &role) == kAXErrorSuccess && role) {
            Boolean group = CFEqual(role, CFSTR("AXGroup"));
            CFRelease(role);
            if (group) return kAXErrorNoValue;
        }
    }
    return AXUIElementCopyAttributeValue(node, attribute, out);
}
