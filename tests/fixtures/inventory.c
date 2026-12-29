#include "agent_desktop.h"
#include <assert.h>
#include <stddef.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

_Static_assert(sizeof(AdAppInfo) == 24, "app record");
_Static_assert(offsetof(AdAppInfo, bundle_id) == 16, "bundle ID");
_Static_assert(sizeof(AdExactWindowInfo) == 96, "window record");
_Static_assert(offsetof(AdExactWindowInfo, process_instance) == 80, "process instance");
_Static_assert(offsetof(AdExactWindowInfo, accessible) == 88, "accessible");

static void errors(void) {
    assert(ad_abi_version() == 7 && AD_ABI_VERSION_MAJOR == 7);
    assert(ad_init(6) == AD_RESULT_ERR_INVALID_ARGS);
    assert(ad_last_error_code() == AD_RESULT_ERR_INVALID_ARGS);
    assert(strstr(ad_last_error_message(), "ABI major version mismatch"));
    assert(ad_init(AD_ABI_VERSION_MAJOR) == AD_RESULT_OK);
    struct AdAdapter *a = ad_adapter_create();
    assert(a);
    struct AdAppList *apps = (void *)(uintptr_t)1;
    struct AdExactWindowList *windows = (void *)(uintptr_t)1;
    assert(ad_list_apps(NULL, &apps) == AD_RESULT_ERR_INVALID_ARGS && !apps);
    assert(ad_list_apps(a, NULL) == AD_RESULT_ERR_INVALID_ARGS);
    assert(ad_app_list_count(NULL) == 0 && !ad_app_list_get(NULL, 0));
    ad_app_list_free(NULL);
    assert(ad_list_windows_exact(NULL, NULL, false, &windows) == AD_RESULT_ERR_INVALID_ARGS && !windows);
    assert(ad_list_windows_exact(a, NULL, false, NULL) == AD_RESULT_ERR_INVALID_ARGS);
    assert(ad_list_windows_exact(a, "\xff", false, &windows) == AD_RESULT_ERR_INVALID_ARGS && !windows);
    char *oversize = malloc(AD_MAX_STRING_BYTES + 2);
    assert(oversize);
    memset(oversize, 'x', AD_MAX_STRING_BYTES + 1);
    oversize[AD_MAX_STRING_BYTES + 1] = 0;
    assert(ad_list_windows_exact(a, oversize, false, &windows) == AD_RESULT_ERR_INVALID_ARGS && !windows);
    free(oversize);
    assert(ad_exact_window_list_count(NULL) == 0 && !ad_exact_window_list_get(NULL, 0));
    ad_exact_window_list_free(NULL);
    ad_adapter_destroy(a);
    assert(ad_list_apps(a, &apps) == AD_RESULT_ERR_INVALID_ARGS && !apps);
    assert(ad_list_windows_exact(a, "FerroInventoryFixture", false, &windows) == AD_RESULT_ERR_INVALID_ARGS && !windows);
}

static void live(uint32_t pid, bool capture) {
    struct AdAdapter *a = ad_adapter_create_with_session("inventory");
    struct AdAppList *apps = NULL;
    struct AdExactWindowList *windows = NULL, *focused = NULL;
    assert(a);
    assert(ad_list_apps(a, &apps) == AD_RESULT_OK && apps);
    assert(ad_list_windows_exact(a, "FerroMissingInventoryFixture", false, &windows) == AD_RESULT_ERR_APP_NOT_FOUND && !windows);
    assert(ad_list_windows_exact(a, "ferroinventoryfixture", false, &windows) == AD_RESULT_OK && windows);
    assert(ad_list_windows_exact(a, "FerroInventoryFixture", true, &focused) == AD_RESULT_OK && focused);
    ad_adapter_destroy(a);
    const AdAppInfo *app = NULL;
    for (uint32_t i = 0; i < ad_app_list_count(apps); i++) {
        const AdAppInfo *row = ad_app_list_get(apps, i);
        assert(row && row->name);
        if (row->pid == pid) app = row;
    }
    assert(app && !strcmp(app->name, "FerroInventoryFixture"));
    assert(app->bundle_id && !strcmp(app->bundle_id, "dev.ferro.tests.ferroinventoryfixture"));
    assert(!ad_app_list_get(apps, ad_app_list_count(apps)));
    assert(!ad_app_list_get(apps, UINT32_MAX));
    ad_app_list_free(apps);
    assert(ad_exact_window_list_count(windows) == 2);
    assert(!ad_exact_window_list_get(windows, 2));
    assert(!ad_exact_window_list_get(windows, UINT32_MAX));
    uint32_t focused_count = 0;
    struct AdAdapter *consumer = ad_adapter_create();
    for (uint32_t i = 0; i < 2; i++) {
        const AdExactWindowInfo *record = ad_exact_window_list_get(windows, i);
        assert(record && record->version == AD_EXACT_WINDOW_INFO_VERSION);
        assert(record->size == AD_EXACT_WINDOW_INFO_SIZE && record->accessible);
        const AdWindowInfo *w = &record->window;
        assert(w->pid == pid && w->app_name && !strcmp(w->app_name, "FerroInventoryFixture"));
        assert(w->has_bounds && w->bounds.width == 340 && w->bounds.height > 140);
        assert(w->title && strstr(w->title, "café"));
        assert(record->process_instance && record->process_instance[0]);
        if (w->is_focused) focused_count++;
        printf("%s\t%s\t%s\t%.0f\t%.0f\t%.0f\t%.0f\t%d\n", w->id, w->title,
               record->process_instance, w->bounds.x, w->bounds.y, w->bounds.width, w->bounds.height, w->is_focused);
        if (capture) {
            struct AdImageBuffer *image = NULL;
            assert(ad_screenshot_window_exact(consumer, record, &image) == AD_RESULT_OK && image);
            assert(ad_image_buffer_width(image) > 0 && ad_image_buffer_height(image) > 0);
            ad_image_buffer_free(image);
        }
    }
    assert(ad_exact_window_list_count(focused) == focused_count);
    ad_exact_window_list_free(focused);
    ad_exact_window_list_free(windows);
    ad_adapter_destroy(consumer);
}

int main(int argc, char **argv) {
    errors();
    if (argc > 1) live((uint32_t)strtoul(argv[1], NULL, 10), argc == 3);
    return 0;
}
