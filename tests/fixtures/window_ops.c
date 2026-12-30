#include "agent_desktop.h"
#include <assert.h>
#include <math.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>

_Static_assert(sizeof(AdWindowOp)==40, "arm64 window operation");
static const char app[] = "FerroWindowOperationFixture";

static const AdExactWindowInfo *lookup(struct AdExactWindowList *list, uint32_t pid, const char *title) {
    for (uint32_t i = 0; i < ad_exact_window_list_count(list); i++) {
        const AdExactWindowInfo *item = ad_exact_window_list_get(list,i);
        if (item->window.pid == pid && item->window.title && strstr(item->window.title,title)) return item;
    }
    return NULL;
}

static void check_geometry(struct AdAdapter *adapter, uint32_t pid, AdRect wanted, AdRect other) {
    for (unsigned i=0; i<40; i++) {
        struct AdExactWindowList *list = NULL;
        assert(ad_list_windows_exact(adapter,app,false,&list)==AD_RESULT_OK);
        const AdExactWindowInfo *one = lookup(list,pid,"One");
        const AdExactWindowInfo *two = lookup(list,pid,"Two");
        assert(one && two && one->window.has_bounds && two->window.has_bounds);
        const bool ready = !memcmp(&one->window.bounds,&wanted,sizeof(wanted));
        assert(!memcmp(&two->window.bounds,&other,sizeof(other)));
        ad_exact_window_list_free(list);
        if (ready) return;
        usleep(25000);
    }
    assert(0 && "window did not reach requested geometry");
}

int main(int argc,char **argv) {
    assert(argc==2);
    const uint32_t pid = (uint32_t)strtoul(argv[1],NULL,10);
    struct AdAdapter *adapter = ad_adapter_create();
    struct AdExactWindowList *list = NULL;
    assert(adapter && ad_list_windows_exact(adapter,app,false,&list)==AD_RESULT_OK);
    const AdExactWindowInfo *one = lookup(list,pid,"One");
    const AdExactWindowInfo *two = lookup(list,pid,"Two");
    assert(one && two && one->window.has_bounds && two->window.has_bounds);
    AdRect wanted = one->window.bounds;
    const AdRect other = two->window.bounds;
    AdWindowOp op = {.kind=-1};
    assert(ad_window_op_exact(adapter,one,op)==AD_RESULT_ERR_INVALID_ARGS);
    op.kind = AD_WINDOW_OP_KIND_RESIZE;
    assert(ad_window_op_exact(adapter,one,op)==AD_RESULT_ERR_INVALID_ARGS);
    op.kind = AD_WINDOW_OP_KIND_MOVE;
    op.x = NAN;
    assert(ad_window_op_exact(adapter,one,op)==AD_RESULT_ERR_INVALID_ARGS);
    op.x = wanted.x+12;
    op.y = wanted.y+8;
    AdExactWindowInfo stale = *one;
    stale.process_instance = "replaced";
    assert(ad_window_op_exact(adapter,&stale,op)!=AD_RESULT_OK);
    check_geometry(adapter,pid,wanted,other);
    assert(ad_window_op_exact(adapter,one,op)==AD_RESULT_OK);
    wanted.x = op.x;
    wanted.y = op.y;
    check_geometry(adapter,pid,wanted,other);
    op.kind = AD_WINDOW_OP_KIND_RESIZE;
    op.width = wanted.width + 1;
    op.height = wanted.height + 12;
    assert(ad_window_op_exact(adapter,one,op)==AD_RESULT_OK);
    wanted.width = op.width;
    wanted.height = op.height;
    check_geometry(adapter,pid,wanted,other);
    ad_exact_window_list_free(list);
    ad_adapter_destroy(adapter);
}
