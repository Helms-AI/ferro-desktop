#include "agent_desktop.h"
#include <assert.h>
#include <malloc/malloc.h>
#include <stdio.h>

static size_t used(void) {
    malloc_statistics_t stats = {0};
    malloc_zone_statistics(NULL, &stats);
    return stats.size_in_use;
}

int main(void) {
    struct AdAdapter *adapter = ad_adapter_create();
    assert(adapter);
    size_t start = 0;
    for (unsigned n = 0; n < 80; n++) {
        if (n == 16) start = used();
        struct AdAppList *apps = NULL;
        assert(ad_list_apps(adapter, &apps) == AD_RESULT_OK && apps);
        ad_app_list_free(apps);
        struct AdExactWindowList *windows = NULL;
        assert(ad_list_windows_exact(adapter, "FerroMissingInventoryFixture", false, &windows)
               == AD_RESULT_ERR_APP_NOT_FOUND && !windows);
    }
    size_t end = used();
    if (end > start) fprintf(stderr, "App inventory heap growth %zu bytes\n", end - start);
    assert(end <= start + 524288);
    ad_adapter_destroy(adapter);
}
