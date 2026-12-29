#include "cua_driver_abi.h"
#include <assert.h>
#include <dispatch/dispatch.h>
#include <pthread.h>
#include <stdatomic.h>
#include <stdio.h>
#include <string.h>

typedef struct Completion {
    dispatch_semaphore_t ready;
    atomic_int count;
    CuaDriverStatus status;
    CuaDriverBuffer result, error;
} Completion;

static void complete(void *context, CuaDriverStatus status, CuaDriverBuffer result, CuaDriverBuffer error) {
    Completion *c = context;
    assert(!pthread_main_np());
    assert(atomic_fetch_add(&c->count, 1) == 0);
    c->status = status;
    c->result = result;
    c->error = error;
    dispatch_semaphore_signal(c->ready);
}

static void await_result(Completion *c) {
    assert(!dispatch_semaphore_wait(c->ready, dispatch_time(DISPATCH_TIME_NOW, 8*NSEC_PER_SEC)));
    assert(atomic_load(&c->count) == 1);
    if (c->status == CUA_DRIVER_STATUS_OK) {
        assert(c->result.len && c->result.data && !c->error.data);
        fwrite(c->result.data,1,c->result.len,stdout);
        putchar('\n');
    } else {
        assert(c->error.len && !c->result.data);
    }
    cua_driver_buffer_free_v1(&c->result);
    cua_driver_buffer_free_v1(&c->error);
    dispatch_release(c->ready);
}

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
