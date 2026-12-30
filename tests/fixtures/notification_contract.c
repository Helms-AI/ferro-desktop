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
    const char *fixture="FerroDisposableFixture-BA5A95C6";
    assert(ad_dismiss_notification(a,0,fixture,fixture,NULL)==AD_RESULT_ERR_INVALID_ARGS);
    assert(ad_dismiss_notification(a,1,fixture,NULL,"")==AD_RESULT_ERR_INVALID_ARGS);
    assert(ad_dismiss_notification(a,1,invalid,fixture,NULL)==AD_RESULT_ERR_INVALID_ARGS);
    assert(ad_dismiss_notification(a,1,fixture,invalid,NULL)==AD_RESULT_ERR_INVALID_ARGS);
    assert(ad_dismiss_notification(a,1,fixture,fixture,NULL)==AD_RESULT_ERR_POLICY_DENIED);
    AdDeliverySemantics d={0};
    assert(ad_last_error_delivery_semantics(&d)==AD_RESULT_OK);
    assert(d.delivery==AD_DELIVERY_DISPOSITION_NOT_DELIVERED && d.retry==AD_RETRY_DISPOSITION_SAFE);
    assert(ad_last_error_suggestion());
    struct AdNotificationList *failed=(void *)(uintptr_t)1;
    assert(ad_dismiss_all_notifications(a,fixture,&out,NULL)==AD_RESULT_ERR_INVALID_ARGS);
    assert(ad_dismiss_all_notifications(a,invalid,&out,&failed)==AD_RESULT_ERR_INVALID_ARGS && !out && !failed);
    assert(ad_dismiss_all_notifications(a,fixture,&out,&failed)==AD_RESULT_ERR_POLICY_DENIED && !out && !failed);
    assert(ad_last_error_delivery_semantics(&d)==AD_RESULT_OK && d.delivery==AD_DELIVERY_DISPOSITION_NOT_DELIVERED);
    ad_dismiss_all_notifications_free(NULL,NULL);
    AdNotificationActionRequest r={.index=1,.policy=AD_POLICY_KIND_HEADLESS,.action_name="Open",.identity={fixture,NULL}};
    AdActionResult result={.step_count=3};
    assert(ad_notification_action(a,NULL,&result)==AD_RESULT_ERR_INVALID_ARGS && !result.step_count);
    assert(ad_notification_action(a,&r,NULL)==AD_RESULT_ERR_INVALID_ARGS);
    assert(ad_notification_action(a,&r,&result)==AD_RESULT_ERR_POLICY_DENIED);
    assert(ad_last_error_delivery_semantics(&d)==AD_RESULT_OK && d.retry==AD_RETRY_DISPOSITION_SAFE);
    r.policy=3;
    assert(ad_notification_action(a,&r,&result)==AD_RESULT_ERR_INVALID_ARGS);
    r.policy=0;
    r.action_name=invalid;
    assert(ad_notification_action(a,&r,&result)==AD_RESULT_ERR_INVALID_ARGS);
    r.action_name="Open";
    r.identity.app=NULL;
    assert(ad_notification_action(a,&r,&result)==AD_RESULT_ERR_INVALID_ARGS);
    r.identity.title=fixture;
    r.index=0;
    assert(ad_notification_action(a,&r,&result)==AD_RESULT_ERR_INVALID_ARGS);
    ad_adapter_destroy(a);
    return 0;
}
