#include <ApplicationServices/ApplicationServices.h>
#include <stdio.h>
#include <time.h>
#include <stdlib.h>
#include <string.h>

// Count provider calls without recording UI contents.
AXError fixtureScalar(AXUIElementRef node, CFStringRef key, CFTypeRef *result) {
    fputs("scalar\n", stderr);
    if (CFEqual(key, kAXFocusedAttribute)) fputs("focused\n", stderr);
    if (CFEqual(key, kAXExpandedAttribute)) fputs("expanded\n", stderr);
    return AXUIElementCopyAttributeValue(node, key, result);
}

AXError fixtureBatch(AXUIElementRef node, CFArrayRef keys, AXCopyMultipleAttributeOptions options,
                     CFArrayRef *result) {
    fputs("batch\n", stderr);
    for (CFIndex i = 0; i < CFArrayGetCount(keys); ++i) {
        if (CFEqual(CFArrayGetValueAtIndex(keys, i), kAXValueAttribute)) {
            fputs("unguarded value\n", stderr);
        }
    }
    const char *mode = getenv("FIXTURE_READS");
    static int delayed = 0;
    if (mode && strcmp(mode, "slow") == 0 && !delayed) {
        delayed = 1;
        struct timespec pause = {2, 200000000};
        nanosleep(&pause, NULL);
    }
    if (mode && strcmp(mode, "scalar") == 0) return kAXErrorNotImplemented;
    if (mode && strcmp(mode, "short") == 0) {
        *result = CFArrayCreate(NULL, NULL, 0, &kCFTypeArrayCallBacks);
        return kAXErrorSuccess;
    }
    return AXUIElementCopyMultipleAttributeValues(node, keys, options, result);
}
