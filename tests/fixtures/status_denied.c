#include <stdint.h>
#include <stdlib.h>

/* This test provider only denies access. A status read must never change
 * the host process file creation mask, even temporarily on a worker thread. */
uint8_t fixtureAXIsProcessTrusted(void) { return 0; }
uint16_t fixture_umask(uint16_t mask) { (void)mask; abort(); }
