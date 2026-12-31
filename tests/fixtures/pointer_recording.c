#include <ApplicationServices/ApplicationServices.h>
#include "agent_desktop.h"
#include "recording_cache.h"
#include <assert.h>
#include <stdlib.h>

static CGPoint position;
static int revoke_at, right_after;
static int64_t vertical[48],horizontal[48];
static int posted,deny,held,ignore,takeover;
static CGEventType types[48];
static CGEventFlags flags[48];
static int64_t clicks[48];

__attribute__((destructor)) static void verify_cli_click(void) {
    if (!getenv("CHECK_DOUBLE_CLICK")) return;
    assert(posted==6 && position.x==40 && position.y==50);
    for (int i=2;i<6;i++) {
        assert(types[i]==(i%2?kCGEventRightMouseUp:kCGEventRightMouseDown));
        assert(flags[i]==kCGEventFlagMaskShift && clicks[i]==i/2);
    }
}

__attribute__((destructor)) static void verify_cli_wheel(void) {
    const char *mode=getenv("CHECK_WHEEL");
    if (!mode) return;
    assert(types[2]==kCGEventScrollWheel);
    if (strcmp(mode,"default")==0) {
        assert(posted==3 && vertical[2]==-3 && !horizontal[2] && !flags[2]);
    } else {
        assert(posted==4 && types[3]==kCGEventScrollWheel);
        assert(horizontal[2]==10 && horizontal[3]==2 && !vertical[2] && !vertical[3]);
        assert(flags[2]==kCGEventFlagMaskCommand && flags[3]==kCGEventFlagMaskCommand);
    }
}

__attribute__((destructor)) static void verify_cli_drag(void) {
    if (getenv("INTERRUPT_DRAG")) {
        assert(posted==4 && types[0]==kCGEventLeftMouseDown && types[3]==kCGEventLeftMouseUp);
        assert(position.x==20 && position.y==30);
        return;
    }
    if (!getenv("CHECK_DRAG")) return;
    assert(posted==5 && types[0]==kCGEventLeftMouseDown && types[4]==kCGEventLeftMouseUp);
    for(int j=1;j<=3;j++) assert(types[j]==kCGEventLeftMouseDragged);
    assert(position.x==80 && position.y==50);
}

__attribute__((destructor)) static void verify_cli_hover(void) {
    if (!getenv("CHECK_HOVER")) return;
    assert(posted==18 && position.x==20 && position.y==30);
    for(int i=0;i<posted;i++) assert(types[i]==kCGEventMouseMoved);
}

bool fixtureTrusted(void) { return !deny; }
bool fixtureButton(CGEventSourceStateID source,CGMouseButton button) {
    (void)source;
    return (held && button==0) || (right_after && posted>=right_after && button==1);
}
CGPoint fixtureLocation(CGEventRef event) { (void)event; return position; }
void fixturePost(CGEventTapLocation tap,CGEventRef event) {
    assert(tap==kCGHIDEventTap && posted<48);
    assert(CGEventGetLocation(event).x>=0);
    types[posted]=CGEventGetType(event);
    flags[posted]=CGEventGetFlags(event);
    clicks[posted]=CGEventGetIntegerValueField(event,kCGMouseEventClickState);
    if (!ignore || !posted) position=CGEventGetLocation(event);
    if(types[posted]==kCGEventScrollWheel) {
        vertical[posted]=CGEventGetIntegerValueField(event,kCGScrollWheelEventDeltaAxis1);
        horizontal[posted]=CGEventGetIntegerValueField(event,kCGScrollWheelEventDeltaAxis2);
        assert(position.x==90 && position.y==50);
    }
    ++posted;
    if (posted==revoke_at || (posted==2 && getenv("INTERRUPT_DRAG"))) deny=1;
    if (takeover && posted==takeover) held=1;
}

int main(void) {
    assert(ad_init(7)==AD_RESULT_OK);
    struct AdAdapter *a=ad_adapter_create();
    assert(a);
    AdMouseEvent e={.kind=AD_MOUSE_EVENT_KIND_MOVE,.point={40,50}};
    deny=1;
    assert(ad_mouse_event(a,&e)==AD_RESULT_ERR_PERM_DENIED && !posted);
    deny=0;
    held=1;
    assert(ad_mouse_event(a,&e)!=AD_RESULT_OK && !posted);
    held=0;
    assert(ad_mouse_event(a,&e)==AD_RESULT_OK && posted==2);
    assert(types[0]==kCGEventMouseMoved && types[1]==kCGEventMouseMoved);
    assert(position.x==40 && position.y==50);
    posted=0;
    e.point.x=0;
    assert(ad_mouse_event(a,&e)==AD_RESULT_OK && position.x==0);
    e.point.x=40;
    int32_t mods[]={AD_MODIFIER_ALT,AD_MODIFIER_SHIFT,AD_MODIFIER_SHIFT};
    CGEventType down[]={kCGEventLeftMouseDown,kCGEventRightMouseDown,kCGEventOtherMouseDown};
    CGEventType up[]={kCGEventLeftMouseUp,kCGEventRightMouseUp,kCGEventOtherMouseUp};
    e.kind=AD_MOUSE_EVENT_KIND_CLICK;
    e.click_count=2;
    for(int i=0;i<3;i++) {
        posted=0;
        e.button=i;
        assert(ad_mouse_event_with_modifiers(a,&e,mods,3)==AD_RESULT_OK);
        assert(posted==6);
        for(int j=0;j<6;j++) {
            assert(flags[j]==(kCGEventFlagMaskAlternate|kCGEventFlagMaskShift));
            if(j>=2) {
                assert(types[j]==(j%2?up[i]:down[i]));
                assert(clicks[j]==j/2);
            }
        }
    }
    posted=0;
    takeover=1;
    assert(ad_mouse_event(a,&e)==AD_RESULT_ERR_ACTION_FAILED);
    assert(posted==1);
    held=0;
    takeover=0;
    posted=0;
    ignore=1;
    e.point.x=90;
    assert(ad_mouse_event(a,&e)==AD_RESULT_ERR_ACTION_FAILED);
    assert(posted==2);
    AdDeliverySemantics d={0};
    assert(ad_last_error_delivery_semantics(&d)==AD_RESULT_OK && d.retry==AD_RETRY_DISPOSITION_UNSAFE);
    posted=ignore=0;
    assert(ad_mouse_wheel(a,e.point,0,0,0)==AD_RESULT_ERR_INVALID_ARGS);
    assert(ad_mouse_wheel(a,e.point,0,1000.5,0)==AD_RESULT_ERR_INVALID_ARGS && !posted);
    assert(ad_mouse_wheel(a,e.point,11.5,-25,15)==AD_RESULT_OK && posted==5);
    for(int j=2;j<5;j++) {
        assert(types[j]==kCGEventScrollWheel);
        assert(flags[j]==(kCGEventFlagMaskCommand|kCGEventFlagMaskControl|kCGEventFlagMaskAlternate|kCGEventFlagMaskShift));
        assert(vertical[j]==(j==4?-5:-10));
        assert(horizontal[j]==(j==2?10:j==3?2:0));
    }
    posted=0;
    assert(ad_mouse_wheel(a,e.point,-0.1,0.1,0)==AD_RESULT_OK && posted==3);
    assert(horizontal[2]==-1 && vertical[2]==1);
    posted=0;
    takeover=3;
    assert(ad_mouse_wheel(a,e.point,0,22,0)==AD_RESULT_ERR_ACTION_FAILED);
    assert(posted==3 && vertical[2]==10);
    assert(ad_last_error_delivery_semantics(&d)==AD_RESULT_OK && d.retry==AD_RETRY_DISPOSITION_UNSAFE);
    posted=held=takeover=0;
    AdDragParams drag={.from={20,30},.to={80,50},.duration_ms=32,.drop_delay_ms=16};
    assert(ad_drag(a,&drag)==AD_RESULT_OK);
    assert(posted==5 && types[0]==kCGEventLeftMouseDown && types[4]==kCGEventLeftMouseUp);
    for(int j=1;j<=3;j++) assert(types[j]==kCGEventLeftMouseDragged);
    assert(position.x==80 && position.y==50);
    posted=0;
    revoke_at=2;
    assert(ad_drag(a,&drag)==AD_RESULT_ERR_ACTION_FAILED);
    assert(posted==4 && types[2]==kCGEventLeftMouseDragged && types[3]==kCGEventLeftMouseUp);
    assert(position.x==20 && position.y==30);
    assert(ad_last_error_delivery_semantics(&d)==AD_RESULT_OK && d.retry==AD_RETRY_DISPOSITION_UNSAFE);
    deny=posted=revoke_at=0;
    right_after=2;
    assert(ad_drag(a,&drag)==AD_RESULT_ERR_ACTION_FAILED);
    assert(posted==4 && types[3]==kCGEventLeftMouseUp);
    ad_adapter_destroy(a);
    return 0;
}
