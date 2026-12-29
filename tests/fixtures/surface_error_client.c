#include "agent_desktop.h"
#include <assert.h>
#include <stdio.h>
#include <stdlib.h>

int main(int argc, char **argv) {
    assert(argc==2);
    struct AdAdapter *host=ad_adapter_create();
    struct AdExactSurfaceList *out=NULL;
    assert(host);
    AdResult result=ad_list_surfaces_exact(host,(uint32_t)strtoul(argv[1],NULL,10),&out);
    if (result==AD_RESULT_OK) {
        assert(out && ad_exact_surface_list_count(out)==4);
        ad_exact_surface_list_free(out);
        puts("null");
    } else {
        assert(!out && ad_last_error_code()==result);
        assert(ad_last_error_suggestion() && ad_last_error_details());
        puts(ad_last_error_details());
        assert(ad_list_surfaces_exact(host,0,&out)==AD_RESULT_ERR_INVALID_ARGS);
        assert(!ad_last_error_details() && !ad_last_error_suggestion());
    }
    ad_adapter_destroy(host);
}
