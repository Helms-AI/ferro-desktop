#include "cua_completion.h"
static CuaDriverStatus invoke(CuaDriverHandle *h, const char *args, Completion *c, CuaDriverOperation **op) {
    const char *tool = "get_desktop_state";
    return cua_driver_invoke_v1(h,(const uint8_t *)tool,strlen(tool),(const uint8_t *)args,
                                strlen(args),complete,c,op,NULL);
}

int main(void) {
    CuaDriverHandle *h = NULL;
    assert(!cua_driver_create_v1(NULL,0,&h,NULL));
    CuaDriverOperation *op = NULL;
    cua_driver_operation_cancel_v1(NULL);
    cua_driver_operation_release_v1(NULL);
    assert(cua_driver_invoke_v1(h,NULL,0,NULL,0,NULL,NULL,&op,NULL)==CUA_DRIVER_STATUS_NULL_POINTER);
    assert(cua_driver_invoke_v1(h,NULL,1,NULL,0,complete,NULL,&op,NULL)==CUA_DRIVER_STATUS_NULL_POINTER);
    assert(cua_driver_invoke_v1(h,NULL,0,NULL,0,complete,NULL,&op,NULL)==CUA_DRIVER_STATUS_INVALID_ARGUMENT);
    assert(invoke(h,"[]",NULL,&op)==CUA_DRIVER_STATUS_INVALID_ARGUMENT && !op);
    assert(invoke(h,"{",NULL,&op)==CUA_DRIVER_STATUS_INVALID_ARGUMENT && !op);
    assert(invoke(h,"{}",NULL,NULL)==CUA_DRIVER_STATUS_NULL_POINTER);
    assert(cua_driver_shutdown_v1(h,NULL,NULL,&op,NULL)==CUA_DRIVER_STATUS_NULL_POINTER);
    assert(cua_driver_shutdown_v1(h,complete,NULL,NULL,NULL)==CUA_DRIVER_STATUS_NULL_POINTER);
    char args[] = "{\"metadata_only\":\"display\"}";
    Completion first = {.ready=dispatch_semaphore_create(0)};
    CuaDriverCompletionV1 callback = complete;
    assert(callback == complete);
    assert(!invoke(h,args,&first,&op) && op);
    memset(args,' ',sizeof(args)-1);
    cua_driver_operation_release_v1(&op);
    assert(!op);
    cua_driver_operation_release_v1(&op);
    await_result(&first);
    assert(first.status==CUA_DRIVER_STATUS_OK);
    Completion cancelled = {.ready=dispatch_semaphore_create(0)};
    const char *display = "{\"metadata_only\":\"display\"}";
    assert(!invoke(h,display,&cancelled,&op) && op);
    cua_driver_operation_cancel_v1(op);
    await_result(&cancelled);
    assert(cancelled.status==CUA_DRIVER_STATUS_CANCELLED || cancelled.status==CUA_DRIVER_STATUS_OK);
    cua_driver_operation_release_v1(&op);
    Completion done = {.ready=dispatch_semaphore_create(0)};
    assert(!cua_driver_shutdown_v1(h,complete,&done,&op,NULL) && op);
    await_result(&done);
    assert(!done.status);
    cua_driver_operation_release_v1(&op);
    bool active = true;
    CuaDriverBuffer out={0}, error={0};
    assert(!cua_driver_is_available_v1(h,&active,NULL) && !active);
    assert(cua_driver_metadata_json_v1(h,&out,&error)==CUA_DRIVER_STATUS_SHUTDOWN);
    assert(error.len && !out.len);
    cua_driver_buffer_free_v1(&error);
    assert(cua_driver_list_tools_json_v1(h,&out,NULL)==CUA_DRIVER_STATUS_SHUTDOWN);
    Completion late = {.ready=dispatch_semaphore_create(0)};
    assert(!invoke(h,display,&late,&op));
    await_result(&late);
    assert(late.status==CUA_DRIVER_STATUS_SHUTDOWN);
    cua_driver_operation_release_v1(&op);
    cua_driver_destroy_v1(&h);
    return 0;
}
