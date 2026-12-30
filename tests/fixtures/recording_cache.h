#ifndef FERRO_RECORDING_CACHE_H
#define FERRO_RECORDING_CACHE_H
#include <stddef.h>
#include <string.h>
#include <unistd.h>

/* Each recorder runs inside its own temporary directory. */
size_t fixtureCache(int key, char *buffer, size_t length) {
    if (key != 65538 || !buffer || !length || !getcwd(buffer,length)) return 0;
    size_t count=strlen(buffer);
    if (count+2>length) return 0;
    buffer[count]='/';
    buffer[count+1]=0;
    return count+2;
}
#endif
