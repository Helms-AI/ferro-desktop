#include "agent_desktop.h"
#include <assert.h>
#include <pthread.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static void success(AdResult status, const char *operation) {
    if(status!=AD_RESULT_OK) {
        fprintf(stderr,"%s failed (%d) %s\n",operation,status,ad_last_error_message());
        abort();
    }
}

typedef struct ActionProbe {
    struct AdAdapter *adapter;
    AdNativeHandle handle;
} ActionProbe;

static void *other_thread(void *arg) {
    ActionProbe *probe=arg;
    AdActionResult out={0};
    AdAction clear={.kind=AD_ACTION_KIND_CLEAR};
    assert(ad_execute_action(probe->adapter,&probe->handle,&clear,&out)==AD_RESULT_ERR_INVALID_ARGS);
    assert(!out.action && !out.post_state && !out.steps);
    return NULL;
}

static void released(AdActionResult *out) {
    ad_free_action_result(out);
    assert(!out->action && !out->ref_id && !out->post_state && !out->steps && !out->step_count);
    assert(!out->details_json && !out->disposition.delivery && !out->disposition.retry);
    ad_free_action_result(out);
}

static void verified(AdActionResult *out, const char *name, const char *value) {
    assert(out->action && !strcmp(out->action,name) && !out->ref_id);
    assert(out->step_count==1 && out->steps && !strcmp(out->steps->outcome,"succeeded"));
    assert(out->steps->has_mechanism && out->steps->mechanism==1);
    assert(out->steps->has_verified && out->steps->verified==(value!=NULL));
    assert(out->disposition.delivery==(value?4:3) && out->disposition.retry==2);
    assert(!strcmp(out->steps->label,value?"AXValue":"AXPress"));
    if(value) {
        assert(out->details_json && strstr(out->details_json,"element_value"));
        assert(out->post_state && !strcmp(out->post_state->role,"textfield"));
        assert(out->post_state->value && !strcmp(out->post_state->value,value));
        for(uint32_t i=0;i<out->post_state->state_count;i++) assert(out->post_state->states[i]);
    } else assert(!out->post_state && !out->details_json);
}

int main(int argc,char **argv) {
    assert((argc==2 || argc==3) && ad_init(7)==AD_RESULT_OK);
    struct AdAdapter *a=ad_adapter_create();
    struct AdExactWindowList *w=NULL;
    assert(ad_list_windows_exact(a,"FerroNativeAction",false,&w)==AD_RESULT_OK && ad_exact_window_list_count(w)==2);
    const AdExactWindowInfo *r=ad_exact_window_list_get(w,0);
    assert(r && r->window.pid==(uint32_t)atoi(argv[1]));
    AdFindQuery q={0};
    q.control.version=AD_FIND_QUERY_VERSION;
    q.filter.identity.role="textfield";
    q.filter.identity.native_id="plain";
    q.filter.exact=true;
    AdNativeHandle h={0};
    if(argc==3 && !strcmp(argv[2],"unreadable")) {
        q.filter.identity.native_id="unreadable";
        success(ad_find_exact(a,r,&q,&h),"find unreadable");
        char *result=NULL;
        success(ad_get(a,&h,"value",&result),"check unavailable value");
        assert(!result);
        AdAction clear={.kind=AD_ACTION_KIND_CLEAR};
        AdActionResult out={0};
        AdResult code=ad_execute_action(a,&h,&clear,&out);
        if(code!=AD_RESULT_ERR_ACTION_FAILED) fprintf(stderr,"Unreadable field status %d, delivery %d\n",code,out.disposition.delivery);
        assert(code==AD_RESULT_ERR_ACTION_FAILED);
        AdDeliverySemantics evidence={0};
        success(ad_last_error_delivery_semantics(&evidence),"error evidence");
        assert(evidence.delivery==3 && evidence.retry==2 && !out.action);
        ad_free_handle(a,&h);
        ad_exact_window_list_free(w);
        ad_adapter_destroy(a);
        return 0;
    }
    success(ad_find_exact(a,r,&q,&h),"find field");
    AdActionResult out={0};
    AdAction edit={.kind=AD_ACTION_KIND_SET_VALUE,.text="Test Δ"};
    struct AdAdapter *other=ad_adapter_create();
    memset(&out,0x5a,sizeof(out));
    assert(ad_execute_action(NULL,NULL,NULL,&out)==AD_RESULT_ERR_INVALID_ARGS);
    assert(!out.action && !out.steps && !out.post_state && !out.step_count);
    ad_free_action_result(NULL);
    assert(ad_execute_action(other,&h,&edit,&out)==AD_RESULT_ERR_INVALID_ARGS);
    assert(ad_execute_action_with_policy(a,&h,&edit,3,&out)==AD_RESULT_ERR_INVALID_ARGS);
    AdAction invalid={.kind=AD_ACTION_KIND_SET_VALUE};
    assert(ad_execute_action(a,&h,&invalid,&out)==AD_RESULT_ERR_INVALID_ARGS);
    ActionProbe probe={a,h};
    pthread_t thread;
    assert(!pthread_create(&thread,NULL,other_thread,&probe));
    assert(!pthread_join(thread,NULL));
    if(argc==3) {
        assert(ad_execute_action_with_policy(a,&h,&edit,AD_POLICY_KIND_HEADED,&out)==AD_RESULT_ERR_ACTION_NOT_SUPPORTED);
        AdFindQuery secure=q;
        secure.filter.identity.native_id="masked";
        AdNativeHandle secret={0};
        assert(ad_find_exact(a,r,&secure,&secret)==AD_RESULT_OK);
        assert(ad_execute_action(a,&secret,&edit,&out)==AD_RESULT_ERR_ACTION_NOT_SUPPORTED);
        assert(ad_free_handle(a,&secret)==AD_RESULT_OK);
    }
    char *before=NULL;
    assert(ad_get(a,&h,"value",&before)==AD_RESULT_OK && before && !strncmp(before,"café ",6));
    ad_free_string(before);
    success(ad_execute_action(a,&h,&edit,&out),"set field");
    char *value=NULL;
    success(ad_get(a,&h,"value",&value),"read set value");
    assert(value && !strcmp(value,edit.text));
    ad_free_string(value);
    AdActionResult second={0};
    AdAction clear={.kind=AD_ACTION_KIND_CLEAR};
    success(ad_execute_action_with_policy(a,&h,&clear,0,&second),"clear");
    verified(&out,"set-value",edit.text);
    verified(&second,"clear","");
    success(ad_get(a,&h,"value",&value),"read cleared value");
    assert(value && !*value);
    ad_free_string(value);
    if(argc==3) second.step_count=UINT32_MAX;
    released(&second);
    released(&out);
    AdNativeHandle stale=h;
    ad_free_handle(a,&h);
    assert(ad_execute_action(a,&stale,&edit,&out)==AD_RESULT_ERR_INVALID_ARGS);
    ad_adapter_destroy(other);
    q.filter.identity.role="button";
    q.filter.identity.native_id=NULL;
    q.filter.identity.name=strstr(r->window.title,"One")?"Select One":"Select Two";
    success(ad_find_exact(a,r,&q,&h),"find button");
    AdAction click={.kind=AD_ACTION_KIND_CLICK};
    success(ad_execute_action(a,&h,&click,&out),"press");
    ad_free_handle(a,&h);
    ad_exact_window_list_free(w);
    ad_adapter_destroy(a);
    verified(&out,"click",NULL);
    released(&out);
}
