#import <AppKit/AppKit.h>
#import <objc/runtime.h>
#include "agent_desktop.h"
#include <assert.h>
#include <string.h>

// Redirect only this client's general pasteboard accessor. Never read or
// replace the user's pasteboard, even when exercising the clear operation.
static NSPasteboard *isolated;
@interface ContendedBoard : NSObject
@property NSInteger changeCount;
@property NSUInteger clears;
@property BOOL loseOwnership;
@property BOOL failWrite;
@property BOOL concurrentWrite;
@property(copy) NSString *text;
@end

@implementation ContendedBoard
- (NSInteger)clearContents {
    self.clears++;
    self.text = nil;
    NSInteger revision = ++_changeCount;
    if (self.loseOwnership) {
        self.text = @"another writer";
        ++_changeCount;
    }
    return revision;
}
- (BOOL)setString:(NSString *)text forType:(NSString *)type {
    assert([type isEqualToString:NSPasteboardTypeString]);
    if (self.concurrentWrite) {
        self.text = @"newer content";
        ++_changeCount;
        return NO;
    }
    self.text = text;
    return !self.failWrite;
}
- (NSString *)stringForType:(NSString *)type {
    assert([type isEqualToString:NSPasteboardTypeString]);
    return self.text;
}
@end

static ContendedBoard *contended;
static id test_board(id receiver, SEL selector) {
    (void)receiver;
    (void)selector;
    if (contended) return contended;
    return isolated;
}

int main(void) {
    @autoreleasepool {
        isolated = [NSPasteboard pasteboardWithUniqueName];
        assert(isolated);
        Method method = class_getClassMethod(NSPasteboard.class, @selector(generalPasteboard));
        assert(method);
        IMP original = method_setImplementation(method, (IMP)test_board);
        assert(NSPasteboard.generalPasteboard == isolated);
        struct AdAdapter *adapter = ad_adapter_create();
        assert(adapter);
        char *out = (char *)1;
        assert(ad_get_clipboard(NULL, &out) == AD_RESULT_ERR_INVALID_ARGS && !out);
        assert(ad_get_clipboard(adapter, NULL) == AD_RESULT_ERR_INVALID_ARGS);
        assert(ad_clear_clipboard(adapter) == AD_RESULT_OK);
        assert(ad_get_clipboard(adapter, &out) == AD_RESULT_OK && out && !*out);
        ad_free_string(out);
        const char *message = "Café 🐚\nsecond line";
        assert(ad_set_clipboard(adapter, message) == AD_RESULT_OK);
        assert([[isolated stringForType:NSPasteboardTypeString] isEqualToString:@(message)]);
        NSInteger revision = isolated.changeCount;
        assert(ad_set_clipboard(adapter, NULL) == AD_RESULT_ERR_INVALID_ARGS);
        assert(ad_set_clipboard(adapter, "\xff") == AD_RESULT_ERR_INVALID_ARGS);
        assert(ad_last_error_code() == AD_RESULT_ERR_INVALID_ARGS && ad_last_error_message());
        char *large = malloc(1048578);
        assert(large);
        memset(large, 'a', 1048577);
        large[1048577] = 0;
        assert(ad_set_clipboard(adapter, large) == AD_RESULT_ERR_INVALID_ARGS);
        large[1000001] = 0;
        assert(ad_set_clipboard(adapter, large) == AD_RESULT_ERR_INVALID_ARGS);
        free(large);
        assert(isolated.changeCount == revision);
        assert(ad_get_clipboard(adapter, &out) == AD_RESULT_OK && out);
        assert(ad_clear_clipboard(adapter) == AD_RESULT_OK && !isolated.types.count);
        assert(strcmp(out, message) == 0);
        ad_free_string(out);
        [isolated setString:@"left\0right" forType:NSPasteboardTypeString];
        out = (char *)1;
        assert(ad_get_clipboard(adapter, &out) == AD_RESULT_ERR_INTERNAL && !out);
        assert(ad_set_clipboard(adapter, "") == AD_RESULT_OK);
        [isolated clearContents];
        assert([isolated setData:[NSData data] forType:@"org.example.binary"]);
        assert(ad_get_clipboard(adapter, &out) == AD_RESULT_OK && out && !*out);
        ad_free_string(out);
        NSString *oversize = [@"a" stringByPaddingToLength:1000001 withString:@"b" startingAtIndex:0];
        [isolated clearContents];
        assert([isolated setString:oversize forType:NSPasteboardTypeString]);
        assert(ad_get_clipboard(adapter, &out) == AD_RESULT_ERR_ACTION_FAILED && !out);
        contended = [ContendedBoard new];
        contended.loseOwnership = YES;
        assert(ad_set_clipboard(adapter, "replacement") == AD_RESULT_ERR_APP_UNRESPONSIVE);
        assert([contended.text isEqualToString:@"another writer"] && contended.clears == 1);
        AdDeliverySemantics status = {0};
        assert(ad_last_error_delivery_semantics(&status) == AD_RESULT_OK);
        assert(status.delivery == AD_DELIVERY_DISPOSITION_DELIVERED_UNVERIFIED);
        assert(status.retry == AD_RETRY_DISPOSITION_UNSAFE);
        assert(ad_clear_clipboard(adapter) == AD_RESULT_ERR_APP_UNRESPONSIVE);
        assert(ad_last_error_delivery_semantics(&status) == AD_RESULT_OK);
        assert(status.delivery == AD_DELIVERY_DISPOSITION_DELIVERY_UNCERTAIN);
        assert([contended.text isEqualToString:@"another writer"] && contended.clears == 2);
        contended.loseOwnership = NO;
        contended.failWrite = YES;
        assert(ad_set_clipboard(adapter, "partial") == AD_RESULT_ERR_ACTION_FAILED);
        assert(contended.text == nil && contended.clears == 4);
        assert(ad_last_error_delivery_semantics(&status) == AD_RESULT_OK);
        assert(status.delivery == AD_DELIVERY_DISPOSITION_DELIVERED_UNVERIFIED);
        assert(status.retry == AD_RETRY_DISPOSITION_UNSAFE);
        contended.concurrentWrite = YES;
        assert(ad_set_clipboard(adapter, "discarded") == AD_RESULT_ERR_ACTION_FAILED);
        assert([contended.text isEqualToString:@"newer content"] && contended.clears == 5);
        assert(strstr(ad_last_error_details(), "\"concurrent_change\":true"));
        contended = nil;
        ad_adapter_destroy(adapter);
        revision = isolated.changeCount;
        assert(ad_clear_clipboard(adapter) == AD_RESULT_ERR_INVALID_ARGS);
        assert(ad_set_clipboard(adapter, "stale") == AD_RESULT_ERR_INVALID_ARGS);
        assert(ad_get_clipboard(adapter, &out) == AD_RESULT_ERR_INVALID_ARGS && !out);
        assert(isolated.changeCount == revision);
        method_setImplementation(method, original);
        [isolated releaseGlobally];
    }
    return 0;
}
