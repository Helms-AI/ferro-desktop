#include <ApplicationServices/ApplicationServices.h>
#include <stdlib.h>

static CGPoint delivered;
void fixtureCGEventPost(CGEventTapLocation tap, CGEventRef event) {
    if (tap != kCGHIDEventTap || CGEventGetType(event) != kCGEventMouseMoved) abort();
    delivered = CGEventGetLocation(event);
}
CGPoint fixtureCGEventGetLocation(CGEventRef event) { return delivered; }
bool fixtureCGEventSourceButtonState(CGEventSourceStateID state, CGMouseButton button) { return false; }
