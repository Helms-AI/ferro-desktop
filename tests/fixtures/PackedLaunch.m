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

static NSArray<NSString *> *fixtureLanguages(id receiver, SEL selector) {
    (void)receiver;
    (void)selector;
    return @[@"fr-FR", @"zh-Hans-CN"];
}

// In guard tests no launch may leave this process, even if validation fails.
static id recordLaunch(id receiver, SEL selector, NSURL *url, NSUInteger options,
                       NSDictionary<NSString *,id> *configuration, NSError **error) {
    (void)receiver; (void)selector; (void)options; (void)configuration; (void)error;
    NSString *marker = NSProcessInfo.processInfo.environment[@"FIXTURE_ATTEMPT"];
    assert([url.path writeToFile:marker atomically:YES encoding:NSUTF8StringEncoding error:nil]);
    return nil;
}

__attribute__((constructor)) static void privateLookup(void) {
    @autoreleasepool {
        if (NSProcessInfo.processInfo.environment[@"FIXTURE_ATTEMPT"]) {
            Method launch = class_getInstanceMethod(NSWorkspace.class,
                NSSelectorFromString(@"launchApplicationAtURL:options:configuration:error:"));
            assert(launch);
            method_setImplementation(launch, (IMP)recordLaunch);
        }
        Method languages = class_getClassMethod(NSLocale.class, @selector(preferredLanguages));
        assert(languages);
        method_setImplementation(languages, (IMP)fixtureLanguages);
        Method lookup = class_getInstanceMethod(NSWorkspace.class, @selector(URLForApplicationWithBundleIdentifier:));
        assert(lookup);
        method_setImplementation(lookup, (IMP)fixtureURL);
    }
}
