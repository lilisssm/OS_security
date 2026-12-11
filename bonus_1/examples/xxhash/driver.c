#include "xxhash.h"
#include <assert.h>
#include <string.h>

int main(int argc, char **argv) {
    if (argc != 2) return 2;
    const char *input = argv[1];
    size_t size = strlen(input);
    XXH32_hash_t direct = XXH32(input, size, 0);
    XXH32_state_t *state = XXH32_createState();
    assert(state && XXH32_reset(state, 0) == XXH_OK);
    size_t split = size / 2;
    assert(XXH32_update(state, input, split) == XXH_OK);
    assert(XXH32_update(state, input + split, size - split) == XXH_OK);
    assert(XXH32_digest(state) == direct);
    if (size == 0) assert(direct == 0x02cc5d05U);
    XXH32_freeState(state);
    return 0;
}
