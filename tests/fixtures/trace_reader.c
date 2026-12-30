#include "agent_desktop.h"
#include <assert.h>
#include <stdint.h>
#include <stdio.h>

int main(int argc, char **argv) {
    assert(argc==3 && ad_init(7)==AD_RESULT_OK);
    struct AdAdapter *active=ad_adapter_create_with_session(argv[1]);
    struct AdAdapter *disabled=ad_adapter_create_with_session(argv[2]);
    assert(active && disabled);
    char *out=(char *)(uintptr_t)1;
    assert(ad_trace_show(NULL,0,NULL,&out)==AD_RESULT_ERR_INVALID_ARGS && !out);
    assert(ad_trace_show(active,0,NULL,NULL)==AD_RESULT_ERR_INVALID_ARGS);
    assert(ad_trace_show(active,0,"\xff",&out)==AD_RESULT_ERR_INVALID_ARGS && !out);
    assert(ad_trace_show(disabled,-1,NULL,&out)==AD_RESULT_ERR_INVALID_ARGS && out);
    puts(out);
    ad_free_string(out);
    char *first=NULL;
    assert(ad_trace_show(active,-1,"command.",&first)==AD_RESULT_OK && first);
    assert(ad_trace_show(active,1,"command.start",&out)==AD_RESULT_OK && out);
    char *report=NULL;
    assert(ad_trace_export(NULL,0,NULL,&report)==AD_RESULT_ERR_INVALID_ARGS && !report);
    assert(ad_trace_export(active,1,NULL,NULL)==AD_RESULT_ERR_INVALID_ARGS);
    assert(ad_trace_export(active,0,"\xff",&report)==AD_RESULT_ERR_INVALID_ARGS && !report);
    assert(ad_trace_export(active,1,"reader.html",&report)==AD_RESULT_OK && report);
    char *full=NULL;
    assert(ad_trace_export(active,-1,NULL,&full)==AD_RESULT_OK && full);
    ad_adapter_destroy(active);
    ad_adapter_destroy(disabled);
    puts(first);
    puts(out);
    puts(report);
    puts(full);
    ad_free_string(report);
    ad_free_string(full);
    ad_free_string(first);
    ad_free_string(out);
    return 0;
}
