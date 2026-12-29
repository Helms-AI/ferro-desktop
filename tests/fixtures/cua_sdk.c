#include "cua_driver_abi.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>
#include <unistd.h>

_Static_assert(sizeof(CuaDriverAbiVersion) == 12, "version layout");
_Static_assert(sizeof(CuaDriverBuffer) == 24, "buffer layout");
_Static_assert(sizeof(CuaDriverStatus) == 4, "status layout");

static void release(CuaDriverBuffer *b) {
    assert(b->data && b->capacity >= b->len && b->len > 0);
    cua_driver_buffer_free_v1(b);
    cua_driver_buffer_free_v1(b);
    assert(!b->data && !b->len && !b->capacity);
}

static void invalid(const uint8_t *bytes, size_t count, CuaDriverStatus expected) {
    CuaDriverHandle *handle = (void *)(uintptr_t)3;
    CuaDriverBuffer error = {0};
    assert(cua_driver_create_v1(bytes, count, &handle, &error) == expected);
    assert(!handle);
    release(&error);
}

int main(void) {
    CuaDriverAbiVersion version = {0};
    assert(cua_driver_abi_version_v1(NULL) == CUA_DRIVER_STATUS_NULL_POINTER);
    assert(cua_driver_abi_version_v1(&version) == CUA_DRIVER_STATUS_OK);
    assert(version.struct_size == sizeof(version) && version.major == 1 && version.minor == 1);
    assert(!version.patch && !version.reserved);
    assert(cua_driver_abi_is_compatible_v1(1,0) && cua_driver_abi_is_compatible_v1(1,1));
    assert(!cua_driver_abi_is_compatible_v1(2,0) && !cua_driver_abi_is_compatible_v1(1,2));
    assert(!cua_driver_abi_is_compatible_v1(UINT16_MAX,UINT16_MAX));
    cua_driver_buffer_free_v1(NULL);
    cua_driver_destroy_v1(NULL);
    assert(cua_driver_create_v1(NULL, 0, NULL, NULL) == CUA_DRIVER_STATUS_NULL_POINTER);
    invalid(NULL, 3, CUA_DRIVER_STATUS_NULL_POINTER);
    const char *bad[] = {"{", "{\"extras\":true}", "{\"authorization\":{}}", "null", "\xff", "{}x"};
    for (size_t i = 0; i < sizeof(bad)/sizeof(*bad); i++)
        invalid((const uint8_t *)bad[i], strlen(bad[i]), CUA_DRIVER_STATUS_INVALID_ARGUMENT);
    invalid((const uint8_t *)"{}\0x", 4, CUA_DRIVER_STATUS_INVALID_ARGUMENT);

    CuaDriverHandle *first = NULL, *second = NULL;
    CuaDriverBuffer error = {0}, metadata = {0}, tools = {0};
    assert(!cua_driver_create_v1(NULL, 0, &first, &error) && first && !error.data);
    const uint8_t object[] = {' ', '{', '}', ' ', 'x'};
    assert(!cua_driver_create_v1(object, 4, &second, NULL) && second && first != second);
    bool active = false;
    assert(cua_driver_is_available_v1(NULL, &active, &error) == CUA_DRIVER_STATUS_NULL_POINTER);
    release(&error);
    assert(cua_driver_is_available_v1(first, NULL, NULL) == CUA_DRIVER_STATUS_NULL_POINTER);
    assert(cua_driver_metadata_json_v1(first, NULL, &error) == CUA_DRIVER_STATUS_NULL_POINTER);
    release(&error);
    assert(cua_driver_list_tools_json_v1(NULL, &tools, NULL) == CUA_DRIVER_STATUS_NULL_POINTER);
    assert(!cua_driver_metadata_json_v1(first, &metadata, &error));
    assert(!cua_driver_list_tools_json_v1(first, &tools, &error));
    cua_driver_destroy_v1(&first);
    cua_driver_destroy_v1(&first);
    assert(!first);
    assert(!cua_driver_is_available_v1(second, &active, NULL) && active);
    cua_driver_destroy_v1(&second);
    assert(!second);
    printf("%d\n", getpid());
    fwrite(metadata.data, 1, metadata.len, stdout);
    putchar('\n');
    fwrite(tools.data, 1, tools.len, stdout);
    putchar('\n');
    release(&metadata);
    release(&tools);
    return 0;
}
