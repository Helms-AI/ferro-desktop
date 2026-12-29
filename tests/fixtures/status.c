#include "agent_desktop.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>
#include <pthread.h>

static void disposition(void) {
    AdDeliverySemantics result = {-1,-1};
    assert(ad_last_error_delivery_semantics(&result) == AD_RESULT_OK);
    printf("%d %d %d\n", ad_last_error_code(), result.delivery, result.retry);
    assert(!ad_last_error_details());
    assert(!ad_last_error_platform_detail());
}

static void *worker(void *context) {
    assert(!ad_last_error_message() && !ad_last_error_suggestion());
    disposition();
    char *json = NULL;
    assert(ad_status(context,&json)==AD_RESULT_OK);
    puts(json);
    ad_free_string(json);
    assert(ad_last_error_delivery_semantics(NULL)==AD_RESULT_ERR_INVALID_ARGS);
    assert(ad_last_error_message());
    disposition();
    return NULL;
}

int main(int argc, char **argv) {
    assert(argc==2);
    assert(ad_display_info_size()==sizeof(AdDisplayInfo));
    assert(ad_exact_window_info_size()==sizeof(AdExactWindowInfo));
    assert(sizeof(AdDeliverySemantics)==AD_DELIVERY_SEMANTICS_SIZE);
    disposition();
    char *json = (char *)1;
    assert(ad_status(NULL,&json)==AD_RESULT_ERR_INVALID_ARGS && !json);
    disposition();
    assert(ad_check_permissions(NULL)==AD_RESULT_ERR_INVALID_ARGS);
    disposition();
    struct AdAdapter *adapter=ad_adapter_create_with_session(argv[1]);
    assert(adapter);
    AdResult granted=ad_check_permissions(adapter);
    assert(granted==AD_RESULT_OK || granted==AD_RESULT_ERR_PERM_DENIED);
    if (granted) assert(ad_last_error_suggestion() && *ad_last_error_suggestion());
    printf("%d\n",granted);
    assert(ad_status(adapter,NULL)==AD_RESULT_ERR_INVALID_ARGS);
    assert(!ad_last_error_suggestion());
    const char *original=ad_last_error_message();
    assert(original);
    pthread_t thread;
    assert(!pthread_create(&thread,NULL,worker,adapter));
    assert(!pthread_join(thread,NULL));
    assert(ad_status(adapter,&json)==AD_RESULT_OK && json);
    ad_adapter_destroy(adapter);
    assert(ad_last_error_message()==original);
    puts(json);
    ad_free_string(json);
    assert(ad_status(adapter,&json)==AD_RESULT_ERR_INVALID_ARGS && !json);
    disposition();
    return 0;
}
