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
