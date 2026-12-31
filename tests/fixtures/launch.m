#import <AppKit/AppKit.h>
#import <objc/runtime.h>
#include "agent_desktop.h"
#include <assert.h>
#include <string.h>
#include <unistd.h>

static NSURL *bundle;
static NSString *identifier;

// Resolve only this process's private test bundle. Never launch an installed app.
static id resolve(id receiver, SEL selector, NSString *key) {
    (void)receiver;
    (void)selector;
    return [key isEqualToString:identifier] ? bundle : nil;
}

static id resolve_name(id receiver, SEL selector, NSString *key) {
    (void)receiver;
    (void)selector;
    return [key isEqualToString:@"FerroLaunchTarget"] ? bundle.path : nil;
}

// A process-private, non-delivering inventory for race and refusal checks.
@interface Candidate : NSObject
@property(copy) NSString *bundleIdentifier;
@end
@implementation Candidate
- (NSString *)localizedName { return @"FerroCandidate"; }
- (NSURL *)executableURL { return bundle; }
- (NSInteger)activationPolicy { return NSApplicationActivationPolicyAccessory; }
- (pid_t)processIdentifier { return getpid(); }
- (BOOL)isTerminated { return NO; }
- (BOOL)terminate { abort(); }
- (BOOL)forceTerminate { abort(); }
@end

static NSArray<Candidate *> *first, *second;
static id candidates(id receiver, SEL selector) {
    (void)receiver;
    (void)selector;
    NSArray<Candidate *> *current = first;
    first = second;
    return current;
}

static void refusals(struct AdAdapter *adapter) {
    Candidate *one = [Candidate new], *two = [Candidate new];
    one.bundleIdentifier = identifier;
    two.bundleIdentifier = identifier;
    Method method = class_getInstanceMethod(object_getClass(NSWorkspace.sharedWorkspace), @selector(runningApplications));
    assert(method);
    IMP previous = method_setImplementation(method, (IMP)candidates);
    first = @[one];
    second = @[two];
    assert(ad_close_app(adapter, identifier.UTF8String, true) == AD_RESULT_ERR_STALE_REF);
    one.bundleIdentifier = @"dev.ferro.Dock.private";
    first = second = @[one];
    assert(ad_close_app(adapter, "FerroCandidate", false) == AD_RESULT_ERR_INVALID_ARGS);
    one.bundleIdentifier = identifier;
    first = second = @[one, two];
    assert(ad_close_app(adapter, identifier.UTF8String, true) == AD_RESULT_ERR_AMBIGUOUS_TARGET);
    method_setImplementation(method, previous);
}

int main(int argc, char **argv) {
    @autoreleasepool {
        assert(argc == 4);
        bundle = [NSURL fileURLWithPath:[NSString stringWithUTF8String:argv[1]]];
        identifier = [NSString stringWithUTF8String:argv[2]];
        Method method = class_getInstanceMethod(NSWorkspace.class, @selector(URLForApplicationWithBundleIdentifier:));
        assert(method);
        method_setImplementation(method, (IMP)resolve);
        assert([[NSWorkspace.sharedWorkspace URLForApplicationWithBundleIdentifier:identifier] isEqual:bundle]);
        Method pathMethod = class_getInstanceMethod(NSWorkspace.class, sel_registerName("fullPathForApplication:"));
        assert(pathMethod);
        method_setImplementation(pathMethod, (IMP)resolve_name);
        struct AdAdapter *adapter = ad_adapter_create();
        assert(adapter);
        refusals(adapter);
        assert(ad_close_app(NULL, argv[2], false) == AD_RESULT_ERR_INVALID_ARGS);
        assert(ad_close_app(adapter, NULL, true) == AD_RESULT_ERR_INVALID_ARGS);
        assert(ad_close_app(adapter, "", false) == AD_RESULT_ERR_INVALID_ARGS);
        assert(ad_close_app(adapter, "dev.ferro.tests.DOCK.private", false) == AD_RESULT_ERR_INVALID_ARGS);
        assert(ad_close_app(adapter, "dev.ferro.tests.FinderSync.private", false) == AD_RESULT_ERR_APP_NOT_FOUND);
        AdExactWindowInfo out;
        const AdExactWindowInfo empty = {0};
        ad_release_exact_window_fields(NULL);
        assert(ad_launch_app_exact(adapter, argv[2], 0, NULL) == AD_RESULT_ERR_INVALID_ARGS);
        const char *bad[] = {NULL, "", "../Test", "/Applications/Fake.app", "bad\nname", "\xff"};
        for (size_t i = 0; i < sizeof(bad)/sizeof(*bad); ++i) {
            memset(&out, 0xa5, sizeof(out));
            assert(ad_launch_app_exact(adapter, bad[i], 0, &out) == AD_RESULT_ERR_INVALID_ARGS);
            assert(!memcmp(&out, &empty, sizeof(out)));
            ad_release_exact_window_fields(&out);
        }
        assert(ad_launch_app_exact(adapter, "dev.ferro.missing.launch.test", 86400001, &out) == AD_RESULT_ERR_INVALID_ARGS);
        assert(!memcmp(&out, &empty, sizeof(out)));
        assert(ad_launch_app_exact(NULL, argv[2], 0, &out) == AD_RESULT_ERR_INVALID_ARGS);
        assert(ad_launch_app_exact(adapter, "dev.ferro.missing.launch.test", 0, &out) == AD_RESULT_ERR_APP_NOT_FOUND);
        assert(!memcmp(&out, &empty, sizeof(out)));
        if ([identifier hasSuffix:@".windowless"]) {
            assert(ad_launch_app_exact(adapter, argv[3], 800, &out) == AD_RESULT_ERR_WINDOW_NOT_FOUND);
            assert(!memcmp(&out, &empty, sizeof(out)));
            assert(ad_launch_app_exact(adapter, argv[3], 0, &out) == AD_RESULT_ERR_WINDOW_NOT_FOUND);
            assert(!memcmp(&out, &empty, sizeof(out)));
            ad_release_exact_window_fields(&out);
            ad_adapter_destroy(adapter);
            return 0;
        }
        assert(ad_launch_app_exact(adapter, argv[3], 6000, &out) == AD_RESULT_OK);
        assert(out.version == 2 && out.size == sizeof(out));
        assert(out.window.pid && out.window.id && out.process_instance);
        assert(out.window.app_name && !strcmp(out.window.title, "Private launch"));
        NSRunningApplication *app = [NSRunningApplication runningApplicationWithProcessIdentifier:out.window.pid];
        assert([app.bundleIdentifier isEqualToString:identifier] && !app.active);
        AdExactWindowInfo attached;
        assert(ad_launch_app_exact(adapter, argv[2], 0, &attached) == AD_RESULT_OK);
        assert(attached.window.pid == out.window.pid && !strcmp(out.process_instance, attached.process_instance));
        assert(!strcmp(out.window.id, attached.window.id));
        ad_release_exact_window_fields(&out);
        assert(!out.window.id && !out.window.app_name && !out.window.title && !out.process_instance);
        ad_release_exact_window_fields(&out);
        assert([app.bundleURL.path isEqualToString:bundle.path]);
        assert([NSRunningApplication runningApplicationsWithBundleIdentifier:identifier].count == 1);
        bool force = strcmp(argv[2],argv[3]) != 0;
        assert(ad_close_app(adapter, argv[2], force) == AD_RESULT_OK);
        assert(app.terminated || ![NSRunningApplication runningApplicationWithProcessIdentifier:attached.window.pid]);
        ad_adapter_destroy(adapter);
        assert(!strcmp(attached.window.title, "Private launch"));
        ad_release_exact_window_fields(&attached);
    }
}
