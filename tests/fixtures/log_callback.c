#include "agent_desktop.h"
#include <assert.h>
#include <pthread.h>
#include <stdio.h>
#include <string.h>

static int nested;
static _Thread_local int received;
static _Thread_local int entered;
static _Thread_local struct AdAdapter *current;

static void missing(void) {
    AdAction action={0};
    char *out=NULL;
    assert(ad_execute_by_ref(current,"@s8f3k2p9:e5",&action,0,&out)==AD_RESULT_ERR_SNAPSHOT_NOT_FOUND);
    assert(out);
    ad_free_string(out);
}

static void record(int32_t level,const char *json) {
    assert(!entered && level==4 && json && strstr(json,"refmap load failed"));
    assert(!strstr(json,"private-run-name"));
    entered=1;
    ++received;
    if (nested) missing();
    assert(strstr(json,"refmap load failed"));
    entered=0;
}

static void snapshot(int32_t level,const char *json) {
    assert(level==4 && json && !strstr(json,"FerroMissingAdapterApp"));
    puts(json);
    ++received;
    if (nested) assert(ad_set_log_callback(NULL)==AD_RESULT_OK);
}

static void *worker(void *context) {
    current=context;
    missing();
    assert(received==1);
    return NULL;
}

int main(int argc,char **argv) {
    nested=argc==2 && !strcmp(argv[1],"nested");
    assert(ad_init(7)==AD_RESULT_OK);
    current=ad_adapter_create_with_session("private-run-name");
    assert(current);
    assert(ad_set_log_callback(record)==AD_RESULT_OK);
    missing();
    assert(received==1);
    pthread_t threads[4];
    for(int i=0;i<4;i++) assert(pthread_create(&threads[i],NULL,worker,current)==0);
    for(int i=0;i<4;i++) assert(pthread_join(threads[i],NULL)==0);
    assert(received==1);
    char *out=NULL;
    assert(ad_status(current,&out)==AD_RESULT_OK && out);
    ad_free_string(out);
    assert(received==1);
    assert(ad_set_log_callback(snapshot)==AD_RESULT_OK);
    out=NULL;
    assert(ad_snapshot(current,"FerroMissingAdapterApp",0,3,true,false,&out)==AD_RESULT_ERR_APP_NOT_FOUND);
    ad_free_string(out);
    assert(received==2);
    if (!nested) assert(ad_set_log_callback(NULL)==AD_RESULT_OK);
    missing();
    assert(received==2);
    ad_adapter_destroy(current);
    return 0;
}
