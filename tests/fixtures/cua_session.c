#include "cua_completion.h"
#include <unistd.h>

#define AUTH "{\"authorization\":{\"allowed_modes\":[\"standard\"],\"compatibility_mode\":\"standard\",\"unrestricted_acknowledged\":false,\"max_session_ttl_seconds\":60,\"max_idle_ttl_seconds\":30}}"
#define REQUEST(label,owner,ttl,idle) "{\"public_session\":\"" label "\",\"transport_session\":\"" owner "\",\"mode\":\"standard\",\"ttl_seconds\":" #ttl ",\"idle_ttl_seconds\":" #idle "}"
#define A REQUEST("alpha","lease-a",60,30)
#define DISPLAY "{\"metadata_only\":\"display\"}"

static CuaDriverHandle *open_driver(const char *options) {
    CuaDriverHandle *driver = NULL;
    assert(!cua_driver_create_v1((const uint8_t *)options,strlen(options),&driver,NULL));
    assert(driver);
    return driver;
}

static CuaDriverSessionHandle *bind_session(CuaDriverHandle *driver, const char *options, CuaDriverStatus expected) {
    CuaDriverSessionHandle *session = NULL;
    CuaDriverBuffer error = {0};
    CuaDriverStatus status = cua_driver_session_create_v1(driver,(const uint8_t *)options,strlen(options),&session,&error);
    if (status != expected) fprintf(stderr,"binding %s returned %d expected %d: %.*s\n",options,status,expected,(int)error.len,error.data);
    assert(status == expected);
    assert(expected ? (!session && error.len) : (session && !error.len));
    cua_driver_buffer_free_v1(&error);
    return session;
}

static void query(CuaDriverSessionHandle *session, const char *args, CuaDriverStatus expected) {
    const char *tool = "get_desktop_state";
    Completion c = {.ready=dispatch_semaphore_create(0)};
    CuaDriverOperation *op = NULL;
    assert(!cua_driver_session_invoke_v1(session,(const uint8_t *)tool,strlen(tool),
            (const uint8_t *)args,strlen(args),complete,&c,&op,NULL) && op);
    await_result(&c);
    assert(c.status == expected);
    cua_driver_operation_release_v1(&op);
}

int main(void) {
    CuaDriverHandle *invalid = NULL;
    const char *bad_auth[] = {
        "{\"authorization\":{\"allowed_modes\":[],\"compatibility_mode\":\"standard\",\"unrestricted_acknowledged\":false,\"max_session_ttl_seconds\":60,\"max_idle_ttl_seconds\":30}}",
        "{\"authorization\":{\"allowed_modes\":[\"standard\"],\"compatibility_mode\":\"standard\",\"unrestricted_acknowledged\":false,\"max_session_ttl_seconds\":10,\"max_idle_ttl_seconds\":30}}",
        "{\"authorization\":{\"allowed_modes\":[\"standard\"],\"compatibility_mode\":\"standard\",\"unrestricted_acknowledged\":false,\"max_session_ttl_seconds\":10,\"max_idle_ttl_seconds\":0}}"
    };
    for (size_t i=0;i<sizeof(bad_auth)/sizeof(*bad_auth);i++)
        assert(cua_driver_create_v1((const uint8_t *)bad_auth[i],strlen(bad_auth[i]),&invalid,NULL)==CUA_DRIVER_STATUS_INVALID_ARGUMENT && !invalid);
    CuaDriverHandle *plain = open_driver("{}");
    bind_session(plain,A,CUA_DRIVER_STATUS_INVALID_ARGUMENT);
    cua_driver_destroy_v1(&plain);
    CuaDriverHandle *driver = open_driver(AUTH);
    CuaDriverSessionHandle *session = NULL;
    cua_driver_session_destroy_v1(NULL);
    assert(cua_driver_session_create_v1(driver,NULL,1,&session,NULL)==CUA_DRIVER_STATUS_NULL_POINTER);
    assert(cua_driver_session_create_v1(driver,NULL,0,NULL,NULL)==CUA_DRIVER_STATUS_NULL_POINTER);
    assert(cua_driver_session_invoke_v1(NULL,NULL,0,NULL,0,NULL,NULL,NULL,NULL)==CUA_DRIVER_STATUS_NULL_POINTER);
    const char *bad[] = {"{}", "[]", REQUEST("  ","lease",1,1), REQUEST("a","b",0,0),
        REQUEST("a","b",61,1), REQUEST("a","b",60,31), REQUEST("a","b",1,2),
        "{\"public_session\":\"a\",\"mode\":\"bounded\",\"ttl_seconds\":12,\"idle_ttl_seconds\":1}",
        "{\"public_session\":\"a\",\"mode\":\"standard\",\"ttl_seconds\":12,\"idle_ttl_seconds\":1,\"unexpected\":1}",
        "{\"public_session\":\"a\",\"mode\":\"standard\",\"ttl_seconds\":12,\"idle_ttl_seconds\":1,\"mode\":\"standard\"}"};
    for (size_t i=0;i<sizeof(bad)/sizeof(*bad);i++) bind_session(driver,bad[i],CUA_DRIVER_STATUS_INVALID_ARGUMENT);
    session = bind_session(driver,A,0);
    bind_session(driver,REQUEST("alpha","lease-b",60,30),1);
    bind_session(driver,REQUEST("beta","lease-a",60,30),1);
    CuaDriverHandle *other = open_driver(AUTH);
    CuaDriverSessionHandle *isolated = bind_session(other,A,0);
    query(session,DISPLAY,0);
    query(session,"{\"metadata_only\":\"display\",\"session\":\"other\"}",0);
    query(session,"{\"metadata_only\":\"display\",\"session\":\"alpha\"}",0);
    cua_driver_session_destroy_v1(&session);
    assert(!session);
    cua_driver_session_destroy_v1(&session);
    session = bind_session(driver,A,0);
    query(isolated,DISPLAY,0);
    query(session,"{\"_session_id\":\"other\",\"metadata_only\":\"display\",\"_transport_session_id\":\"other\"}",0);
    query(session,"{\"session\":\"alpha\",\"metadata_only\":\"display\",\"sess\\u0069on\":\"other\"}",0);
    cua_driver_session_destroy_v1(&isolated);
    cua_driver_destroy_v1(&other);
    CuaDriverSessionHandle *idle = bind_session(driver,REQUEST("idle","",60,1),0);
    CuaDriverSessionHandle *ttl = bind_session(driver,"{\"public_session\":\"ttl\",\"mode\":\"standard\",\"ttl_seconds\":1,\"idle_ttl_seconds\":1}",0);
    usleep(1250000);
    query(idle,DISPLAY,0);
    query(ttl,DISPLAY,0);
    bind_session(driver,REQUEST("idle","fresh",60,30),CUA_DRIVER_STATUS_INVALID_ARGUMENT);
    cua_driver_session_destroy_v1(&idle);
    CuaDriverSessionHandle *fresh = bind_session(driver,REQUEST("idle","fresh",60,30),0);
    bind_session(driver,REQUEST("idle","conflict",60,30),CUA_DRIVER_STATUS_INVALID_ARGUMENT);
    query(fresh,DISPLAY,0);
    cua_driver_session_destroy_v1(&fresh);
    cua_driver_session_destroy_v1(&ttl);
    Completion stop = {.ready=dispatch_semaphore_create(0)};
    CuaDriverOperation *op = NULL;
    assert(!cua_driver_shutdown_v1(driver,complete,&stop,&op,NULL));
    await_result(&stop);
    cua_driver_operation_release_v1(&op);
    bind_session(driver,A,CUA_DRIVER_STATUS_SHUTDOWN);
    query(session,DISPLAY,CUA_DRIVER_STATUS_SHUTDOWN);
    cua_driver_session_destroy_v1(&session);
    cua_driver_destroy_v1(&driver);
}
