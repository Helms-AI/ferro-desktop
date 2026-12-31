#include <ApplicationServices/ApplicationServices.h>
#include <stdio.h>
#include <time.h>
#include <stdlib.h>
#include <string.h>

static AXUIElementRef focusTarget;
static unsigned parentReads;
// Only the synthetic child chain represents delegated focus. The indicator
// also walks real AX parents after verification to find the visible area.
static int resolvingDelegate;
static int wrote = 0;
static int choiceReady = 0;
static int bound = 0;
static unsigned enabledReads;
static uint64_t editStart;
static int waitExpired;
static int waitFallback;
static void finishLate(void) {
    struct timespec delay = {2, 200000000};
    nanosleep(&delay, NULL);
    fputs("late response\n",stderr);
    waitExpired = 1;
}

static void delayDisclosure(void) {
    struct timespec delay = {0, 650000000};
    nanosleep(&delay, NULL);
}

AXError fixtureAction(AXUIElementRef node, CFStringRef action) {
    if (CFEqual(action,kAXPressAction)) fputs("press attempt\n",stderr);
    const char *mode = getenv("FIXTURE_READS");
    if (mode && !strncmp(mode,"disclosure-",11)) {
        if (!strcmp(mode,"disclosure-uncertain")) return kAXErrorCannotComplete;
        if (!strcmp(mode,"disclosure-delivery")) delayDisclosure();
        return kAXErrorSuccess;
    }
    return AXUIElementPerformAction(node,action);
}

AXError fixtureSet(AXUIElementRef node, CFStringRef key, CFTypeRef value) {
    const char *mode = getenv("FIXTURE_READS");
    if (mode && !strncmp(mode,"focus-",6) && CFEqual(key,kAXFocusedAttribute)) {
        fputs("focus attempt\n",stderr);
        focusTarget = node;
        if (!strcmp(mode,"focus-invalid")) return kAXErrorInvalidUIElement;
        return !strcmp(mode,"focus-uncertain") ? kAXErrorFailure : kAXErrorSuccess;
    }
    if (mode && !strncmp(mode,"edit-",5) && CFEqual(key,kAXValueAttribute)) {
        fputs("edit attempt\n",stderr);
        editStart = clock_gettime_nsec_np(CLOCK_MONOTONIC);
    }
    if (mode && strcmp(mode, "write") == 0 && CFEqual(key, kAXValueAttribute)) {
        fputs("write attempt\n", stderr);
        wrote = 1;
        return kAXErrorSuccess;
    }
    return AXUIElementSetAttributeValue(node, key, value);
}

AXError fixtureAttributed(AXUIElementRef node, CFStringRef key, CFTypeRef param, CFTypeRef *result) {
    const char *mode = getenv("FIXTURE_READS");
    if (!mode || strncmp(mode,"style-",6) || !CFEqual(key,CFSTR("AXAttributedStringForRange"))) {
        return AXUIElementCopyParameterizedAttributeValue(node,key,param,result);
    }
    CFRange range = CFRangeMake(0,0);
    if (!AXValueGetValue((AXValueRef)param,kAXValueCFRangeType,&range)) return kAXErrorIllegalArgument;
    fprintf(stderr,"range %ld %ld\n",range.location,range.length);
    if (!strcmp(mode,"style-unsupported")) return kAXErrorParameterizedAttributeUnsupported;
    if (!strcmp(mode,"style-denied")) return kAXErrorAPIDisabled;
    if (!strcmp(mode,"style-stale")) return kAXErrorInvalidUIElement;
    if (!strcmp(mode,"style-timeout")) return kAXErrorCannotComplete;
    if (!strcmp(mode,"style-wrong")) {
        *result = CFRetain(CFSTR("fixture-only-sentinel"));
        return kAXErrorSuccess;
    }
    CFStringRef value = !strcmp(mode,"style-long") ? CFSTR("fixture-only-sentinel") : CFSTR("abc");
    *result = CFAttributedStringCreate(NULL,value,NULL);
    return kAXErrorSuccess;
}

// Count provider calls without recording UI contents.
AXError fixtureScalar(AXUIElementRef node, CFStringRef key, CFTypeRef *result) {
    const char *disclosure = getenv("FIXTURE_READS");
    if (disclosure && !strcmp(disclosure,"url-window-late") && CFEqual(key,kAXWindowAttribute)) {
        AXError status = AXUIElementCopyAttributeValue(node,key,result);
        finishLate();
        return status;
    }
    if (disclosure && !strcmp(disclosure,"disclosure-enabled") &&
        CFEqual(key,kAXEnabledAttribute) && enabledReads++ == 0) {
        fputs("slow enablement\n", stderr);
        delayDisclosure();
    }
    if (waitExpired) {
        fputs("read after expiry\n", stderr);
        return kAXErrorCannotComplete;
    }
    const char *mode = getenv("FIXTURE_READS");
    if (waitFallback && CFEqual(key,kAXSubroleAttribute)) {
        finishLate();
        return kAXErrorCannotComplete;
    }
    if (mode && !strncmp(mode,"style-",6) && CFEqual(key,CFSTR("AXNumberOfCharacters"))) {
        if (!strcmp(mode,"style-count-denied")) return kAXErrorAPIDisabled;
        if (!strcmp(mode,"style-count-missing")) return kAXErrorNoValue;
        int count = !strcmp(mode,"style-empty") ? 0 : 7;
        *result = CFNumberCreate(NULL,kCFNumberIntType,&count);
        return kAXErrorSuccess;
    }
    if (CFEqual(key,CFSTR("AXURL"))) fputs("read destination\n",stderr);
    if (mode && !strncmp(mode,"url-",4) && CFEqual(key,CFSTR("AXURL"))) {
        if (!strcmp(mode,"url-late") || !strcmp(mode,"url-denied-late")) {
            struct timespec delay = {1, 100000000};
            nanosleep(&delay,NULL);
            if (!strcmp(mode,"url-denied-late")) return kAXErrorAPIDisabled;
            *result = CFRetain(CFSTR("fixture-only-sentinel"));
            return kAXErrorSuccess;
        }
        if (!strcmp(mode,"url-null")) {
            *result = NULL;
            return kAXErrorSuccess;
        }
        if (!strcmp(mode,"url-nul")) {
            const UniChar units[] = {'a',0,'b'};
            *result = CFStringCreateWithCharacters(NULL,units,3);
            return kAXErrorSuccess;
        }
        if (!strcmp(mode,"url-boundary")) {
            CFMutableStringRef text = CFStringCreateMutable(NULL,0);
            CFStringPad(text,CFSTR("Δ"),32768,0);
            *result = text;
            return kAXErrorSuccess;
        }
        if (!strcmp(mode,"url-unsupported")) return kAXErrorAttributeUnsupported;
        if (!strcmp(mode,"url-missing")) return kAXErrorNoValue;
        if (!strcmp(mode,"url-denied")) return kAXErrorAPIDisabled;
        if (!strcmp(mode,"url-stale")) return kAXErrorInvalidUIElement;
        if (!strcmp(mode,"url-timeout")) return kAXErrorCannotComplete;
        if (!strcmp(mode,"url-type")) *result = CFRetain(kCFBooleanTrue);
        else if (!strcmp(mode,"url-empty")) *result = CFRetain(CFSTR(""));
        else if (!strcmp(mode,"url-relative")) {
            CFURLRef base = CFURLCreateWithString(NULL,CFSTR("fixture://catalog/"),NULL);
            *result = CFURLCreateWithString(NULL,CFSTR("new"),base);
            CFRelease(base);
        } else if (!strcmp(mode,"url-large")) {
            CFMutableStringRef text = CFStringCreateMutable(NULL,0);
            CFStringAppend(text,CFSTR("fixture-only-sentinel"));
            CFStringPad(text,CFSTR("Δ"),33000,0);
            *result = text;
        } else *result = CFRetain(CFSTR("fixture://catalog/Δ?q=\"new\""));
        return kAXErrorSuccess;
    }
    if (mode && !strncmp(mode,"focus-",6) && !focusTarget) {
        if (CFEqual(key,kAXWindowAttribute)) bound = 1;
        if (bound && CFEqual(key,kAXSubroleAttribute)) {
            fputs("scalar identity\n",stderr);
            if (!strcmp(mode,"focus-delayed")) {
                struct timespec delay = {0, 200000000};
                nanosleep(&delay,NULL);
            }
        }
    }
    if (bound && mode && !strcmp(mode,"focus-feedback") && CFEqual(key,kAXPositionAttribute)) {
        fputs("feedback geometry\n",stderr);
        if (!focusTarget) {
            struct timespec delay = {0, 600000000};
            nanosleep(&delay,NULL);
        }
    }
    if (focusTarget && mode) {
        if (CFEqual(key,kAXFocusedAttribute)) {
            *result = CFRetain(kCFBooleanFalse);
            return kAXErrorSuccess;
        }
        if (CFEqual(key,kAXFocusedUIElementAttribute)) {
            fputs("focus witness\n",stderr);
            if (!strcmp(mode,"focus-late")) {
                struct timespec delay = {0, 650000000};
                nanosleep(&delay,NULL);
            }
            parentReads = 0;
            resolvingDelegate = 1;
            *result = !strcmp(mode,"focus-invalid") ? CFRetain(focusTarget) : AXUIElementCreateSystemWide();
            return kAXErrorSuccess;
        }
        if (resolvingDelegate && CFEqual(key,kAXParentAttribute)) {
            fputs("focus parent\n",stderr);
            ++parentReads;
            if (!strcmp(mode,"focus-missing")) return kAXErrorNoValue;
            unsigned depth = !strcmp(mode,"focus-grandchild") ? 2 : !strcmp(mode,"focus-deep") ? 3 : 1;
            if (parentReads == depth) resolvingDelegate = 0;
            *result = parentReads == depth ? CFRetain(focusTarget) : AXUIElementCreateSystemWide();
            return kAXErrorSuccess;
        }
    }
    if (mode && !strncmp(mode,"edit-",5)) {
        if (CFEqual(key,kAXWindowAttribute)) {
            bound = 1;
            if (enabledReads && !strcmp(mode,"edit-moved")) {
                fputs("changed window\n",stderr);
                *result = CFRetain(node);
                return kAXErrorSuccess;
            }
        }
        if (editStart && !strcmp(mode,"edit-late") && CFEqual(key,kAXValueAttribute)) {
            fputs("edit readback\n",stderr);
            if (clock_gettime_nsec_np(CLOCK_MONOTONIC) - editStart < 320000000ULL) {
                *result = CFRetain(CFSTR(""));
                return kAXErrorSuccess;
            }
        }
        if (bound && CFEqual(key,kAXEnabledAttribute) && enabledReads < 2 && strcmp(mode,"edit-late")) {
            ++enabledReads;
            fputs("edit enabled\n",stderr);
            if (!strcmp(mode,"edit-invalid")) return kAXErrorInvalidUIElement;
            if (enabledReads == 1 || !strcmp(mode,"edit-busy")) return kAXErrorCannotComplete;
        }
    }
    if (CFEqual(key,kAXEnabledAttribute)) choiceReady = 1;
    if (choiceReady && mode && strncmp(mode, "choice-", 7) == 0 && CFEqual(key,kAXValueAttribute)) {
        static unsigned reads = 0;
        ++reads;
        fputs("choice read\n",stderr);
        if (strcmp(mode,"choice-invalid") == 0) return kAXErrorInvalidUIElement;
        if (strcmp(mode,"choice-busy") == 0 || reads == 1) return kAXErrorCannotComplete;
    }
    if (mode && strncmp(mode, "parent-", 7) == 0 && CFEqual(key, kAXWindowAttribute)) {
        static unsigned attempts = 0;
        ++attempts;
        fputs("parent read\n", stderr);
        if (strcmp(mode, "parent-invalid") == 0) return kAXErrorInvalidUIElement;
        if (strcmp(mode, "parent-busy") == 0 || attempts == 1) return kAXErrorCannotComplete;
        if (strcmp(mode, "parent-changed") == 0) {
            *result = CFRetain(node);
            return kAXErrorSuccess;
        }
    }
    if (wrote && CFEqual(key, kAXValueAttribute)) {
        fputs("verification\n", stderr);
        struct timespec delay = {0, 220000000};
        nanosleep(&delay, NULL);
        *result = CFRetain(CFSTR(""));
        return kAXErrorSuccess;
    }
    if (CFEqual(key,CFSTR("AXDOMIdentifier"))) fputs("individual identifier\n",stderr);
    if (CFEqual(key,kAXEnabledAttribute) || CFEqual(key,kAXSelectedAttribute) ||
        CFEqual(key,kAXPositionAttribute) || CFEqual(key,kAXSizeAttribute))
        fputs("individual metadata\n",stderr);
    fputs("scalar\n", stderr);
    if (CFEqual(key, kAXFocusedAttribute)) fputs("focused\n", stderr);
    if (CFEqual(key, kAXExpandedAttribute)) fputs("expanded\n", stderr);
    return AXUIElementCopyAttributeValue(node, key, result);
}

AXError fixtureBatch(AXUIElementRef node, CFArrayRef keys, AXCopyMultipleAttributeOptions options,
                     CFArrayRef *result) {
    if (waitExpired) fputs("read after expiry\n", stderr);
    fputs("batch\n", stderr);
    for (CFIndex i = 0; i < CFArrayGetCount(keys); ++i) {
        if (CFEqual(CFArrayGetValueAtIndex(keys, i), kAXValueAttribute)) {
            fputs("unguarded value\n", stderr);
        }
    }
    const char *mode = getenv("FIXTURE_READS");
    if (mode && !strcmp(mode,"url-identity-late") && CFArrayGetCount(keys) == 4 &&
        CFEqual(CFArrayGetValueAtIndex(keys,0),kAXRoleAttribute) &&
        CFEqual(CFArrayGetValueAtIndex(keys,1),kAXSubroleAttribute)) {
        finishLate();
        return kAXErrorCannotComplete;
    }
    if (CFArrayGetCount(keys) == 3 && CFEqual(CFArrayGetValueAtIndex(keys,0),CFSTR("AXIdentifier"))
        && CFEqual(CFArrayGetValueAtIndex(keys,1),CFSTR("AXDOMIdentifier"))
        && CFEqual(CFArrayGetValueAtIndex(keys,2),kAXSubroleAttribute)) {
        fputs("reference attributes\n",stderr);
        if (mode && !strcmp(mode,"url-lookup-late")) {
            struct timespec delay = {1, 100000000};
            nanosleep(&delay,NULL);
        }
        if (mode && !strcmp(mode,"reference-unsupported")) return kAXErrorNotImplemented;
        if (mode && !strcmp(mode,"reference-short")) {
            *result = CFArrayCreate(NULL,NULL,0,&kCFTypeArrayCallBacks);
            return kAXErrorSuccess;
        }
        if (mode && (!strcmp(mode,"reference-changed") || !strcmp(mode,"reference-malformed"))) {
            const void *data[] = { CFSTR("fixture-only-sentinel"), kCFNull,
                !strcmp(mode,"reference-malformed") ? (CFTypeRef)kCFBooleanTrue : (CFTypeRef)kCFNull };
            *result = CFArrayCreate(NULL,data,3,&kCFTypeArrayCallBacks);
            return kAXErrorSuccess;
        }
    }
    if (CFArrayGetCount(keys) == 9 && CFEqual(CFArrayGetValueAtIndex(keys,0),kAXRoleAttribute)
        && CFEqual(CFArrayGetValueAtIndex(keys,4),kAXChildrenAttribute)
        && CFEqual(CFArrayGetValueAtIndex(keys,5),kAXEnabledAttribute)
        && CFEqual(CFArrayGetValueAtIndex(keys,6),kAXSelectedAttribute)
        && CFEqual(CFArrayGetValueAtIndex(keys,7),kAXPositionAttribute)
        && CFEqual(CFArrayGetValueAtIndex(keys,8),kAXSizeAttribute)) {
        fputs("combined row\n",stderr);
        if (mode && !strncmp(mode,"metadata-",9)) return kAXErrorNotImplemented;
    }
    if (CFArrayGetCount(keys) == 4 && CFEqual(CFArrayGetValueAtIndex(keys,0),kAXEnabledAttribute)
        && CFEqual(CFArrayGetValueAtIndex(keys,1),kAXSelectedAttribute)
        && CFEqual(CFArrayGetValueAtIndex(keys,2),kAXPositionAttribute)
        && CFEqual(CFArrayGetValueAtIndex(keys,3),kAXSizeAttribute)) {
        fputs("grouped metadata\n",stderr);
        if (mode && !strcmp(mode,"metadata-unsupported")) return kAXErrorNotImplemented;
        if (mode && !strcmp(mode,"metadata-malformed")) {
            const void *invalid[] = { kCFBooleanFalse, kCFBooleanTrue, CFSTR("invalid point"), kCFNull };
            *result = CFArrayCreate(NULL,invalid,4,&kCFTypeArrayCallBacks);
            return kAXErrorSuccess;
        }
    }
    if (bound && enabledReads && mode && !strcmp(mode,"edit-secure")) {
        fputs("changed identity\n",stderr);
        const void *identity[] = { kAXTextFieldRole, kAXSecureTextFieldSubrole, CFSTR("Search catalog"), kCFNull };
        *result = CFArrayCreate(NULL,identity,4,&kCFTypeArrayCallBacks);
        return kAXErrorSuccess;
    }
    if (bound && !focusTarget && mode && !strncmp(mode,"focus-",6)) {
        fputs("bound identity\n",stderr);
        if (!strcmp(mode,"focus-secure") || !strcmp(mode,"focus-renamed")) {
            int secure = !strcmp(mode,"focus-secure");
            const void *identity[] = { kAXTextFieldRole,
                secure ? (CFTypeRef)kAXSecureTextFieldSubrole : (CFTypeRef)kCFNull,
                secure ? CFSTR("Search catalog") : CFSTR("Different field"), kCFNull };
            *result = CFArrayCreate(NULL,identity,4,&kCFTypeArrayCallBacks);
            return kAXErrorSuccess;
        }
        if (!strcmp(mode,"focus-short")) {
            *result = CFArrayCreate(NULL,NULL,0,&kCFTypeArrayCallBacks);
            return kAXErrorSuccess;
        }
    }
    if (mode && !strcmp(mode,"wait-batch")) {
        finishLate();
        return kAXErrorCannotComplete;
    }
    if (mode && !strcmp(mode,"wait-scalar")) { waitFallback = 1; return kAXErrorNotImplemented; }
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
