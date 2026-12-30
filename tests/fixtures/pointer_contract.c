#include "agent_desktop.h"
#include <assert.h>
#include <math.h>
#include <string.h>

_Static_assert(sizeof(AdMouseEvent)==32 && offsetof(AdMouseEvent,point)==8 &&
               offsetof(AdMouseEvent,button)==24 && offsetof(AdMouseEvent,click_count)==28,"mouse event layout");
int main(void) {
    assert(ad_init(7)==AD_RESULT_OK);
    struct AdAdapter *adapter=ad_adapter_create();
    assert(adapter);
    AdMouseEvent e={.kind=AD_MOUSE_EVENT_KIND_CLICK,.point={30,40},.button=AD_MOUSE_BUTTON_RIGHT};
    assert(ad_mouse_event(NULL,&e)==AD_RESULT_ERR_INVALID_ARGS);
    assert(ad_mouse_event(adapter,NULL)==AD_RESULT_ERR_INVALID_ARGS);
    assert(ad_mouse_event(adapter,&e)==AD_RESULT_ERR_INVALID_ARGS);
    e.click_count=101;
    assert(ad_mouse_event(adapter,&e)==AD_RESULT_ERR_INVALID_ARGS);
    e.kind=-1;
    assert(ad_mouse_event(adapter,&e)==AD_RESULT_ERR_INVALID_ARGS);
    e.kind=AD_MOUSE_EVENT_KIND_DOWN;
    e.button=3;
    assert(ad_mouse_event(adapter,&e)==AD_RESULT_ERR_INVALID_ARGS);
    e.button=AD_MOUSE_BUTTON_LEFT;
    e.point.x=NAN;
    assert(ad_mouse_event(adapter,&e)==AD_RESULT_ERR_INVALID_ARGS);
    e.point.x=30;
    int32_t modifiers[]={0,1,2,3,-1};
    assert(ad_mouse_event_with_modifiers(adapter,&e,NULL,1)==AD_RESULT_ERR_INVALID_ARGS);
    assert(ad_mouse_event_with_modifiers(adapter,&e,modifiers,5)==AD_RESULT_ERR_INVALID_ARGS);
    assert(ad_mouse_event_with_modifiers(adapter,&e,&modifiers[4],1)==AD_RESULT_ERR_INVALID_ARGS);
    assert(ad_mouse_event_with_modifiers(adapter,&e,modifiers,4)==AD_RESULT_ERR_ACTION_NOT_SUPPORTED);
    assert(ad_last_error_details() && strstr(ad_last_error_details(),"raw_input_emitted"));
    e.kind=AD_MOUSE_EVENT_KIND_UP;
    assert(ad_mouse_event(adapter,&e)==AD_RESULT_ERR_ACTION_NOT_SUPPORTED);
    assert(ad_mouse_wheel(NULL,e.point,1,0,0)==AD_RESULT_ERR_INVALID_ARGS);
    assert(ad_mouse_wheel(adapter,e.point,NAN,0,0)==AD_RESULT_ERR_INVALID_ARGS);
    assert(ad_mouse_wheel(adapter,e.point,1,INFINITY,0)==AD_RESULT_ERR_INVALID_ARGS);
    assert(ad_mouse_wheel(adapter,e.point,1,0,16)==AD_RESULT_ERR_INVALID_ARGS);
    e.point.y=NAN;
    assert(ad_mouse_wheel(adapter,e.point,1,0,0)==AD_RESULT_ERR_INVALID_ARGS);
    AdDragParams drag={.from={20,30},.to={80,50},.duration_ms=60001};
    assert(ad_drag(NULL,&drag)==AD_RESULT_ERR_INVALID_ARGS);
    assert(ad_drag(adapter,NULL)==AD_RESULT_ERR_INVALID_ARGS);
    assert(ad_drag(adapter,&drag)==AD_RESULT_ERR_INVALID_ARGS);
    drag.duration_ms=4000;
    drag.drop_delay_ms=1000;
    assert(ad_drag(adapter,&drag)==AD_RESULT_ERR_INVALID_ARGS);
    drag.duration_ms=1;
    drag.drop_delay_ms=10001;
    assert(ad_drag(adapter,&drag)==AD_RESULT_ERR_INVALID_ARGS);
    drag.drop_delay_ms=1;
    drag.to.x=NAN;
    assert(ad_drag(adapter,&drag)==AD_RESULT_ERR_INVALID_ARGS);
    ad_adapter_destroy(adapter);
    return 0;
}
