#import <Foundation/Foundation.h>
#include "agent_desktop.h"
#include "recording_cache.h"
#include <assert.h>
static bool closed, dismissed;
static int removed;
static int presses, polls;
static bool changed, fail_press;
static int descriptions;
int32_t fixturePress(NSDictionary *node,NSString *action) {
    const char *fallback=getenv("FIXTURE_FALLBACK");
    if (fallback) {
        assert(!dismissed);
        if ([action isEqual:@"AXDismiss"]) {
            if (!strcmp(fallback,"stale")) { changed=true; descriptions=1; }
            if (!strcmp(fallback,"uncertain")) return -25204;
            return -25206;
        }
        assert(strcmp(fallback,"uncertain") && strcmp(fallback,"stale"));
        if ([action isEqual:@"AXRemoveFromParent"]) {
            if (strcmp(fallback,"remove")) return -25206;
        } else {
            assert([action isEqual:@"AXPress"] && [[node objectForKey:@"AXTitle"] isEqual:@"Close"]);
        }
        dismissed=true;
        return 0;
    }
    if ([action isEqual:@"AXDismiss"]) {
        if (getenv("FIXTURE_BULK")) {
            assert(![[node objectForKey:@"AXDescription"] hasPrefix:@"Calendar,"]);
            if (removed==0) assert([[node objectForKey:@"AXDescription"] hasPrefix:@"Mail, Second,"]);
            else assert(removed==1 && [[node objectForKey:@"AXDescription"] hasPrefix:@"Mail, Hello,"]);
            ++removed;
            return 0;
        }
        assert(!dismissed && [[node objectForKey:@"AXDescription"] hasPrefix:@"Mail,"]);
        dismissed=true;
        return 0;
    }
    assert([action isEqual:@"AXPress"] && [[node objectForKey:@"AXIdentifier"] isEqual:@"action_button"]);
    ++presses;
    return fail_press ? -25204 : 0;
}
static NSDictionary *row(NSString *name,NSString *field) {
    return @{@"AXRole":@"AXGroup",@"AXSubrole":@"AXNotificationCenterBanner",
        @"AXDescription":name,@"AXChildren":@[
        @{@"AXRole":@"AXStaticText",@"AXValue":field},
        @{@"AXRole":@"AXButton",@"AXIdentifier":@"action_button",@"AXTitle":@"Open"},
        @{@"AXRole":@"AXButton",@"AXTitle":@"Options"},
        @{@"AXRole":@"AXButton",@"AXTitle":@"Close project"},
        @{@"AXRole":@"AXButton",@"AXTitle":@"Close"}]};
}
CFArrayRef fixtureWindows(uint64_t deadline) {
    assert(deadline);
    if (closed) return NULL;
    NSArray *windows=@[@{@"AXChildren":@[
        row(@"Calendar, Meeting",@"Meeting"),
        @{@"AXRole":@"AXGroup",@"AXChildren":@[row(@"Mail, Hello, Réview today",@"Hello")]},
        row(@"Unparseable",@"Missing")]}];
    if (getenv("FIXTURE_BULK")) {
        NSMutableArray *rows=[NSMutableArray arrayWithObject:row(@"Calendar, Meeting",@"Meeting")];
        if (removed<2 || getenv("FIXTURE_PARTIAL")) [rows addObject:row(@"Mail, Hello, Réview today",@"Hello")];
        if (!removed) [rows addObject:row(@"Mail, Second, Check",@"Second")];
        if (removed) [rows insertObject:row(@"Mail, New, Untouched",@"New") atIndex:0];
        windows=@[@{@"AXChildren":rows}];
    }
    if (dismissed && !getenv("FIXTURE_NO_CHANGE"))
        windows=@[@{@"AXChildren":@[row(@"Calendar, Meeting",@"Meeting")]}];
    if (getenv("FIXTURE_WAIT") || polls) {
        if (!polls) polls=1;
        ++polls;
        NSDictionary *mail=row(@"Mail, Hello, Réview today",@"Hello");
        NSDictionary *cal=row(@"Calendar, Meeting",@"Meeting");
        NSArray *rows=polls==2 ? @[cal,mail] : polls==3 ? @[mail,cal] : @[mail,cal,mail];
        windows=@[@{@"AXChildren":rows}];
    }
    return (CFArrayRef)CFRetain((CFArrayRef)windows);
}
int32_t fixtureTimeout(void *node,double seconds) {
    assert(node && seconds>0);
    return 0;
}
int32_t fixtureRead(NSDictionary *node,NSString *key,CFTypeRef *out) {
    id value=[node objectForKey:key];
    if(changed && [key isEqual:@"AXDescription"] && [value hasPrefix:@"Mail,"] && ++descriptions>1)
        value=@"Other, Hello, Réview today";
    if(!value) return -25205;
    *out=CFRetain((CFTypeRef)value);
    return 0;
}
int main(void) {
    @autoreleasepool {
        assert(ad_init(7)==AD_RESULT_OK);
        struct AdAdapter *a=ad_adapter_create();
        struct AdNotificationList *all=NULL,*selected=NULL;
        assert(a && ad_list_notifications(a,NULL,&all)==AD_RESULT_OK);
        assert(ad_notification_list_count(all)==2 && !ad_notification_list_get(all,2));
        const AdNotificationInfo *first=ad_notification_list_get(all,0);
        assert(first && first->index==1 && !strcmp(first->app_name,"Calendar"));
        assert(!strcmp(first->title,"Calendar") && !strcmp(first->body,"Meeting"));
        AdNotificationFilter f={.app="AIL",.text="RÉV",.limit=0};
        assert(ad_list_notifications(a,&f,&selected)==AD_RESULT_OK);
        assert(ad_notification_list_count(selected)==1);
        const AdNotificationInfo *item=ad_notification_list_get(selected,0);
        assert(item && item->index==2 && !strcmp(item->title,"Hello"));
        assert(!strcmp(item->body,"Réview today") && item->action_count==1 && !strcmp(item->actions[0],"Open"));
        ad_notification_list_free(selected);
        f.has_limit=true;
        assert(ad_list_notifications(a,&f,&selected)==AD_RESULT_OK && selected);
        assert(!ad_notification_list_count(selected));
        ad_notification_list_free(selected);
        AdNotificationActionRequest r={.index=2,.policy=AD_POLICY_KIND_HEADED,.identity={"Mail","Wrong"},.action_name="Open"};
        AdActionResult result={0};
        assert(ad_notification_action(a,&r,&result)==AD_RESULT_ERR_NOTIFICATION_NOT_FOUND && !presses);
        r.identity.title="Hello";
        r.action_name="Options";
        assert(ad_notification_action(a,&r,&result)==AD_RESULT_ERR_ACTION_FAILED && !presses);
        r.action_name="OPEN";
        assert(ad_notification_action(a,&r,&result)==AD_RESULT_OK && presses==1);
        assert(!strcmp(result.action,"OPEN") && !result.step_count && !result.post_state);
        assert(result.disposition.delivery==AD_DELIVERY_DISPOSITION_DELIVERED_UNVERIFIED && result.disposition.retry==AD_RETRY_DISPOSITION_UNSAFE);
        ad_free_action_result(&result);
        assert(!result.action);
        r.index=3;
        assert(ad_notification_action(a,&r,&result)==AD_RESULT_ERR_NOTIFICATION_NOT_FOUND && presses==1);
        r.index=2;
        changed=true;
        assert(ad_notification_action(a,&r,&result)==AD_RESULT_ERR_NOTIFICATION_NOT_FOUND && presses==1);
        changed=false;
        fail_press=true;
        r.policy=AD_POLICY_KIND_FOCUS_FALLBACK;
        assert(ad_notification_action(a,&r,&result)==AD_RESULT_ERR_ACTION_FAILED && presses==2);
        AdDeliverySemantics d={0};
        assert(ad_last_error_delivery_semantics(&d)==AD_RESULT_OK && d.retry==AD_RETRY_DISPOSITION_UNSAFE);
        polls=1;
        AdWaitArgs wait={0};
        wait.mode.surfaces.notification=true;
        wait.scope.timeout_ms=1000;
        char *json=NULL;
        assert(ad_wait(a,&wait,&json)==AD_RESULT_OK && json && polls==4);
        assert(strstr(json,"\"index\":3") && strstr(json,"Meeting")==NULL);
        ad_free_string(json);
        closed=true;
        assert(ad_list_notifications(a,NULL,&selected)==AD_RESULT_ERR_POLICY_DENIED && !selected);
        ad_adapter_destroy(a);
        assert(!strcmp(first->body,"Meeting"));
        ad_notification_list_free(all);
    }
    return 0;
}
