#include "agent_desktop.h"
#include <assert.h>
#include <stddef.h>
#include <pthread.h>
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

_Static_assert(sizeof(AdFindQuery) == 112, "find query");
_Static_assert(offsetof(AdFindQuery, filter.exact) == 104, "exact flag");

typedef struct ThreadProbe {
    struct AdAdapter *owner;
    AdNativeHandle copy;
} ThreadProbe;

static void *probe_thread(void *argument) {
    ThreadProbe *probe = argument;
    char *out = NULL;
    assert(ad_get(probe->owner,&probe->copy,"bounds",&out)==AD_RESULT_ERR_INVALID_ARGS && !out);
    assert(ad_free_handle(probe->owner,&probe->copy)==AD_RESULT_ERR_INVALID_ARGS && probe->copy.ptr);
    return NULL;
}

_Static_assert(sizeof(AdTreeOptions)==8 && sizeof(AdNodeTree)==16, "tree options");
_Static_assert(sizeof(AdNode)==112 && offsetof(AdNode,relation)==96, "node layout");

static void tree_checks(struct AdAdapter *adapter, const AdExactWindowInfo *record) {
    AdTreeOptions options = {.max_depth=12,.include_bounds=true,.surface=AD_SNAPSHOT_SURFACE_WINDOW};
    AdNodeTree tree = {0};
    ad_free_tree(NULL);
    assert(ad_get_tree_exact(adapter,record,&options,NULL)==AD_RESULT_ERR_INVALID_ARGS);
    assert(ad_get_tree_exact(adapter,record,&options,&tree)==AD_RESULT_OK);
    assert(tree.nodes && tree.count>=4);
    assert(tree.nodes[0].relation.parent_index==-1);
    uint32_t next = 1;
    bool button = false, field = false;
    for (uint32_t i = 0; i < tree.count; i++) {
        const AdNode *node = &tree.nodes[i];
        const AdNodeRelation *r = &node->relation;
        const AdNodeContent *c = &node->content;
        assert(!c->ref_id && c->role);
        const AdNodePresentation *view = &node->presentation;
        printf("node\t%s\t%u\t%d\t%u\t%u\t%s\t%s\t%s\t%s\t%s\t%d\t%.2f\t%.2f\t%.2f\t%.2f",
            record->window.id,i,r->parent_index,r->child_start,r->child_count,c->role,
            c->name ? c->name : "-", c->value ? c->value : "-",
            c->description ? c->description : "-", c->hint ? c->hint : "-",
            view->has_bounds,view->bounds.x,view->bounds.y,view->bounds.width,view->bounds.height);
        for (uint32_t j=0;j<view->state_count;j++) printf("\t%s",view->states[j]);
        puts("");
        if (r->child_count) {
            assert(r->child_start==next && r->child_count<=tree.count-next);
            for (uint32_t j=0;j<r->child_count;j++)
                assert(tree.nodes[next+j].relation.parent_index==(int32_t)i);
            next += r->child_count;
        }
        if (c->name && strstr(c->name,"Select ")) {
            assert(!strcmp(c->role,"button") && node->presentation.has_bounds);
            assert(node->presentation.bounds.width>0);
            button = true;
        }
        if (c->value && strstr(c->value,"café ")) field = true;
        assert(!c->value || !strstr(c->value,"fixture"));
    }
    assert(next==tree.count && button && field);
    ad_free_tree(&tree);
    assert(!tree.nodes && !tree.count);
    ad_free_tree(&tree);
    for (unsigned mode=0;mode<4;mode++) {
        options.include_bounds = false;
        options.interactive_only = mode==1;
        options.compact = mode==2;
        options.max_depth = mode==3 ? 0 : 12;
        assert(ad_get_tree_exact(adapter,record,&options,&tree)==AD_RESULT_OK);
        assert(tree.nodes && tree.count);
        for (uint32_t i=0;i<tree.count;i++) {
            const AdNode *n = &tree.nodes[i];
            assert(!n->presentation.has_bounds && !n->content.ref_id);
            printf("node\t%s\tmode%u\t%u\t%d\t%u\t%u\t%s\t%s\n",record->window.id,mode,i,
                   n->relation.parent_index,n->relation.child_start,n->relation.child_count,
                   n->content.role,n->content.name ? n->content.name : "-");
        }
        ad_free_tree(&tree);
    }
    AdExactWindowInfo stale = *record;
    stale.process_instance = "replaced";
    assert(ad_get_tree_exact(adapter,&stale,&options,&tree)!=AD_RESULT_OK && !tree.nodes && !tree.count);
    options.surface = -1;
    tree.count = 99;
    assert(ad_get_tree_exact(adapter,record,&options,&tree)==AD_RESULT_ERR_INVALID_ARGS);
    assert(!tree.count && !tree.nodes);
}

static void handle_checks(struct AdAdapter *owner, const AdExactWindowInfo *record, const AdFindQuery *query) {
    AdNativeHandle handle = {0};
    assert(ad_find_exact(owner,record,query,&handle)==AD_RESULT_OK && handle.ptr);
    AdNativeHandle stale = handle;
    char *result = NULL;
    assert(ad_get(owner,&handle,"bounds",&result)==AD_RESULT_OK && result);
    assert(strstr(result,"\"width\":") && strstr(result,"\"height\":") && strstr(result,"\"x\":"));
    ad_free_string(result);
    result = (char *)(uintptr_t)1;
    assert(ad_get(owner,&handle,"unknown",&result)==AD_RESULT_ERR_INVALID_ARGS && !result);
    struct AdAdapter *other = ad_adapter_create();
    assert(other);
    assert(ad_get(other,&handle,"bounds",&result)==AD_RESULT_ERR_INVALID_ARGS && !result);
    assert(ad_free_handle(other,&handle)==AD_RESULT_ERR_INVALID_ARGS && handle.ptr==stale.ptr);
    ThreadProbe probe = {owner,handle};
    pthread_t thread;
    assert(!pthread_create(&thread,NULL,probe_thread,&probe));
    assert(!pthread_join(thread,NULL));
    assert(ad_get(owner,&handle,"value",&result)==AD_RESULT_OK && !result);
    AdFindQuery field = *query;
    field.filter.identity.role = "textfield";
    field.filter.identity.name = NULL;
    field.filter.identity.native_id = "plain";
    AdNativeHandle text = {0};
    assert(ad_find_exact(other,record,&field,&text)==AD_RESULT_OK && text.ptr);
    assert(ad_get(other,&text,"value",&result)==AD_RESULT_OK && result);
    assert(!strcmp(result,strstr(record->window.title,"One") ? "café One" : "café Two"));
    ad_free_string(result);
    field.filter.identity.native_id = "masked";
    AdNativeHandle masked = {0};
    assert(ad_find_exact(owner,record,&field,&masked)==AD_RESULT_OK && masked.ptr);
    result = (char *)(uintptr_t)1;
    assert(ad_get(owner,&masked,"value",&result)==AD_RESULT_OK && !result);
    assert(ad_free_handle(owner,&masked)==AD_RESULT_OK);
    ad_adapter_destroy(other);
    result = NULL;
    assert(ad_get(owner,&text,"value",&result)==AD_RESULT_ERR_INVALID_ARGS && !result);
    assert(ad_free_handle(owner,&handle)==AD_RESULT_OK && !handle.ptr);
    assert(ad_free_handle(owner,&handle)==AD_RESULT_OK);
    assert(ad_free_handle(owner,NULL)==AD_RESULT_OK);
    assert(ad_get(owner,&stale,"bounds",&result)==AD_RESULT_ERR_INVALID_ARGS && !result);
    assert(ad_free_handle(owner,&stale)==AD_RESULT_ERR_INVALID_ARGS);
    AdFindQuery missing = *query;
    missing.filter.identity.name = "No such control";
    assert(ad_find_exact(owner,record,&missing,&stale)==AD_RESULT_ERR_ELEMENT_NOT_FOUND && !stale.ptr);
}

static void state(struct AdAdapter *adapter, const AdExactWindowInfo *record) {
    AdFindQuery query = {0};
    query.control.version = AD_FIND_QUERY_VERSION;
    query.filter.identity.role = "button";
    query.filter.identity.name = strstr(record->window.title, "One") ? "Select One" : "Select Two";
    query.filter.exact = true;
    handle_checks(adapter,record,&query);
    bool value = false;
    assert(ad_is_exact(adapter, record, &query, "enabled", &value) == AD_RESULT_OK && value);
    assert(ad_is_exact(adapter, record, &query, "disabled", &value) == AD_RESULT_OK && !value);
    assert(ad_is_exact(adapter, record, &query, "selected", &value) == AD_RESULT_OK && !value);
    value = true;
    assert(ad_is_exact(adapter, record, &query, "unknown", &value) == AD_RESULT_ERR_INVALID_ARGS && !value);
    assert(ad_is_exact(adapter, record, &query, "enabled", NULL) == AD_RESULT_ERR_INVALID_ARGS);
    query.filter.identity.name = "No such control";
    assert(ad_is_exact(adapter, record, &query, "enabled", &value) == AD_RESULT_ERR_ELEMENT_NOT_FOUND && !value);
    query.filter.identity.name = NULL;
    assert(ad_is_exact(adapter, record, &query, "enabled", &value) == AD_RESULT_ERR_AMBIGUOUS_TARGET && !value);
    query.control.selection.kind = AD_FIND_SELECTION_KIND_FIRST;
    assert(ad_is_exact(adapter, record, &query, "enabled", &value) == AD_RESULT_OK && value);
    query.control.selection.kind = AD_FIND_SELECTION_KIND_NTH;
    query.control.selection.nth = 0;
    assert(ad_is_exact(adapter, record, &query, "focused", &value) == AD_RESULT_OK);
    value = true;
    query.control.selection.kind = 42;
    assert(ad_is_exact(adapter, record, &query, "enabled", &value) == AD_RESULT_ERR_INVALID_ARGS && !value);
    query.control.selection.kind = AD_FIND_SELECTION_KIND_NTH;
    query.control.selection.nth = 99;
    assert(ad_is_exact(adapter, record, &query, "enabled", &value) == AD_RESULT_ERR_ELEMENT_NOT_FOUND && !value);
    query.control.selection.kind = AD_FIND_SELECTION_KIND_LAST;
    assert(ad_is_exact(adapter, record, &query, "enabled", &value) == AD_RESULT_OK);
    value = true;
    query.control.version = 0;
    assert(ad_is_exact(adapter, record, &query, "enabled", &value) == AD_RESULT_ERR_INVALID_ARGS && !value);
    query.control.version = AD_FIND_QUERY_VERSION;
    AdExactWindowInfo stale = *record;
    stale.process_instance = "replaced";
    assert(ad_is_exact(adapter, &stale, &query, "enabled", &value) != AD_RESULT_OK && !value);
    stale.version = 0;
    assert(ad_is_exact(adapter, &stale, &query, "enabled", &value) == AD_RESULT_ERR_INVALID_ARGS && !value);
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
        state(consumer, record);
        tree_checks(consumer, record);
        if (capture) {
            AdFindQuery compound = {0};
            compound.control.version = AD_FIND_QUERY_VERSION;
            compound.control.selection.kind = AD_FIND_SELECTION_KIND_FIRST;
            compound.filter.identity.role = "button";
            compound.filter.has = &compound;
            bool state_value = true;
            assert(ad_is_exact(consumer, record, &compound, "enabled", &state_value) == AD_RESULT_ERR_ACTION_NOT_SUPPORTED && !state_value);
            compound.filter.has = NULL;
            compound.filter.states.count = 1;
            assert(ad_is_exact(consumer, record, &compound, "enabled", &state_value) == AD_RESULT_ERR_INVALID_ARGS && !state_value);
            compound.filter.states.count = 0;
            assert(ad_is_exact(a, record, &compound, "enabled", &state_value) == AD_RESULT_ERR_INVALID_ARGS && !state_value);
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
