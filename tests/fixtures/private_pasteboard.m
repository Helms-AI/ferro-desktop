#import <AppKit/AppKit.h>
#import <objc/runtime.h>
#include <stdlib.h>

// Linked only into the disposable CLI test executable. Fail before main
// if the process cannot use an isolated named pasteboard.
static NSPasteboard *board;
static id private_board(id receiver, SEL selector) {
    (void)receiver;
    (void)selector;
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
        if (![board setString:@"private 🐚" forType:NSPasteboardTypeString]) abort();
    }
}
