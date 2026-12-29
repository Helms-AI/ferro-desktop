#include "agent_desktop.h"
#include <assert.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static void invalid(const struct AdAdapter *a, const char *app, int32_t surface) {
    char *out = (char *)1;
    assert(ad_snapshot(a, app, surface, 4, false, false, &out) == AD_RESULT_ERR_INVALID_ARGS);
    assert(!out && ad_last_error_code() == AD_RESULT_ERR_INVALID_ARGS && ad_last_error_message());
}

int main(int argc, char **argv) {
    assert(argc == 2 || argc == 7);
    struct AdAdapter *a = ad_adapter_create_with_session(argv[1]);
    assert(a);
    if (argc == 2) {
        assert(ad_snapshot(a, NULL, 0, 1, false, false, NULL) == AD_RESULT_ERR_INVALID_ARGS);
        invalid(NULL, NULL, 0);
        invalid(a, NULL, -1);
        invalid(a, NULL, AD_SNAPSHOT_SURFACE_ACTION_CENTER + 1);
        invalid(a, "\xff", 0);
        char *oversize = malloc(AD_MAX_STRING_BYTES + 2);
        assert(oversize);
        memset(oversize, 'x', AD_MAX_STRING_BYTES + 1);
        oversize[AD_MAX_STRING_BYTES + 1] = 0;
        invalid(a, oversize, 0);
        free(oversize);
        ad_adapter_destroy(a);
        invalid(a, "FerroMissingFixture", 0);
        return 0;
    }
    char *out = (char *)1;
    AdResult status = ad_snapshot(a, argv[2], atoi(argv[3]), (uint8_t)atoi(argv[4]),
                                  atoi(argv[5]) != 0, atoi(argv[6]) != 0, &out);
    assert(out && out != (char *)1);
    if (status) {
        assert(ad_last_error_code() == status && ad_last_error_message());
        AdDeliverySemantics info = {0,0};
        assert(ad_last_error_delivery_semantics(&info) == AD_RESULT_OK);
        fprintf(stderr,"%d %d %d\n",status, info.delivery, info.retry);
    }
    char *summary = NULL;
    assert(ad_status(a, &summary) == AD_RESULT_OK && summary);
    ad_adapter_destroy(a);
    puts(out);
    puts(summary);
    ad_free_string(summary);
    ad_free_string(out);
    return 0;
}
