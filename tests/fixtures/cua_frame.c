#include "cua_completion.h"

static void invoke(CuaDriverHandle *driver, CuaDriverSessionHandle *session, const char *name, const char *args) {
    Completion response = {.ready=dispatch_semaphore_create(0)};
    CuaDriverOperation *op = NULL;
    CuaDriverStatus status = session ?
        cua_driver_session_invoke_v1(session,(const uint8_t *)name,strlen(name),(const uint8_t *)args,
                                     strlen(args),complete,&response,&op,NULL) :
        cua_driver_invoke_v1(driver,(const uint8_t *)name,strlen(name),(const uint8_t *)args,
                             strlen(args),complete,&response,&op,NULL);
    assert(status==CUA_DRIVER_STATUS_OK && op);
    cua_driver_operation_release_v1(&op);
    assert(!op);
    await_result(&response);
    assert(response.status==CUA_DRIVER_STATUS_OK);
}

int main(int argc, char **argv) {
    const char *name = "set_window_frame";
    if (argc>1 && !strcmp(argv[1],"activate")) {
        name = "bring_to_front";
        argc--;
        argv++;
    }
    if (argc==3 && !strcmp(argv[1],"restricted")) {
        CuaDriverHandle *restricted = NULL;
        assert(!cua_driver_create_v1(NULL,0,&restricted,NULL) && restricted);
        invoke(restricted,NULL,name,argv[2]);
        cua_driver_destroy_v1(&restricted);
        assert(!restricted);
        return 0;
    }
    assert(argc==5);
    const char *options = "{\"authorization\":{\"allowed_modes\":[\"standard\"],"
        "\"compatibility_mode\":\"standard\",\"unrestricted_acknowledged\":false,"
        "\"max_session_ttl_seconds\":60,\"max_idle_ttl_seconds\":30}}";
    const char *request = "{\"public_session\":\"frame-test\",\"transport_session\":\"fixture-owner\","
        "\"mode\":\"standard\",\"ttl_seconds\":60,\"idle_ttl_seconds\":30}";
    CuaDriverHandle *driver = NULL;
    CuaDriverSessionHandle *session = NULL;
    assert(!cua_driver_create_v1((const uint8_t *)options,strlen(options),&driver,NULL));
    assert(!cua_driver_session_create_v1(driver,(const uint8_t *)request,strlen(request),&session,NULL));
    assert(driver && session);
    if (strcmp(argv[1],"direct")==0) invoke(driver,NULL,name,argv[2]);
    else {
        assert(strcmp(argv[1],"session")==0);
        invoke(driver,session,name,argv[2]);
    }
    invoke(driver,session,name,argv[3]);
    invoke(driver,NULL,name,argv[4]);
    cua_driver_session_destroy_v1(&session);
    cua_driver_destroy_v1(&driver);
    assert(!driver && !session);
}
