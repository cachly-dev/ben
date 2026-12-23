// Ben for C++17: owns the handle, takes and returns standard types. Header only, no exceptions, no RTTI.
#pragma once

#include "ben_ocdb.h"

#include <memory>
#include <string>
#include <vector>

namespace ben {

struct Ranking {
    std::vector<ben_hit> hits; // best first
    uint64_t ticket = 0;       // for Ben::feedback, once
    int32_t error = BEN_OK;
};

class Ben {
public:
    // False if the library is missing something or has another version. Check it once after construction.
    explicit operator bool() const { return h_ && ben_abi_version() == BEN_ABI_VERSION; }

    // All functions return BEN_OK or a negative BEN_E* code, feedback also BEN_RESET.
    int32_t add(uint64_t id, const std::string &utf8) { return ben_add_doc(h_.get(), id, utf8.c_str()); }

    // Best k of all documents. Not an overload of rerank: `{7}` would be taken for k.
    Ranking search(const std::string &query, size_t k = 10) { return run(query, nullptr, 0, k); }

    // Orders exactly these documents, at most BEN_MAX_POOL.
    Ranking rerank(const std::string &query, const std::vector<uint64_t> &candidates, size_t k = 10) {
        // data() of an empty vector may be null, which would mean "all documents".
        return candidates.empty() ? Ranking{} : run(query, candidates.data(), candidates.size(), k);
    }

    int32_t feedback(const Ranking &r, const std::vector<uint64_t> &helped) {
        return ben_feedback(h_.get(), r.ticket, helped.data(), helped.size());
    }

    // Empty if nothing was learned.
    std::vector<uint8_t> save() {
        std::vector<uint8_t> state(size(ben_save(h_.get(), nullptr, 0)));
        state.resize(size(ben_save(h_.get(), state.data(), state.size())));
        return state;
    }

    int32_t load(const std::vector<uint8_t> &state) { return ben_load(h_.get(), state.data(), state.size()); }

private:
    static size_t size(int64_t n) { return n > 0 ? static_cast<size_t>(n) : 0; }

    Ranking run(const std::string &query, const uint64_t *ids, size_t n, size_t k) {
        Ranking r;
        r.hits.resize(k < BEN_MAX_POOL ? k : BEN_MAX_POOL);
        const int32_t got = ben_rerank(h_.get(), query.c_str(), ids, n, r.hits.data(), r.hits.size(), &r.ticket);
        r.hits.resize(size(got));
        r.error = got < 0 ? got : BEN_OK;
        return r;
    }

    struct Free {
        void operator()(ben_t *h) const { ben_free(h); }
    };
    std::unique_ptr<ben_t, Free> h_{ben_create()};
};

} // namespace ben
