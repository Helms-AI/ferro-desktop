#include "agent_desktop.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>

static void reply(AdResult status, char **out) {
    printf("%d %s\n",status,*out ? *out : "null");
    if (*out) ad_free_string(*out);
    *out=NULL;
}

int main(int argc,char **argv) {
    assert(argc==2 && ad_init(7)==AD_RESULT_OK);
    struct AdAdapter *a=ad_adapter_create_with_session(argv[1]);
    assert(a);
    char *out=NULL;
    reply(ad_status(a,&out),&out);
    AdWaitArgs q={0};
    q.mode.pause=(AdOptionalU64){0,true};
    reply(ad_wait(a,&q,&out),&out);
    reply(ad_snapshot(a,"FerroMissingAdapterApp",0,1,false,false,&out),&out);
    AdAction action={0};
    reply(ad_execute_by_ref(a,"@s8f3k2p9:e5",&action,0,&out),&out);
    ad_adapter_destroy(a);
    return 0;
}
