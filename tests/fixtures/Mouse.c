#include <ApplicationServices/ApplicationServices.h>
#include <stdlib.h>

#include <stdio.h>
static CGPoint delivered = {100, 80};
static int posted;
void fixtureCGEventPost(CGEventTapLocation tap, CGEventRef event) {
    if (tap != kCGHIDEventTap || CGEventGetType(event) != kCGEventMouseMoved) abort();
    delivered = CGEventGetLocation(event);
    posted++;
    if (getenv("TRACE_POINTER")) fprintf(stderr,"move %.3f %.3f\n",delivered.x,delivered.y);
    if (getenv("INTERRUPT_POINTER") && posted==6) delivered = CGPointMake(75,65);
}
CGPoint fixtureCGEventGetLocation(CGEventRef event) { return delivered; }
bool fixtureCGEventSourceButtonState(CGEventSourceStateID state, CGMouseButton button) { return false; }
