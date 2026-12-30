// Test executable only. Resolve a unique fixture ID without registering a default handler.
#import <AppKit/AppKit.h>
#import <objc/runtime.h>
#include <assert.h>

static id fixtureURL(id receiver, SEL selector, NSString *identifier) {
    (void)receiver;
    (void)selector;
    NSDictionary<NSString *,NSString *> *env = NSProcessInfo.processInfo.environment;
    if (![identifier isEqualToString:env[@"FIXTURE_ID"]]) return nil;
    return [NSURL fileURLWithPath:env[@"FIXTURE_BUNDLE"]];
}

__attribute__((constructor)) static void privateLookup(void) {
    @autoreleasepool {
        Method lookup = class_getInstanceMethod(NSWorkspace.class, @selector(URLForApplicationWithBundleIdentifier:));
        assert(lookup);
        method_setImplementation(lookup, (IMP)fixtureURL);
    }
}
