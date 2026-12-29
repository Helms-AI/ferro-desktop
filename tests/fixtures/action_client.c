#include "agent_desktop.h"
#include <assert.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

_Static_assert(sizeof(AdAction)==96 && offsetof(AdAction,key)==24 && offsetof(AdAction,drag)==48,"action layout");

static void invalid(const struct AdAdapter *a,const char *ref,const AdAction *action,int policy,int64_t timeout) {
    char *out=(char *)1;
    AdResult code=ad_execute_by_ref_timeout(a,ref,action,policy,timeout,&out);
    if(code!=-10 || out) fprintf(stderr,"bad guard %d %.150s\n",code,out?out:"null");
    assert(code==AD_RESULT_ERR_INVALID_ARGS && !out);
    assert(ad_last_error_code()==code && ad_last_error_message());
}

int main(int argc,char **argv) {
    assert(ad_action_size()==sizeof(AdAction) && ad_drag_params_size()==sizeof(AdDragParams));
    assert(ad_element_state_size()==sizeof(AdElementState) && ad_action_step_size()==sizeof(AdActionStep));
    assert(ad_action_result_size()==sizeof(AdActionResult));
    struct AdAdapter *a=ad_adapter_create_with_session(argv[1]);
    assert(a);
    const char *ref=argc==2?"@s8f3k2p9:e5":argv[2];
    AdAction q={0};
    if(argc==2) {
        assert(ad_execute_by_ref(a,ref,&q,0,NULL)==AD_RESULT_ERR_INVALID_ARGS);
        invalid(NULL,ref,&q,0,0);
        invalid(a,NULL,&q,0,0);
        invalid(a,ref,NULL,0,0);
        invalid(a,"\xff",&q,0,0);
        invalid(a,"@e1",&q,0,0);
        invalid(a,"@s8f3k2p9:e4294967296",&q,0,0);
        invalid(a,"@s8f3k2p9:e00000000001",&q,0,0);
        invalid(a,"@s8f3k2p9:e0",&q,0,0);
        const char *missing[]={"@A-b_c:e4294967295","@s8f3k2p9:e01"};
        for(size_t i=0;i<2;i++) {
            char *failure=NULL;
            assert(ad_execute_by_ref(a,missing[i],&q,0,&failure)==AD_RESULT_ERR_SNAPSHOT_NOT_FOUND);
            assert(failure); ad_free_string(failure);
        }
        invalid(a,ref,&q,3,0);
        invalid(a,ref,&q,0,-2);
        q.kind=21; invalid(a,ref,&q,0,0);
        q.kind=AD_ACTION_KIND_SET_VALUE; invalid(a,ref,&q,0,0);
        q.text="\xff"; invalid(a,ref,&q,0,0);
        q.kind=AD_ACTION_KIND_SCROLL; q.scroll.direction=4; invalid(a,ref,&q,0,0);
        q.kind=AD_ACTION_KIND_PRESS_KEY; invalid(a,ref,&q,0,0);
        q.key.key="a"; q.key.modifier_count=1; invalid(a,ref,&q,0,0);
        int32_t mods[]={4,0,0,0,0};
        q.key.modifiers=mods; invalid(a,ref,&q,0,0);
        mods[0]=0; q.key.modifier_count=5; invalid(a,ref,&q,0,0);
        q=(AdAction){0};
    } else {
        q.kind=atoi(argv[3]);
        if(q.kind==AD_ACTION_KIND_SCROLL && argc==7) {
            q.scroll.direction=atoi(argv[5]);
            q.scroll.amount=(uint32_t)strtoul(argv[6],NULL,10);
        } else if(argc>5) q.text=argv[5];
    }
    char *out=NULL;
    AdResult code=argc==2 || !strcmp(argv[4],"default") ? ad_execute_by_ref(a,ref,&q,0,&out)
        : ad_execute_by_ref_timeout(a,ref,&q,0,atoll(argv[4]),&out);
    assert(out);
    if(code) {
        AdDeliverySemantics d={0};
        assert(ad_last_error_code()==code && ad_last_error_message());
        assert(ad_last_error_delivery_semantics(&d)==AD_RESULT_OK);
        fprintf(stderr,"%d %d %d\n",code,d.delivery,d.retry);
    }
    ad_adapter_destroy(a);
    puts(out);
    ad_free_string(out);
}
