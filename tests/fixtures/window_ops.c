#include "agent_desktop.h"
#include <ApplicationServices/ApplicationServices.h>
#include <assert.h>
#include <stdio.h>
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

static void check_minimized(uint32_t pid, bool wanted) {
    AXUIElementRef owner = AXUIElementCreateApplication((pid_t)pid);
    for (unsigned attempt=0; attempt<80; attempt++) {
        CFArrayRef windows = NULL;
        assert(AXUIElementCopyAttributeValue(owner,kAXWindowsAttribute,(CFTypeRef *)&windows)==kAXErrorSuccess);
        bool first = false, second = false;
        for (CFIndex i=0; i<CFArrayGetCount(windows); i++) {
            AXUIElementRef win = CFArrayGetValueAtIndex(windows,i);
            CFStringRef title = NULL;
            CFBooleanRef state = NULL;
            assert(AXUIElementCopyAttributeValue(win,kAXTitleAttribute,(CFTypeRef *)&title)==kAXErrorSuccess);
            assert(AXUIElementCopyAttributeValue(win,kAXMinimizedAttribute,(CFTypeRef *)&state)==kAXErrorSuccess);
            if (CFStringFind(title,CFSTR("One"),0).location!=kCFNotFound) first = CFBooleanGetValue(state)==wanted;
            if (CFStringFind(title,CFSTR("Two"),0).location!=kCFNotFound) {
                assert(!CFBooleanGetValue(state));
                second = true;
            }
            CFRelease(state);
            CFRelease(title);
        }
        CFRelease(windows);
        if (first && second) { CFRelease(owner); return; }
        usleep(25000);
    }
    CFRelease(owner);
    assert(0 && "window minimization mismatch");
}

static void check_focus(struct AdAdapter *adapter, uint32_t pid,
                        const AdExactWindowInfo *one, const AdExactWindowInfo *two) {
    assert(ad_focus_window_exact(NULL,one)==AD_RESULT_ERR_INVALID_ARGS);
    assert(ad_focus_window_exact(adapter,NULL)==AD_RESULT_ERR_INVALID_ARGS);
    AdExactWindowInfo bad = *one;
    bad.size = 0;
    assert(ad_focus_window_exact(adapter,&bad)==AD_RESULT_ERR_INVALID_ARGS);
    bad = *one;
    bad.process_instance = "replaced";
    assert(ad_focus_window_exact(adapter,&bad)==AD_RESULT_ERR_INVALID_ARGS);
    bad.process_instance = "macos-proc-v1:1:1";
    assert(ad_focus_window_exact(adapter,&bad)==AD_RESULT_ERR_APP_UNRESPONSIVE);
    bad = *one;
    bad.window.id = "w-4294967294";
    assert(ad_focus_window_exact(adapter,&bad)!=AD_RESULT_OK);
    const AdExactWindowInfo *targets[] = {one,two,one};
    for (unsigned i=0;i<3;i++) {
        AdResult status = ad_focus_window_exact(adapter,targets[i]);
        if (status!=AD_RESULT_OK) fprintf(stderr,"focus %d %s\n",status,ad_last_error_message());
        assert(status==AD_RESULT_OK);
        struct AdExactWindowList *current = NULL;
        assert(ad_list_windows_exact(adapter,app,false,&current)==AD_RESULT_OK);
        const AdExactWindowInfo *selected = lookup(current,pid,i==1?"Two":"One");
        const AdExactWindowInfo *other = lookup(current,pid,i==1?"One":"Two");
        assert(selected && selected->window.is_focused);
        assert(other && !other->window.is_focused);
        ad_exact_window_list_free(current);
    }
}

int main(int argc,char **argv) {
    assert(argc==3);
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
    op.kind = AD_WINDOW_OP_KIND_MINIMIZE;
    assert(ad_window_op_exact(adapter,&stale,op)!=AD_RESULT_OK);
    check_minimized(pid,false);
    assert(ad_window_op_exact(adapter,one,op)==AD_RESULT_OK);
    check_minimized(pid,true);
    struct AdExactWindowList *minimized = NULL;
    assert(ad_list_windows_exact(adapter,app,false,&minimized)==AD_RESULT_OK);
    const AdExactWindowInfo *saved = lookup(minimized,pid,"One");
    assert(saved && !strcmp(saved->window.id,one->window.id));
    assert(lookup(minimized,pid,"Two"));
    ad_exact_window_list_free(minimized);
    op.kind = AD_WINDOW_OP_KIND_RESTORE;
    assert(ad_window_op_exact(adapter,one,op)==AD_RESULT_OK);
    check_minimized(pid,false);
    check_geometry(adapter,pid,wanted,other);
    op.kind = AD_WINDOW_OP_KIND_MAXIMIZE;
    assert(ad_window_op_exact(adapter,one,op)==AD_RESULT_OK);
    struct AdExactWindowList *updated = NULL;
    assert(ad_list_windows_exact(adapter,app,false,&updated)==AD_RESULT_OK);
    const AdExactWindowInfo *full = lookup(updated,pid,"One");
    assert(full && full->window.has_bounds);
    assert(full->window.bounds.width>wanted.width && full->window.bounds.height>wanted.height);
    check_geometry(adapter,pid,full->window.bounds,other);
    ad_exact_window_list_free(updated);
    check_focus(adapter,pid,one,two);
    FILE *trigger = fopen(argv[2],"wx");
    assert(trigger && !fclose(trigger));
    bool closed = false;
    for (int attempt=0;attempt<60 && !closed;attempt++) {
        usleep(25000);
        struct AdExactWindowList *fresh = NULL;
        assert(ad_list_windows_exact(adapter,app,false,&fresh)==AD_RESULT_OK);
        closed = !lookup(fresh,pid,"One") && lookup(fresh,pid,"Two");
        ad_exact_window_list_free(fresh);
    }
    assert(closed);
    assert(ad_focus_window_exact(adapter,one)!=AD_RESULT_OK);
    ad_exact_window_list_free(list);
    ad_adapter_destroy(adapter);
}
