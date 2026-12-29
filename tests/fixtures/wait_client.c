#include "agent_desktop.h"
#include <assert.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <pthread.h>
#include <unistd.h>

_Static_assert(sizeof(AdWaitArgs)==104 && offsetof(AdWaitArgs,scope)==88,"wait ABI");
_Static_assert(sizeof(AdWaitMode)==48 && sizeof(AdWaitPredicate)==40,"wait modes");
_Static_assert(offsetof(AdWaitMode,surfaces)==40 && offsetof(AdWaitPredicate,count)==24,"flags");

static void invalid(const struct AdAdapter *a, const AdWaitArgs *q) {
    char *out=(char *)1;
    assert(ad_wait(a,q,&out)==AD_RESULT_ERR_INVALID_ARGS && !out);
    assert(ad_last_error_code()==AD_RESULT_ERR_INVALID_ARGS && ad_last_error_message());
}
static void check(const struct AdAdapter *a, AdWaitArgs q, AdResult code) {
    char *out=NULL;
    AdResult status=ad_wait(a,&q,&out);
    if (status!=code) fprintf(stderr,"expected %d got %d: %.200s\n",code,status,out?out:"NULL");
    assert(status==code && out);
    if (status) assert(ad_last_error_code()==status && ad_last_error_message());
    puts(out);
    ad_free_string(out);
}
static void *pause_call(void *a) {
    AdWaitArgs q={0};
    q.mode.pause=(AdOptionalU64){400,true};
    check(a,q,AD_RESULT_OK);
    return NULL;
}
int main(int argc,char **argv) {
    assert(sizeof(AdWaitArgs)==AD_WAIT_ARGS_SIZE && ad_wait_args_size()==sizeof(AdWaitArgs));
    struct AdAdapter *a=ad_adapter_create_with_session(argv[1]);
    assert(a);
    AdWaitArgs q={0};
    if (argc==2) {
        invalid(NULL,&q);
        invalid(a,NULL);
        assert(ad_wait(a,&q,NULL)==AD_RESULT_ERR_INVALID_ARGS);
        const char **slots[]={&q.mode.element,&q.mode.window,&q.mode.text,&q.predicate.predicate,
                              &q.predicate.value,&q.predicate.action,&q.scope.app};
        for(size_t i=0;i<sizeof(slots)/sizeof(*slots);++i) {
            *slots[i]="\xff"; invalid(a,&q); *slots[i]=NULL;
        }
        check(a,q,AD_RESULT_ERR_INVALID_ARGS);
        q.mode.surfaces=(AdWaitSurfaceModes){true,true,false};
        check(a,q,AD_RESULT_ERR_INVALID_ARGS);
        q=(AdWaitArgs){0};
        q.mode.pause=(AdOptionalU64){0,true};
        check(a,q,AD_RESULT_OK);
        pthread_t t;
        assert(!pthread_create(&t,NULL,pause_call,a));
        usleep(150000);
        ad_adapter_destroy(a);
        invalid(a,&q);
        assert(!pthread_join(t,NULL));
        return 0;
    }
    q.scope.app=argv[2];
    q.scope.timeout_ms=4000;
    if(argc==3) {
        q.mode.surfaces.menu=true;
        check(a,q,AD_RESULT_OK);
    } else {
        q.mode.window="Reading list";
        check(a,q,AD_RESULT_OK);
        q.mode.window=NULL;
        q.mode.surfaces.menu_closed=true;
        check(a,q,AD_RESULT_OK);
        q.mode.surfaces.menu_closed=false;
        q.mode.text="Open manual";
        q.predicate.count=(AdOptionalUsize){1,true};
        check(a,q,AD_RESULT_OK);
        q.mode.text=NULL;
        q.predicate.count.present=false;
        q.mode.element=argv[3];
        const char *predicates[]={"exists","enabled","visible","actionable"};
        for (unsigned i=0;i<4;++i) {
            q.predicate.predicate=predicates[i];
            check(a,q,AD_RESULT_OK);
        }
        q.predicate.predicate="value";
        q.predicate.value="never-print-me";
        q.scope.timeout_ms=100;
        check(a,q,AD_RESULT_ERR_TIMEOUT);
    }
    ad_adapter_destroy(a);
    return 0;
}
