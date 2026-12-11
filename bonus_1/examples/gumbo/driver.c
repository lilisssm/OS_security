#include "ascii.h"
#include <assert.h>
#include <string.h>

int main(int argc, char **argv) {
    if (argc != 2) return 2;
    if (strcmp(argv[1], "equal") == 0) {
        assert(gumbo_ascii_strcasecmp("AbC", "aBc") == 0);
        assert(gumbo_ascii_strncasecmp("Camel", "CAMera", 3) == 0);
    } else {
        assert(gumbo_ascii_strcasecmp("abc", "abD") < 0);
        assert(gumbo_ascii_strncasecmp("", "x", 1) < 0);
        assert(gumbo_ascii_strncasecmp("a", "B", 1) < 0);
    }
    return 0;
}
