#include <CoreGraphics/CoreGraphics.h>
#include <stdint.h>
#include <stdlib.h>

// Test-only display source. No screen or window capture API is called here.
static bool sampled;
uint32_t fixtureCGMainDisplayID(void) { return 43; }
int32_t fixtureCGGetActiveDisplayList(uint32_t capacity, uint32_t *ids, uint32_t *count) {
    *count = 3;
    if (!ids) return 0;
    if (capacity < 3) return 1;
    ids[0] = 75;
    ids[1] = 43;
    ids[2] = 20;
    return 0;
}
CGRect fixtureCGDisplayBounds(uint32_t id) {
    return CGRectMake(id == 43 ? 0 : id == 20 ? -20 : 43, 0, id, sampled && getenv("CHANGE") ? 20 : 10);
}
void *fixtureCGDisplayCopyDisplayMode(uint32_t id) { return (void *)(uintptr_t)id; }
uint64_t fixtureCGDisplayModeGetWidth(void *mode) { return (uintptr_t)mode; }
uint64_t fixtureCGDisplayModeGetPixelWidth(void *mode) { return (uintptr_t)mode * 2; }
void fixtureCGDisplayModeRelease(void *mode) { (void)mode; }
uint8_t fixtureCGPreflightScreenCaptureAccess(void) { return getenv("DENY") ? 0 : 1; }
CGImageRef fixtureCGDisplayCreateImage(uint32_t id) {
    if (getenv("DENY")) abort();
    CGColorSpaceRef space = CGColorSpaceCreateDeviceRGB();
    CGContextRef bitmap = CGBitmapContextCreate(NULL, id * 2, 20, 8, 0, space, kCGImageAlphaPremultipliedLast);
    CGColorSpaceRelease(space);
    CGImageRef result = CGBitmapContextCreateImage(bitmap);
    CGContextRelease(bitmap);
    sampled = true;
    return result;
}
CGImageRef fixtureCGWindowListCreateImage(CGRect rect, uint32_t flags, uint32_t window, uint32_t options) {
    (void)rect; (void)flags; (void)window; (void)options;
    abort();
}
