#import <AppKit/AppKit.h>
#import <objc/runtime.h>

// This replacement exists only in the disposable inventory test executable.
@interface InventoryEntry : NSObject
@property(nonatomic) pid_t processIdentifier;
@end

@implementation InventoryEntry
- (NSApplicationActivationPolicy)activationPolicy { return self.processIdentifier > 0 ? NSApplicationActivationPolicyRegular : NSApplicationActivationPolicyProhibited; }
- (NSString *)localizedName { return @"FerroInventoryVisible"; }
- (NSString *)bundleIdentifier { return @"test.ferro.inventory"; }
@end

static NSArray<NSObject *> *fixtureApps(NSWorkspace *workspace, SEL selector) {
    InventoryEntry *selfApp = [InventoryEntry new];
    selfApp.processIdentifier = NSProcessInfo.processInfo.processIdentifier;
    static unsigned int reads;
    if (getenv("TRANSIENT_INVENTORY") && ++reads > 1) return @[selfApp];
    if (getenv("COMPLETE_INVENTORY")) return @[selfApp];
    InventoryEntry *gone = [InventoryEntry new];
    gone.processIdentifier = -1;
    return @[gone, selfApp, [InventoryEntry new]];
}

__attribute__((constructor)) static void installInventory(void) {
    Method method = class_getInstanceMethod(NSWorkspace.class, @selector(runningApplications));
    if (!method) abort();
    method_setImplementation(method, (IMP)fixtureApps);
}
