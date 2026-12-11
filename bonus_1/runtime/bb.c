#include <stdbool.h>
#include <stdint.h>
#include <inttypes.h>
#include <stdio.h>
#include <stdlib.h>
#ifdef __APPLE__
#include <mach-o/dyld.h>
#endif

/* One instrumented executable; compile this translation unit without coverage. */
static bool *flags, *flags_end;
static const uintptr_t *pcs, *pcs_end;
static int registered;

static void fail(const char *msg) {
    fprintf(stderr, "bb runtime: %s\n", msg);
    abort();
}

static void dump(void) {
    const char *path = getenv("BB_OUT");
    if (!path) return;
    if (!flags || !pcs || pcs_end - pcs != 2 * (flags_end - flags))
        fail("flag and PC tables differ");
    FILE *f = fopen(path, "w");
    if (!f) fail("cannot open BB_OUT");
    uintptr_t slide = 0;
#ifdef __APPLE__
    slide = (uintptr_t)_dyld_get_image_vmaddr_slide(0);
#endif
    fprintf(f, "BB1 %s\n", BB_BUILD);
    uintptr_t entry = 0;
    for (size_t i = 0; i < (size_t)(flags_end - flags); ++i) {
        uintptr_t pc = pcs[2*i];
        if (pcs[2*i + 1] & 1) entry = pc;
        /* LLVM may lower an eliminated blockaddress to 1. Its table slot
           still exists. Attribute that slot to its containing function. */
        if (pc <= 1) pc = entry;
        if (pc <= 1) fail("missing function entry");
        fprintf(f, "%" PRIxPTR " %u\n", pc - slide, flags[i] ? 1u : 0u);
    }
    if (ferror(f) || fclose(f)) fail("incomplete BB_OUT");
}

void __sanitizer_cov_bool_flag_init(bool *start, bool *end) {
    if (start == end) return;
    if (flags && flags != start) fail("instrumented shared library unsupported");
    flags = start;
    flags_end = end;
    if (!registered) {
        if (atexit(dump)) fail("atexit failed");
        registered = 1;
    }
}

void __sanitizer_cov_pcs_init(const uintptr_t *start, const uintptr_t *end) {
    if (start == end) return;
    if (pcs && pcs != start) fail("instrumented shared library unsupported");
    pcs = start;
    pcs_end = end;
}
