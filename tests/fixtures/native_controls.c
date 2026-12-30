#include "agent_desktop.h"
#include <assert.h>
#include <stdlib.h>
#include <string.h>

typedef struct Target {
    struct AdAdapter *adapter;
    AdNativeHandle handle;
    const AdExactWindowInfo *window;
    const AdFindQuery *query;
} Target;

static void run(Target *target, int32_t kind, const char *action, const char *label,
                const char *role, const char *state, int value, bool skipped) {
    AdAction request={.kind=kind};
    AdActionResult result={0};
    assert(ad_execute_action(target->adapter,&target->handle,&request,&result)==AD_RESULT_OK);
    assert(!result.ref_id && !strcmp(result.action,action));
    assert(result.step_count==1 && result.steps);
    const AdActionStep *step=result.steps;
    assert(!strcmp(step->label,label));
    assert(!strcmp(step->outcome,skipped?"skipped":"succeeded"));
    const bool focus=kind==AD_ACTION_KIND_SET_FOCUS;
    assert(step->has_verified);
    if(!focus) assert(step->verified==(role!=NULL));
    assert(step->has_mechanism==(strcmp(label,"AlreadyInState")!=0));
    assert(result.disposition.retry==(skipped?1:2));
    assert(result.disposition.delivery==(skipped?1:step->verified?4:3));
    if(focus) {
        bool focused=false;
        assert(ad_is_exact(target->adapter,target->window,target->query,"focused",&focused)==AD_RESULT_OK);
        assert(step->verified==focused);
    }
    if(role) {
        assert(result.details_json && strstr(result.details_json,"element_state"));
        AdElementState *post=result.post_state;
        assert(post && !strcmp(post->role,role) && !strcmp(post->value,value?"1":"0"));
        assert(post->state_count==(uint32_t)value);
        if(value) assert(!strcmp(post->states[0],state));
    } else assert(!result.post_state && !result.details_json);
    ad_free_action_result(&result);
    assert(!result.action && !result.post_state && !result.steps);
}

int main(int argc, char **argv) {
    assert(argc==4 && ad_init(7)==AD_RESULT_OK);
    const bool focus=!strcmp(argv[2],"field");
    const bool choice=!strcmp(argv[2],"checkbox");
    Target target={.adapter=ad_adapter_create()};
    struct AdExactWindowList *windows=NULL;
    assert(ad_list_windows_exact(target.adapter,argv[1],false,&windows)==AD_RESULT_OK);
    assert(ad_exact_window_list_count(windows)==(focus?2:1));
    const AdExactWindowInfo *row=ad_exact_window_list_get(windows,0);
    assert(row && row->window.pid==(uint32_t)atoi(argv[3]));
    AdFindQuery query={0};
    query.control.version=AD_FIND_QUERY_VERSION;
    query.filter.exact=true;
    if(focus) {
        query.filter.identity.role="textfield";
        query.filter.identity.native_id="plain";
    } else query.filter.identity.name=choice?"Subscribe":!strcmp(argv[2],"revert")?"Revert":"Details";
    assert(ad_find_exact(target.adapter,row,&query,&target.handle)==AD_RESULT_OK);
    target.window=row;
    target.query=&query;
    if(focus) {
        for(int i=0;i<2;i++) {
            run(&target,AD_ACTION_KIND_SET_FOCUS,"focus","AXFocused",NULL,NULL,0,false);
        }
    } else if(choice) {
        run(&target,AD_ACTION_KIND_CHECK,"check","AXPress","checkbox","checked",1,false);
        run(&target,AD_ACTION_KIND_CHECK,"check","AlreadyInState","checkbox","checked",1,true);
        run(&target,AD_ACTION_KIND_UNCHECK,"uncheck","AXPress","checkbox","checked",0,false);
        run(&target,AD_ACTION_KIND_TOGGLE,"toggle","AXPress","checkbox","checked",1,false);
    } else if(!strcmp(argv[2],"revert")) {
        AdAction request={.kind=AD_ACTION_KIND_CHECK};
        AdActionResult result={0};
        assert(ad_execute_action(target.adapter,&target.handle,&request,&result)==AD_RESULT_ERR_ACTION_FAILED);
        AdDeliverySemantics evidence={0};
        assert(ad_last_error_delivery_semantics(&evidence)==AD_RESULT_OK);
        assert(evidence.delivery==3 && evidence.retry==2 && !result.steps && !result.post_state);
    } else {
        for(int i=0;i<2;i++) run(&target,AD_ACTION_KIND_EXPAND,"expand","expand_verified","disclosure","expanded",1,i!=0);
        for(int i=0;i<2;i++) run(&target,AD_ACTION_KIND_COLLAPSE,"collapse","collapse_verified","disclosure","expanded",0,i!=0);
    }
    assert(ad_free_handle(target.adapter,&target.handle)==AD_RESULT_OK);
    ad_exact_window_list_free(windows);
    ad_adapter_destroy(target.adapter);
    return 0;
}
