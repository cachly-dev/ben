/* End to end through the shared library, as a game would use it: rank, click, rank again, save, load. */
#include "ben_ocdb.h"

#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#define CHECK(ok) \
    do { \
        if (!(ok)) { \
            fprintf(stderr, "%s:%d: %s\n", __FILE__, __LINE__, #ok); \
            exit(1); \
        } \
    } while (0)

static const char *DOCS[] = {
    "Healing potion: restores health slowly over time",
    "Healing potion recipe for the alchemist",
    "Healing spring north of the village restores health",
    "Sword of the north",
    "The village blacksmith sells iron",
};

static ben_t *filled(void) {
    ben_t *b = ben_create();
    CHECK(b);
    for (uint64_t i = 0; i < 5; i++) CHECK(ben_add_doc(b, 100 + i, DOCS[i]) == BEN_OK);
    return b;
}

int main(void) {
    CHECK(ben_abi_version() == BEN_ABI_VERSION);
    CHECK(sizeof(ben_hit) == 16);
    ben_t *b = filled();
    ben_hit h[BEN_MAX_POOL], again[BEN_MAX_POOL];
    uint64_t t = 0;

    /* Search: only documents that share a word. */
    int32_t n = ben_rerank(b, "healing potion", NULL, 0, h, BEN_MAX_POOL, &t);
    CHECK(n == 3 && t != 0);
    for (int i = 1; i < n; i++) CHECK(h[i - 1].score >= h[i].score && isfinite(h[i].score));
    CHECK(ben_save(b, NULL, 0) == 0);

    /* The player prefers the second hit. One click moves it to the top. */
    const uint64_t wanted = h[1].id;
    printf("before: %llu %.2f, %llu %.2f\n", (unsigned long long)h[0].id, h[0].score, (unsigned long long)h[1].id,
           h[1].score);
    CHECK(ben_feedback(b, t, &wanted, 1) == BEN_OK);
    CHECK(ben_feedback(b, t, &wanted, 1) == BEN_ETICKET); /* counts once */
    CHECK(ben_rerank(b, "healing potion", NULL, 0, h, 3, NULL) == 3);
    printf("after:  %llu %.2f, %llu %.2f\n", (unsigned long long)h[0].id, h[0].score, (unsigned long long)h[1].id,
           h[1].score);
    CHECK(h[0].id == wanted);

    /* What was learned survives a restart, bit for bit. */
    int64_t size = ben_save(b, NULL, 0);
    CHECK(size > 0);
    uint8_t *state = malloc((size_t)size);
    CHECK(state && ben_save(b, state, (size_t)size) == size);
    ben_free(b);
    b = filled();
    CHECK(ben_load(b, state, (size_t)size / 2) == BEN_ESTATE);
    CHECK(ben_load(b, state, (size_t)size) == BEN_OK);
    CHECK(ben_rerank(b, "healing potion", NULL, 0, again, 3, NULL) == 3);
    for (int i = 0; i < 3; i++) CHECK(h[i].id == again[i].id && h[i].score == again[i].score);
    free(state);

    ben_free(b);
    ben_free(NULL);
    puts("C: ok");
    return 0;
}
