#include "ben.hpp"

#include <cstdio>
#include <cstdlib>

static void check(bool ok, const char *what) {
    if (!ok) std::fprintf(stderr, "FAILED: %s\n", what), std::exit(1);
}

int main() {
    ben::Ben b;
    check(bool(b), "library loads");
    check(b.add(1, "Healing potion: restores health slowly over time") == BEN_OK, "add");
    check(b.add(2, "Healing potion recipe for the alchemist") == BEN_OK, "add");
    ben::Ranking r = b.search("healing potion");
    check(r.hits.size() == 2, "both found");
    const uint64_t wanted = r.hits[1].id;
    check(b.feedback(r, {wanted}) == BEN_OK, "feedback");
    check(b.search("healing potion").hits[0].id == wanted, "learned");
    check(b.rerank("healing potion", std::vector<uint64_t>{}).hits.empty(), "no candidates, no hits");
    check(b.rerank("x", {7}).error == BEN_EID, "unknown id");
    ben::Ben c = std::move(b);
    check(c.load(c.save()) == BEN_OK, "state");
    check(!b, "moved from");
    std::puts("C++: ok");
}
