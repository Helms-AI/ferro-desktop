#include "cua_completion.h"

static void inspect(CuaDriverHandle *driver, CuaDriverSessionHandle *session, const char *name, const char *args) {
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

static CuaDriverSessionHandle *authorize(CuaDriverHandle *driver, const char *request) {
    CuaDriverSessionHandle *session = NULL;
    assert(!cua_driver_session_create_v1(driver,(const uint8_t *)request,strlen(request),&session,NULL));
    assert(session);
    return session;
}

int main(int argc, char **argv) {
    assert(argc == 2);
    const char *name = argv[1];
    const char *options = "{\"authorization\":{\"allowed_modes\":[\"standard\"],"
        "\"compatibility_mode\":\"standard\",\"unrestricted_acknowledged\":false,"
        "\"max_session_ttl_seconds\":60,\"max_idle_ttl_seconds\":30}}";
    CuaDriverHandle *driver = NULL;
    assert(!cua_driver_create_v1((const uint8_t *)options,strlen(options),&driver,NULL));
    CuaDriverSessionHandle *first = authorize(driver,
        "{\"public_session\":\"first\",\"transport_session\":\"private-a\","
        "\"mode\":\"standard\",\"ttl_seconds\":60,\"idle_ttl_seconds\":30}");
    CuaDriverSessionHandle *second = authorize(driver,
        "{\"public_session\":\"second\",\"transport_session\":\"private-b\","
        "\"mode\":\"standard\",\"ttl_seconds\":60,\"idle_ttl_seconds\":30}");
    if (strcmp(name,"list_windows")==0) {
        inspect(driver,NULL,name,"  {\"pid\":2147483647,\"session\":\"unbound\"}  ");
        inspect(driver,NULL,name,"{\"pid\":2147483647,\"session\":\"\"}");
        inspect(driver,NULL,name,"{\"pid\":2147483647,\"session\":\"first\"}");
        inspect(driver,NULL,name,"{\"pid\":2147483647,\"session\":3}");
        inspect(driver,first,name,"{\"pid\":2147483647,\"session\":\"first\"}");
        inspect(driver,first,name,"{\"pid\":2147483647,\"session\":\"second\"}");
        cua_driver_session_destroy_v1(&second);
        cua_driver_session_destroy_v1(&first);
        cua_driver_destroy_v1(&driver);
        assert(!first && !second && !driver);
        return 0;
    }
    inspect(driver,NULL,name,"{}");
    inspect(driver,first,name,"{}");
    inspect(driver,second,name,"{\"limit\":1,\"cursor\":null}");
    inspect(driver,first,name,"{\"session\":\"second\"}");
    inspect(driver,second,name,"{\"limit\":0}");
    inspect(driver,second,name,"{\"limit\":101}");
    inspect(driver,second,name,"{\"cursor\":\"bad\"}");
    inspect(driver,first,name,"{\"limit\":\"5\"}");
    inspect(driver,second,name,"{\"cursor\":1}");
    cua_driver_session_destroy_v1(&second);
    inspect(driver,first,name,"{\"limit\":100}");
    inspect(driver,NULL,name,"{\"session\":\"first\"}");
    inspect(driver,NULL,name,"{\"session\":3}");
    inspect(driver,first,name,"{\"cursor\":\"o:0\"}");
    inspect(driver,first,name,"{\"cursor\":\"o:1\"}");
    inspect(driver,first,name,"{\"cursor\":\"o:18446744073709551615\"}");
    inspect(driver,first,name,"{\"cursor\":\"o:18446744073709551616\"}");
    cua_driver_session_destroy_v1(&first);
    cua_driver_destroy_v1(&driver);
    assert(!first && !second && !driver);
}
