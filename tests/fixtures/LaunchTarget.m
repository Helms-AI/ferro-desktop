#import <AppKit/AppKit.h>
int main(void) {
    @autoreleasepool {
        NSApplication *app = NSApplication.sharedApplication;
        [app setActivationPolicy:NSApplicationActivationPolicyAccessory];
        NSWindow *window = [[NSWindow alloc] initWithContentRect:NSMakeRect(100, 200, 280, 90)
            styleMask:NSWindowStyleMaskTitled backing:NSBackingStoreBuffered defer:NO];
        window.title = @"Private launch";
        window.animationBehavior = NSWindowAnimationBehaviorNone;
        if (![[NSBundle.mainBundle.bundleIdentifier lowercaseString] hasSuffix:@".windowless"]) [window orderFrontRegardless];
        NSString *lease = [NSBundle.mainBundle.bundlePath.stringByDeletingLastPathComponent stringByAppendingPathComponent:@"lease"];
        NSDate *expiry = [NSDate dateWithTimeIntervalSinceNow:20];
        [NSTimer scheduledTimerWithTimeInterval:0.1 repeats:YES block:^(NSTimer *timer) {
            (void)timer;
            if (expiry.timeIntervalSinceNow <= 0 || ![NSFileManager.defaultManager fileExistsAtPath:lease]) {
                [window orderOut:nil];
                [app terminate:nil];
            }
        }];
        [app run];
    }
}
