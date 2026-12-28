#include "agent_desktop.h"
#include <assert.h>
#include <stddef.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

_Static_assert(sizeof(AdScreenshotTarget) == 16, "screen target");
_Static_assert(sizeof(AdExactWindowInfo) == 96, "window target");
_Static_assert(offsetof(AdExactWindowInfo, process_instance) == 80, "instance");

int main(int argc, char **argv) {
    assert(argc == 6);
    struct AdAdapter *adapter = ad_adapter_create();
    assert(adapter);
    struct AdImageBuffer *image = (struct AdImageBuffer *)(uintptr_t)1;
    assert(!ad_image_buffer_size(NULL) && !ad_image_buffer_data(NULL));
    assert(!ad_image_buffer_width(NULL) && !ad_image_buffer_height(NULL));
    assert(ad_image_buffer_format(NULL) == AD_IMAGE_FORMAT_PNG);
    assert(ad_image_buffer_scale_factor(NULL) == 1.0);
    ad_image_buffer_free(NULL);
    AdScreenshotTarget screen = {.kind = 1, .screen_index = 0};
    assert(ad_screenshot(adapter, &screen, &image) == AD_RESULT_ERR_INVALID_ARGS && !image);
    screen.kind = AD_SCREENSHOT_KIND_SCREEN;
    screen.screen_index = UINT64_MAX;
    assert(ad_screenshot(adapter, &screen, &image) == AD_RESULT_ERR_INVALID_ARGS && !image);
    assert(ad_screenshot_window_exact(adapter, NULL, &image) == AD_RESULT_ERR_INVALID_ARGS && !image);
    AdExactWindowInfo target = {
        .version = AD_EXACT_WINDOW_INFO_VERSION,
        .size = AD_EXACT_WINDOW_INFO_SIZE,
        .window = {.id = argv[1], .title = argv[2], .app_name = argv[3],
                   .pid = (uint32_t)strtoul(argv[4], NULL, 10)},
        .process_instance = "expired"
    };
    assert(ad_screenshot_window_exact(adapter, &target, &image) == AD_RESULT_ERR_WINDOW_NOT_FOUND && !image);
    target.process_instance = argv[5];
    target.size--;
    assert(ad_screenshot_window_exact(adapter, &target, &image) == AD_RESULT_ERR_INVALID_ARGS && !image);
    target.size++;
    target.window.title = "\xff";
    assert(ad_screenshot_window_exact(adapter, &target, &image) == AD_RESULT_ERR_INVALID_ARGS && !image);
    target.window.title = argv[2];
    assert(ad_screenshot_window_exact(adapter, &target, &image) == AD_RESULT_OK && image);
    ad_adapter_destroy(adapter);
    const uint8_t *data = ad_image_buffer_data(image);
    assert(data && !memcmp(data, "\x89PNG\r\n\x1a\n", 8));
    assert(ad_image_buffer_format(image) == AD_IMAGE_FORMAT_PNG);
    size_t size = ad_image_buffer_size(image);
    printf("%u %u %.17g %zu\n", ad_image_buffer_width(image), ad_image_buffer_height(image),
           ad_image_buffer_scale_factor(image), size);
    assert(fwrite(data, 1, size, stdout) == size);
    ad_image_buffer_free(image);
    return 0;
}
