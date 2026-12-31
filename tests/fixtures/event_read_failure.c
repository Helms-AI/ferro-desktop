/* Test-only link wrapper. Leave the GTK window and the bus untouched. */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

typedef struct _AtspiAccessible AtspiAccessible;
typedef struct _GError GError;
extern char *__real_atspi_accessible_get_role_name(AtspiAccessible *, GError **);
extern void g_free(void *);

char *__wrap_atspi_accessible_get_role_name(AtspiAccessible *node, GError **error) {
    char *name = __real_atspi_accessible_get_role_name(node, error);
    const char *mode = getenv("FIXTURE_READ_ERROR");
    if (name == NULL || mode == NULL || strcmp(name, "application") != 0) return name;
    static unsigned sample;
    ++sample;
    fprintf(stderr, "sample %u\n", sample);
    if (strcmp(mode, "always") == 0 ||
        (strcmp(mode, "initial") == 0 && sample == 1) ||
        (strcmp(mode, "later") == 0 && sample == 2)) {
        g_free(name);
        return NULL;
    }
    return name;
}

/* Advance only the test driver's deadline clock after a selected AT-SPI call. */
#include <stdint.h>
typedef struct _AtspiText AtspiText;
typedef struct _GHashTable GHashTable;
extern GHashTable *__real_atspi_text_get_attribute_run(AtspiText *, int, int, int *, int *, GError **);
extern int64_t __real_g_get_monotonic_time(void);
static int expired;

int64_t __wrap_g_get_monotonic_time(void) {
    return __real_g_get_monotonic_time() + (expired ? 6000000 : 0);
}

GHashTable *__wrap_atspi_text_get_attribute_run(AtspiText *text, int offset, int defaults,
                                               int *start, int *end, GError **error) {
    const char *mode = getenv("FIXTURE_STYLE_ERROR");
    if (mode != NULL) {
        fprintf(stderr, "style offset %d\n", offset);
        if ((offset == 0 && strcmp(mode, "early") == 0) ||
            (offset == 5 && strcmp(mode, "late") == 0)) {
            expired = 1;
            return NULL;
        }
        if (offset == 5 && strcmp(mode, "unavailable") == 0) return NULL;
        if (offset == 5 && strcmp(mode, "late-success") == 0) expired = 1;
    }
    return __real_atspi_text_get_attribute_run(text, offset, defaults, start, end, error);
}
