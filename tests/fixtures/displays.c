#include "agent_desktop.h"
#include <assert.h>
#include <pthread.h>
#include <malloc/malloc.h>
#include <stddef.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

_Static_assert(sizeof(AdDisplayInfo) == 64, "display size");
_Static_assert(offsetof(AdDisplayInfo, bounds) == 16, "display bounds");
_Static_assert(offsetof(AdDisplayInfo, is_primary) == 48, "primary flag");
_Static_assert(offsetof(AdDisplayInfo, scale) == 56, "display scale");

static void *other_thread(void *context) {
    assert(ad_last_error_code() == AD_RESULT_OK);
    assert(!ad_last_error_message());
    struct AdDisplayList *list = NULL;
    assert(ad_list_displays(context, &list) == AD_RESULT_OK);
    assert(ad_display_list_count(list) > 0);
    ad_display_list_free(list);
    assert(ad_version(NULL) == AD_RESULT_ERR_INVALID_ARGS);
    assert(ad_last_error_message());
    return NULL;
}

static size_t heap_bytes(void) {
    malloc_statistics_t stats = {0};
    malloc_zone_statistics(NULL, &stats);
    return stats.size_in_use;
}

static void repeat_reads(void) {
    struct AdAdapter *adapter = ad_adapter_create();
    size_t warmed = 0;
    for (unsigned i = 0; i < 4096; i++) {
        if (i == 128) warmed = heap_bytes();
        struct AdAdapter *scoped = ad_adapter_create_with_session("embedded");
        assert(scoped);
        ad_adapter_destroy(scoped);
        char *version = NULL;
        assert(ad_version(&version) == AD_RESULT_OK);
        ad_free_string(version);
        struct AdDisplayList *list = NULL;
        assert(ad_list_displays(adapter, &list) == AD_RESULT_OK);
        ad_display_list_free(list);
    }
    size_t used = heap_bytes();
    if (used > warmed) fprintf(stderr, "Heap growth after warmup %zu bytes\n", used - warmed);
    assert(used <= warmed + 262144);
    ad_adapter_destroy(adapter);
}

static void string_ownership(void) {
    char *foreign = malloc(1024);
    assert(foreign);
    uintptr_t address = (uintptr_t)foreign;
    ad_free_string(foreign);
    assert(malloc_size((void *)address) >= 1024 && "foreign allocation must remain owned by caller");
    free(foreign);

    char *owned = NULL;
    assert(ad_version(&owned) == AD_RESULT_OK && owned);
    address = (uintptr_t)owned;
    ad_free_string(owned);
    ad_free_string((char *)address);
    ad_free_string(NULL);
}

int main(int argc, char **argv) {
    string_ownership();
    if (argc == 2 && strcmp(argv[1], "--ownership") == 0) return 0;
    if (argc == 2 && strcmp(argv[1], "--version") == 0) {
        char *json = NULL;
        assert(ad_version(&json) == AD_RESULT_OK);
        puts(json);
        ad_free_string(json);
        return 0;
    }
    struct AdDisplayList *list = (struct AdDisplayList *)(uintptr_t)1;
    assert(ad_list_displays(NULL, &list) == AD_RESULT_ERR_INVALID_ARGS);
    assert(list == NULL);
    assert(ad_display_list_count(NULL) == 0);
    assert(ad_display_list_get(NULL, 0) == NULL);
    ad_display_list_free(NULL);
    ad_adapter_destroy(NULL);
    ad_free_string(NULL);
    assert(!ad_adapter_create_with_session(""));
    assert(!ad_adapter_create_with_session("bad/session"));
    assert(!ad_adapter_create_with_session("\xff"));
    assert(!ad_adapter_create_with_session("12345678901234567890123456789012345678901234567890123456789012345"));
    struct AdAdapter *adapter = ad_adapter_create_with_session("probe-1_OK");
    assert(adapter);
    assert(ad_list_displays(adapter, NULL) == AD_RESULT_ERR_INVALID_ARGS);
    const char *error = ad_last_error_message();
    assert(error && strlen(error));
    pthread_t thread;
    assert(pthread_create(&thread, NULL, other_thread, adapter) == 0);
    assert(pthread_join(thread, NULL) == 0);
    assert(ad_list_displays(adapter, &list) == AD_RESULT_OK);
    assert(ad_last_error_code() == AD_RESULT_ERR_INVALID_ARGS);
    assert(ad_last_error_message() == error);
    assert(ad_display_list_count(list) > 0);
    ad_adapter_destroy(adapter);
    struct AdAdapter *next = ad_adapter_create();
    assert(next && next != adapter);
    struct AdDisplayList *unused = NULL;
    assert(ad_list_displays(adapter, &unused) == AD_RESULT_ERR_INVALID_ARGS);
    assert(!unused);
    ad_adapter_destroy(next);
    char *version = NULL;
    assert(ad_version(&version) == AD_RESULT_OK);
    puts(version);
    ad_free_string(version);
    for (uint32_t index = 0; index < ad_display_list_count(list); index++) {
        const AdDisplayInfo *item = ad_display_list_get(list, index);
        assert(item && item->version == AD_DISPLAY_INFO_VERSION && item->size == AD_DISPLAY_INFO_SIZE);
        assert(item->id && strlen(item->id));
        printf("%s %d %.17g %.17g %.17g %.17g %.17g\n", item->id, item->is_primary,
               item->bounds.x, item->bounds.y, item->bounds.width, item->bounds.height, item->scale);
    }
    assert(!ad_display_list_get(list, ad_display_list_count(list)));
    assert(!ad_display_list_get(list, UINT32_MAX));
    ad_display_list_free(list);
    repeat_reads();
    return 0;
}
