/* Only linked into the Windows cursor regression executable. */
#include <stdint.h>

typedef struct CursorPoint {
    int32_t x;
    int32_t y;
} CursorPoint;

int GetCursorPos(CursorPoint *point) {
    point->x = -1920;
    point->y = -45;
    return 1;
}
