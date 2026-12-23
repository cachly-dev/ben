/* Ben: documents in memory, search and reranking, learning from feedback.
 *
 * Runs in your process. Opens no file and no socket, starts no thread.
 *
 * - Strings are UTF-8 and end with a zero byte.
 * - Functions return a negative BEN_E* code on failure and then change nothing. They never unwind into the caller.
 * - One handle may be used from several threads; calls wait for each other. ben_free must be the last call.
 * - The documents live in memory only. What Ben learned can be stored with ben_save.
 */
#ifndef BEN_OCDB_H
#define BEN_OCDB_H

#include <stddef.h>
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

/* Raised when existing callers would break. Compare it with ben_abi_version() after loading the library. */
#define BEN_ABI_VERSION 1

#define BEN_MAX_POOL 50             /* candidates per ben_rerank */
#define BEN_MAX_TEXT (1024 * 1024)  /* bytes of a document or query, without the zero byte */
#define BEN_TICKETS 8               /* the last rankings a handle remembers for ben_feedback */

#define BEN_OK 0
#define BEN_RESET 1       /* ben_feedback: the feedback contradicted itself for so long that all learning was dropped */
#define BEN_EARG (-1)     /* null pointer, or a number out of range */
#define BEN_EUTF8 (-2)    /* text is not UTF-8 */
#define BEN_ETOOBIG (-3)  /* text longer than BEN_MAX_TEXT */
#define BEN_EID (-4)      /* unknown document, or one that was not a candidate of this ranking */
#define BEN_ETICKET (-5)  /* ticket unknown, already used or too old */
#define BEN_ENOTHING (-6) /* nothing to compare: the feedback names no shown document as less helpful */
#define BEN_ESTATE (-7)   /* not a state from ben_save of this version */
#define BEN_EPANIC (-8)   /* bug in the library. The handle only returns this code from now on; free it */

typedef struct ben_t ben_t;

typedef struct ben_hit {
    uint64_t id;
    float score; /* orders the hits of ONE call. Not a probability, not comparable between calls */
} ben_hit;

uint32_t ben_abi_version(void);

/* NULL on failure. */
ben_t *ben_create(void);

/* NULL is allowed. */
void ben_free(ben_t *ben);

/* Adds a document, or replaces the one with this id. After a replacement the next ben_rerank reads all texts again. */
int32_t ben_add_doc(ben_t *ben, uint64_t id, const char *text);

/* Writes the best hits to `out`, best first, and returns how many (at most `k`).
 *
 * candidates == NULL: searches all documents. Only those with at least one identical word can be found.
 * candidates != NULL: orders exactly these n_candidates (0 to BEN_MAX_POOL) documents, matching or not. Ids given
 *                     twice count once.
 *
 * `ticket` may be NULL. Otherwise it receives the number that ben_feedback needs. */
int32_t ben_rerank(ben_t *ben, const char *query, const uint64_t *candidates, size_t n_candidates, ben_hit *out,
                   size_t k, uint64_t *ticket);

/* Learns that the `helped` documents (clicked, chosen, rewarded) were better than the other hits returned by that
 * ben_rerank. A helpful document may also be a candidate that was not among the first k. A ticket works once.
 * Returns BEN_OK or BEN_RESET.
 *
 * Learning is bounded on purpose, so that wrong clicks cannot ruin the ranking: it moves a score by less than 1 point
 * at first and by less than 4 once it has proven itself. It decides between similar documents. It never lifts one that
 * shares no word with the query above one that matches well; add the players' words to the text instead. */
int32_t ben_feedback(ben_t *ben, uint64_t ticket, const uint64_t *helped, size_t n_helped);

/* What was learned, about 62 KB. Returns the size in bytes, 0 if nothing was learned. Writes only if `capacity`
 * is large enough, so ask first with (ben, NULL, 0). Contains no texts, but numbers derived from them. */
int64_t ben_save(ben_t *ben, uint8_t *buffer, size_t capacity);

/* Replaces what was learned by the output of ben_save. Damaged input is refused. */
int32_t ben_load(ben_t *ben, const uint8_t *state, size_t length);

#ifdef __cplusplus
}
#endif
#endif
