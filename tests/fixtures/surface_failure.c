#include <ApplicationServices/ApplicationServices.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

/* Fail only the targeted read, after the menu record has been collected. */
AXError fixtureSurfaceRead(AXUIElementRef node, CFStringRef attribute, CFTypeRef *out) {
    static int reads;
    if (CFEqual(attribute,CFSTR("AXFocusedWindow"))) {
        const char *mode=getenv("FIXTURE_FAILURE");
        reads++;
        fprintf(stderr,"attempt %d\n",reads);
        if (!strcmp(mode,"always") || (!strcmp(mode,"initial") && reads==1)
            || (!strcmp(mode,"later") && reads==2)) {
            *out=CFRetain(kCFBooleanTrue);
            return kAXErrorSuccess;
        }
        if (!strcmp(mode,"disabled")) return kAXErrorAPIDisabled;
        if (!strcmp(mode,"invalid") || (!strcmp(mode,"once") && reads==1))
            return kAXErrorInvalidUIElement;
        if (!strcmp(mode,"busy") && reads==1) return kAXErrorCannotComplete;
    }
    return AXUIElementCopyAttributeValue(node,attribute,out);
}
