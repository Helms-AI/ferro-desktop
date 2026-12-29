#include "agent_desktop.h"
#include <assert.h>
#include <inttypes.h>
#include <stdio.h>
#include <stdlib.h>

int main(int argc, char **argv) {
    assert(ad_exact_surface_info_size()==sizeof(AdExactSurfaceInfo));
    assert(AD_EXACT_SURFACE_INFO_SIZE==sizeof(AdExactSurfaceInfo));
    assert(!ad_exact_surface_list_count(NULL));
    assert(!ad_exact_surface_list_get(NULL,0));
    ad_exact_surface_list_free(NULL);
    struct AdExactSurfaceList *list = (struct AdExactSurfaceList *)1;
    struct AdAdapter *host = ad_adapter_create();
    assert(host);
    assert(ad_list_surfaces_exact(NULL,1,&list)==AD_RESULT_ERR_INVALID_ARGS && !list);
    assert(ad_list_surfaces_exact(host,1,NULL)==AD_RESULT_ERR_INVALID_ARGS);
    assert(ad_list_surfaces_exact(host,0,&list)==AD_RESULT_ERR_INVALID_ARGS && !list);
    assert(ad_list_surfaces_exact(host,UINT32_MAX,&list)==AD_RESULT_ERR_APP_NOT_FOUND && !list);
    if (argc == 2) {
        uint32_t pid = (uint32_t)strtoul(argv[1],NULL,10);
        assert(ad_list_surfaces_exact(host,pid,&list)==AD_RESULT_OK && list);
    }
    ad_adapter_destroy(host);
    uint32_t count = ad_exact_surface_list_count(list);
    assert(!ad_exact_surface_list_get(list,count));
    for (uint32_t i=0;i<count;i++) {
        const AdExactSurfaceInfo *row = ad_exact_surface_list_get(list,i);
        assert(row && row->version==AD_EXACT_SURFACE_INFO_VERSION && row->size==sizeof(*row));
        assert(row->id && row->surface.kind && !row->unclassified);
        printf("%s\t%s\t%s\t%" PRId64 "\n",row->id,row->surface.kind,
            row->surface.title ? row->surface.title : "",row->surface.item_count);
    }
    ad_exact_surface_list_free(list);
    return 0;
}
