// Test-only WindowServer answers for two displays. No windows are created.
#import <Foundation/Foundation.h>
#include <assert.h>
#include <stdint.h>
#include <string.h>

typedef uint32_t Connection;
static Connection connection(void) { return 7; }
static uint64_t active(Connection owner) {
    assert(owner == 7);
    return 1;
}
static CFArrayRef membership(Connection owner, int32_t mask, CFArrayRef windows) {
    assert(owner == 7 && mask == 7 && CFArrayGetCount(windows) == 1);
    NSNumber *number = ((__bridge NSArray<NSNumber *> *)windows).firstObject;
    switch (number.unsignedIntValue) {
        case 1: return CFBridgingRetain(@[@1]);
        case 2: return CFBridgingRetain(@[@0,@3,@2]);
        case 3: return CFBridgingRetain(@[@1]);
        case 4: return CFBridgingRetain(@[@4]);
        case 8: return CFBridgingRetain(@[@1]);
        case 5: return CFBridgingRetain(@[@2,@"invalid"]);
        case 6: return CFBridgingRetain(@[@0]);
        case 7: return NULL;
        default: abort();
    }
}
static CFStringRef display(Connection owner, uint32_t number) {
    assert(owner == 7);
    if (number == 4) return NULL;
    return CFBridgingRetain(number == 1 ? @"primary" : @"secondary");
}
static uint64_t display_space(Connection owner, CFStringRef screen) {
    assert(owner == 7);
    return CFEqual(screen,CFSTR("primary")) ? 1 : 2;
}
void *fixtureLookup(void *handle, const char *symbol) {
    (void)handle;
    if (getenv("NO_SPACES")) return NULL;
    if (!strcmp(symbol,"CGSMainConnectionID")) return (void *)&connection;
    if (!strcmp(symbol,"CGSGetActiveSpace")) return (void *)&active;
    if (!strcmp(symbol,"CGSCopySpacesForWindows")) return (void *)&membership;
    if (!strcmp(symbol,"CGSCopyManagedDisplayForWindow")) return (void *)&display;
    if (!strcmp(symbol,"CGSManagedDisplayGetCurrentSpace")) return (void *)&display_space;
    return NULL;
}
CFArrayRef fixtureWindowList(uint32_t options, uint32_t window) {
    assert(window == 0 && (options == 16 || options == 17));
    NSMutableArray<NSDictionary<NSString *,id> *> *rows = [NSMutableArray array];
    for (unsigned index = 1; index <= (getenv("MULTI") ? 8 : 7); index++) {
        BOOL packed = getenv("PACKED") != NULL;
        if (packed && options == 17 && index >= 2) continue;
        unsigned owner = packed && !(index == 3 && getenv("MIXED")) ? 81 + index : 82;
        if (index == 8) owner = 84;
        [rows addObject:@{@"kCGWindowNumber":@(index),@"kCGWindowOwnerPID":@(packed ? owner : 81),
            @"kCGWindowOwnerName":@"Window fixture",@"kCGWindowName":@"Document",
            @"kCGWindowLayer":@0,@"kCGWindowIsOnscreen":@(packed ? index == 1 : index<3),
            @"kCGWindowBounds":@{@"X":@0,@"Y":@0,@"Width":@320,@"Height":@240}}];
    }
    return CFBridgingRetain(rows);
}
