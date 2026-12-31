#import <AppKit/AppKit.h>
#import <objc/runtime.h>
#include <stdlib.h>

// Linked only into the disposable CLI test executable. Fail before main
// if the process cannot use an isolated named pasteboard.
static NSPasteboard *board;
@interface FileBoard : NSObject
@property NSInteger changeCount;
@property(copy) NSString *text;
@end

@implementation FileBoard
- (NSInteger)clearContents {
    self.text = nil;
    return ++_changeCount;
}
- (BOOL)writeObjects:(NSArray<NSURL *> *)urls {
    if (!urls.firstObject.isFileURL) abort();
    self.text = @"partial";
    if (getenv("FERRO_TEST_RACE")) {
        self.text = @"another owner";
        ++_changeCount;
    }
    return NO;
}
- (NSArray<NSString *> *)types {
    if (getenv("FERRO_TEST_READ_RACE")) ++_changeCount;
    return @[];
}
- (NSString *)stringForType:(NSString *)type {
    if (![type isEqualToString:NSPasteboardTypeString]) abort();
    return self.text;
}
@end

static FileBoard *fixture;
static id private_board(id receiver, SEL selector) {
    (void)receiver;
    (void)selector;
    if (fixture) return fixture;
    return board;
}

static void release_board(void) {
    @autoreleasepool { [board releaseGlobally]; }
}

__attribute__((constructor)) static void install_board(void) {
    @autoreleasepool {
        board = [NSPasteboard pasteboardWithUniqueName];
        Method method = class_getClassMethod(NSPasteboard.class, @selector(generalPasteboard));
        if (!board || !method || atexit(release_board)) abort();
        method_setImplementation(method, (IMP)private_board);
        if (NSPasteboard.generalPasteboard != board) abort();
        [board clearContents];
        if (getenv("FERRO_TEST_FAILED_WRITE") || getenv("FERRO_TEST_READ_RACE")) {
            fixture = [FileBoard new];
            return;
        }
        const char *png = getenv("FERRO_TEST_PNG");
        if (png) {
            NSPasteboardItem *item = [NSPasteboardItem new];
            NSData *data = [[NSData alloc] initWithBase64EncodedString:[NSString stringWithUTF8String:png] options:0];
            if (!data || ![item setData:data forType:NSPasteboardTypePNG]) abort();
            if (![item setString:@"secondary" forType:NSPasteboardTypeString]) abort();
            const char *url = getenv("FERRO_TEST_URL");
            if (url && ![item setString:[NSString stringWithUTF8String:url] forType:NSPasteboardTypeFileURL]) abort();
            if (![board writeObjects:@[item]]) abort();
            return;
        }
        const char *seed = getenv("FERRO_TEST_FILE_URL");
        if (seed) {
            NSString *value = [NSString stringWithUTF8String:seed];
            if ([value isEqualToString:@"embedded-nul"]) value = @"file:///private\0suffix";
            if (![board setString:value forType:NSPasteboardTypeFileURL]) abort();
            return;
        }
        if (![board setString:@"private 🐚" forType:NSPasteboardTypeString]) abort();
    }
}
