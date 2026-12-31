#import <AppKit/AppKit.h>
int main(void) {
    @autoreleasepool {
        NSApplication *app = NSApplication.sharedApplication;
        [app setActivationPolicy:NSApplicationActivationPolicyAccessory];
        NSWindow *window = [[NSWindow alloc] initWithContentRect:NSMakeRect(100, 200, 280, 90)
            styleMask:NSWindowStyleMaskTitled backing:NSBackingStoreBuffered defer:NO];
        window.title = @"Private launch";
        window.animationBehavior = NSWindowAnimationBehaviorNone;
        NSString *identifier = NSBundle.mainBundle.bundleIdentifier.lowercaseString;
        if ([identifier hasSuffix:@".delayed"]) {
            dispatch_after(dispatch_time(DISPATCH_TIME_NOW, NSEC_PER_SEC * 2), dispatch_get_main_queue(), ^{
                [window orderFrontRegardless];
            });
            puts("ready");
            fflush(stdout);
        } else if (![identifier hasSuffix:@".windowless"]) {
            [window orderFrontRegardless];
        }
        NSString *lease = [NSBundle.mainBundle.bundlePath.stringByDeletingLastPathComponent stringByAppendingPathComponent:@"lease"];
        if ([identifier hasSuffix:@".localized"]) {
            NSString *witness = [lease.stringByDeletingLastPathComponent stringByAppendingPathComponent:identifier];
            NSString *pid = [NSString stringWithFormat:@"%d", NSProcessInfo.processInfo.processIdentifier];
            if (![pid writeToFile:witness atomically:YES encoding:NSUTF8StringEncoding error:nil]) return 1;
        }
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
