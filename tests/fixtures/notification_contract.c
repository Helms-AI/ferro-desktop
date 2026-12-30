#include "agent_desktop.h"
#include <assert.h>
#include <stdint.h>
_Static_assert(sizeof(AdNotificationInfo)==48 && offsetof(AdNotificationInfo,actions)==32,"notification layout");
_Static_assert(sizeof(AdNotificationFilter)==24 && offsetof(AdNotificationFilter,has_limit)==20,"filter layout");
int main(void) {
    assert(ad_init(7)==AD_RESULT_OK);
    struct AdAdapter *a=ad_adapter_create();
    assert(a);
    struct AdNotificationList *out=(void *)(uintptr_t)1;
    assert(ad_list_notifications(NULL,NULL,&out)==AD_RESULT_ERR_INVALID_ARGS && !out);
    assert(ad_list_notifications(a,NULL,NULL)==AD_RESULT_ERR_INVALID_ARGS);
    const char invalid[]={(char)0xff,0};
    AdNotificationFilter f={.app=invalid};
    assert(ad_list_notifications(a,&f,&out)==AD_RESULT_ERR_INVALID_ARGS && !out);
    f.app=NULL;
    f.text=invalid;
    assert(ad_list_notifications(a,&f,&out)==AD_RESULT_ERR_INVALID_ARGS && !out);
    assert(!ad_notification_list_get(NULL,0) && !ad_notification_list_count(NULL));
    ad_notification_list_free(NULL);
    ad_adapter_destroy(a);
    return 0;
}
