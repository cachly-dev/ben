"""Ben for Python: documents in memory, search and reranking, learning from feedback.

One file, standard library only. Put the shared library next to it or set BEN_OCDB_LIB to its path.

    with Ben() as ben:
        ben.add(1, "Restart the payment gateway with the drain flag")
        ranking = ben.rerank("payment gateway hangs", k=5)
        ben.feedback(ranking, helped=[1])
"""

import ctypes as C
import os
import sys
from pathlib import Path

ABI_VERSION = 1
ERRORS = {
    -1: "invalid argument",
    -2: "text is not UTF-8",
    -3: "text is longer than 1 MiB",
    -4: "unknown document id",
    -5: "ranking unknown, already used or too old",
    -6: "nothing to compare: no shown document was less helpful",
    -7: "not a state of this version, or damaged",
    -8: "internal error, the handle is unusable",
}


class BenError(Exception):
    def __init__(self, code):
        super().__init__(ERRORS.get(code, f"error {code}"))
        self.code = code


class _Hit(C.Structure):
    _fields_ = [("id", C.c_uint64), ("score", C.c_float)]


def _load():
    name = {"win32": "ben_ocdb.dll", "darwin": "libben_ocdb.dylib"}.get(sys.platform, "libben_ocdb.so")
    lib = C.CDLL(os.environ.get("BEN_OCDB_LIB") or str(Path(__file__).resolve().with_name(name)))
    ids = C.POINTER(C.c_uint64)
    for f, result, *args in [
        ("ben_abi_version", C.c_uint32),
        ("ben_create", C.c_void_p),
        ("ben_free", None, C.c_void_p),
        ("ben_add_doc", C.c_int32, C.c_void_p, C.c_uint64, C.c_char_p),
        ("ben_rerank", C.c_int32, C.c_void_p, C.c_char_p, ids, C.c_size_t, C.POINTER(_Hit), C.c_size_t, ids),
        ("ben_feedback", C.c_int32, C.c_void_p, C.c_uint64, ids, C.c_size_t),
        ("ben_save", C.c_int64, C.c_void_p, C.c_char_p, C.c_size_t),
        ("ben_load", C.c_int32, C.c_void_p, C.c_char_p, C.c_size_t),
    ]:
        getattr(lib, f).restype, getattr(lib, f).argtypes = result, args
    if lib.ben_abi_version() != ABI_VERSION:
        raise ImportError(f"library has ABI {lib.ben_abi_version()}, this file needs {ABI_VERSION}")
    return lib


_lib = _load()


def _check(code):
    if code < 0:
        raise BenError(code)
    return code


def _text(s):
    b = s.encode()
    if b"\0" in b:  # C would silently stop reading here
        raise ValueError("text contains a zero byte")
    return b


class Ranking(list):
    """List of (id, score), best first. Hand it to Ben.feedback, once."""

    ticket = 0


class Ben:
    def __init__(self):
        self._h = _lib.ben_create()
        if not self._h:
            raise MemoryError("ben_create failed")

    def close(self):
        h, self._h = self._h, None
        _lib.ben_free(h)

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.close()

    def __del__(self):
        if getattr(self, "_h", None):
            self.close()

    def add(self, doc_id, text):
        """Adds a document or replaces the one with this id."""
        _check(_lib.ben_add_doc(self._h, doc_id, _text(text)))

    def rerank(self, query, candidates=None, k=10):
        """Best k documents. Without candidates: search in all; with (at most 50 ids): order exactly these."""
        k = min(k, 50)
        out, ticket = (_Hit * max(k, 1))(), C.c_uint64()
        ids = None if candidates is None else (C.c_uint64 * len(candidates))(*candidates)
        n = _check(_lib.ben_rerank(self._h, _text(query), ids, len(ids or ()), out, k, C.byref(ticket)))
        r = Ranking((h.id, h.score) for h in out[:n])
        r.ticket = ticket.value
        return r

    def feedback(self, ranking, helped):
        """Learns that the ids in helped were better than the rest of the ranking.

        True: learned. False: feedback contradicted itself for so long that all learning was dropped."""
        ids = (C.c_uint64 * len(helped))(*helped)
        return _check(_lib.ben_feedback(self._h, ranking.ticket, ids, len(ids))) == 0

    def save(self):
        """What was learned, as bytes. Empty if nothing was."""
        n = _check(_lib.ben_save(self._h, None, 0))
        buf = C.create_string_buffer(max(n, 1))
        n = _check(_lib.ben_save(self._h, buf, n))
        return buf.raw[:n]

    def load(self, state):
        _check(_lib.ben_load(self._h, state, len(state)))
