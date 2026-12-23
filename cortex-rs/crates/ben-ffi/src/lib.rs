//! C ABI of Ben, see `include/ben_ocdb.h`. The header is the contract; this crate turns pointers into references,
//! catches panics and keeps the documents. Everything that ranks or learns is in `cortex-ltr`.
//!
//! The documents are held here and not in `opencachedb-hot`: its rows are usage events, it needs a data folder, Arrow,
//! Parquet and Unix file calls, and so it runs on no Windows PC and no console.
#![deny(unsafe_op_in_unsafe_fn)]
#![warn(clippy::undocumented_unsafe_blocks)]

use std::collections::{HashMap, VecDeque};
use std::ffi::{c_char, CStr};
use std::panic::{catch_unwind, AssertUnwindSafe};
use std::sync::Mutex;

use cortex_ltr::{
    Associations, Brains, Corpus, Feedback, FusionScratch, OnlineParams, Pool, Scratch, UnitMeta, N_FEATURES, N_FUSION,
};

pub const ABI_VERSION: u32 = 1;
pub const MAX_POOL: usize = 50;
pub const MAX_TEXT: usize = 1024 * 1024;
pub const TICKETS: usize = 8;

pub const OK: i32 = 0;
pub const RESET: i32 = 1;
pub const E_ARG: i32 = -1;
pub const E_UTF8: i32 = -2;
pub const E_TOO_BIG: i32 = -3;
pub const E_ID: i32 = -4;
pub const E_TICKET: i32 = -5;
pub const E_NOTHING: i32 = -6;
pub const E_STATE: i32 = -7;
pub const E_PANIC: i32 = -8;

/// `ben_hit`.
#[repr(C)]
#[derive(Debug, Clone, Copy, Default, PartialEq)]
pub struct Hit {
    pub id: u64,
    pub score: f32,
}

/// A ranking that may still get feedback. Keeps the features, so documents may change in between.
struct Past {
    ticket: u64,
    /// Candidates in the order of the rows of `x`.
    ids: Vec<u64>,
    /// Rows that were returned to the caller.
    shown: Vec<usize>,
    x: Vec<f32>,
    words: Associations,
}

struct Engine {
    docs: Vec<(u64, String)>,
    place: HashMap<u64, u32>,
    corpus: Corpus,
    /// A text was replaced. `Corpus` can only grow, so it is built again before the next use.
    stale: bool,
    brains: Brains,
    scratch: Scratch,
    fusion: FusionScratch,
    past: VecDeque<Past>,
    tickets: u64,
}

/// A handle holds exactly one learner. The name is part of the saved state: changing it makes old states unreadable.
const BRAIN: &str = "ben-ffi";

fn push(corpus: &mut Corpus, place: u32, text: &str) {
    // Every document is its own session, as in `api/internal/ben`: two documents are not neighbours in a conversation.
    let meta = UnitMeta {
        session: place,
        ..UnitMeta::default()
    };
    corpus.push(text, meta);
}

impl Engine {
    fn new() -> Option<Engine> {
        Some(Engine {
            docs: Vec::new(),
            place: HashMap::new(),
            corpus: Corpus::new(),
            stale: false,
            brains: Brains::with_ben(OnlineParams::default()).ok()?,
            scratch: Scratch::default(),
            fusion: FusionScratch::default(),
            past: VecDeque::new(),
            tickets: 0,
        })
    }

    fn add(&mut self, id: u64, text: &str) -> Result<i32, i32> {
        if let Some(&at) = self.place.get(&id) {
            let old = &mut self.docs[at as usize].1;
            if old != text {
                *old = text.to_owned();
                self.stale = true;
            }
            return Ok(OK);
        }
        let at = u32::try_from(self.docs.len()).map_err(|_| E_ARG)?;
        if !self.stale {
            push(&mut self.corpus, at, text);
        }
        self.docs.push((id, text.to_owned()));
        self.place.insert(id, at);
        Ok(OK)
    }

    fn rerank(
        &mut self,
        query: &str,
        ids: Option<&[u64]>,
        out: &mut [Hit],
        remember: bool,
    ) -> Result<(usize, u64), i32> {
        if self.stale {
            let mut fresh = Corpus::new();
            (0..).zip(&self.docs).for_each(|(i, d)| push(&mut fresh, i, &d.1));
            self.corpus = fresh;
            // Buffers sized for the old word numbers.
            (self.scratch, self.fusion) = Default::default();
            self.stale = false;
        }
        let units = match ids {
            None => None,
            Some(ids) => {
                let mut units: Vec<u32> = Vec::with_capacity(ids.len());
                for id in ids {
                    let &u = self.place.get(id).ok_or(E_ID)?;
                    if !units.contains(&u) {
                        units.push(u);
                    }
                }
                Some(units)
            }
        };
        let cands = self.corpus.retrieve(query, units.as_deref(), MAX_POOL);
        let mut lexical = Vec::new();
        self.corpus.features(query, &cands, &mut self.scratch, &mut lexical);
        let fusion = self
            .corpus
            .fusion(query, &cands, &mut self.fusion)
            .map_err(|_| E_PANIC)?;
        let rows = lexical.as_chunks::<N_FEATURES>().0.iter().zip(fusion.as_chunks::<N_FUSION>().0);
        let x: Vec<f32> = rows.flat_map(|(a, b)| a.iter().chain(b).copied()).collect();
        let mut words = Associations::default();
        self.corpus.associations(query, &cands, &mut words);
        let mut scores = Vec::new();
        let pool = Pool { x: &x, words: &words };
        self.brains.score(BRAIN, &pool, &mut scores).map_err(|_| E_PANIC)?;

        let mut order: Vec<usize> = (0..cands.len()).collect();
        order.sort_by(|&a, &b| scores[b].total_cmp(&scores[a]));
        order.truncate(out.len());
        let ids: Vec<u64> = cands.iter().map(|c| self.docs[c.unit as usize].0).collect();
        for (o, &i) in out.iter_mut().zip(&order) {
            *o = Hit {
                id: ids[i],
                score: scores[i],
            };
        }
        let n = order.len();
        if remember {
            self.tickets += 1;
            if self.past.len() == TICKETS {
                self.past.pop_front();
            }
            self.past.push_back(Past {
                ticket: self.tickets,
                ids,
                shown: order,
                x,
                words,
            });
        }
        Ok((n, self.tickets))
    }

    fn feedback(&mut self, ticket: u64, helped: &[u64]) -> Result<i32, i32> {
        let at = self.past.iter().position(|p| p.ticket == ticket).ok_or(E_TICKET)?;
        let p = &self.past[at];
        let row = |id: &u64| p.ids.iter().position(|x| x == id).ok_or(E_ID);
        let helped = helped.iter().map(row).collect::<Result<Vec<_>, _>>()?;
        if p.shown.iter().all(|i| helped.contains(i)) {
            return Err(E_NOTHING);
        }
        let fb = Feedback {
            helped: &helped,
            shown: &p.shown,
        };
        let pool = Pool {
            x: &p.x,
            words: &p.words,
        };
        let done = self.brains.update(BRAIN, &pool, &fb).map_err(|_| E_PANIC)?;
        self.past.remove(at);
        Ok(if done.rolled_back { RESET } else { OK })
    }
}

/// `ben_t`.
pub struct Ben(Mutex<Engine>);

/// Runs `f` on the engine. After a panic the lock stays poisoned, so a half-changed engine is never used again.
fn with(ben: Option<&Ben>, f: impl FnOnce(&mut Engine) -> Result<i64, i32>) -> i64 {
    let Some(ben) = ben else { return E_ARG.into() };
    let run = AssertUnwindSafe(|| match ben.0.lock() {
        Ok(mut e) => f(&mut e),
        Err(_) => Err(E_PANIC),
    });
    catch_unwind(run).unwrap_or(Err(E_PANIC)).unwrap_or_else(i64::from)
}

/// # Safety
/// `p` is null or points to a string that ends with a zero byte and does not change during `'a`.
unsafe fn text<'a>(p: *const c_char) -> Result<&'a str, i32> {
    if p.is_null() {
        return Err(E_ARG);
    }
    // SAFETY: not null, and the caller promises the rest.
    let s = unsafe { CStr::from_ptr(p) };
    if s.count_bytes() > MAX_TEXT {
        return Err(E_TOO_BIG);
    }
    s.to_str().map_err(|_| E_UTF8)
}

/// # Safety
/// `p` is null or valid for reading `n` values that do not change during `'a`.
unsafe fn list<'a, T>(p: *const T, n: usize, most: usize) -> Result<&'a [T], i32> {
    if p.is_null() || !p.is_aligned() || n > most {
        return Err(E_ARG);
    }
    // SAFETY: not null, aligned and short enough; the caller promises the rest.
    Ok(unsafe { std::slice::from_raw_parts(p, n) })
}

#[no_mangle]
pub extern "C" fn ben_abi_version() -> u32 {
    ABI_VERSION
}

#[no_mangle]
pub extern "C" fn ben_create() -> *mut Ben {
    match catch_unwind(Engine::new) {
        Ok(Some(e)) => Box::into_raw(Box::new(Ben(Mutex::new(e)))),
        _ => std::ptr::null_mut(),
    }
}

/// # Safety
/// `ben` is null or comes from [`ben_create`], was not freed and is not in use.
#[no_mangle]
pub unsafe extern "C" fn ben_free(ben: *mut Ben) {
    if !ben.is_null() {
        // SAFETY: made by `Box::into_raw` in `ben_create`; the caller promises that nobody uses it any more.
        let ben = unsafe { Box::from_raw(ben) };
        let _ = catch_unwind(AssertUnwindSafe(|| drop(ben)));
    }
}

/// # Safety
/// `ben` is null or a live handle, `text` null or a string that ends with a zero byte.
#[no_mangle]
pub unsafe extern "C" fn ben_add_doc(ben: *mut Ben, id: u64, text: *const c_char) -> i32 {
    // SAFETY: null or live, and only shared references exist: the engine is behind a lock.
    let ben = unsafe { ben.as_ref() };
    // SAFETY: promised by the caller.
    let text = unsafe { self::text(text) };
    with(ben, |e| e.add(id, text?).map(i64::from)) as i32
}

/// # Safety
/// `ben` is null or a live handle, `query` null or a string that ends with a zero byte, `candidates` null or valid for
/// `n_candidates` values, `out` null or valid for writing `k` hits, `ticket` null or valid for writing.
#[no_mangle]
pub unsafe extern "C" fn ben_rerank(
    ben: *mut Ben,
    query: *const c_char,
    candidates: *const u64,
    n_candidates: usize,
    out: *mut Hit,
    k: usize,
    ticket: *mut u64,
) -> i32 {
    // SAFETY: as in `ben_add_doc`.
    let ben = unsafe { ben.as_ref() };
    if out.is_null() || !out.is_aligned() || k == 0 || !ticket.is_null() && !ticket.is_aligned() {
        return E_ARG;
    }
    let ids = if candidates.is_null() {
        if n_candidates > 0 {
            return E_ARG;
        }
        Ok(None)
    } else {
        // SAFETY: promised by the caller.
        unsafe { list(candidates, n_candidates, MAX_POOL) }.map(Some)
    };
    // SAFETY: promised by the caller.
    let query = unsafe { text(query) };
    // The memory of the caller may be uninitialised, so results go through a buffer of our own.
    let mut hits = [Hit::default(); MAX_POOL];
    let mut number = 0;
    let n = with(ben, |e| {
        let (n, t) = e.rerank(query?, ids?, &mut hits[..k.min(MAX_POOL)], !ticket.is_null())?;
        number = t;
        Ok(n as i64)
    });
    if n >= 0 {
        // SAFETY: `n <= k` hits fit; both pointers were checked for null and alignment.
        unsafe {
            out.copy_from_nonoverlapping(hits.as_ptr(), n as usize);
            if !ticket.is_null() {
                ticket.write(number);
            }
        }
    }
    n as i32
}

/// # Safety
/// `ben` is null or a live handle, `helped` null or valid for `n_helped` values.
#[no_mangle]
pub unsafe extern "C" fn ben_feedback(ben: *mut Ben, ticket: u64, helped: *const u64, n_helped: usize) -> i32 {
    // SAFETY: as in `ben_add_doc`.
    let ben = unsafe { ben.as_ref() };
    // SAFETY: promised by the caller.
    let helped = unsafe { list(helped, n_helped, MAX_POOL) };
    with(ben, |e| match helped? {
        [] => Err(E_ARG),
        helped => e.feedback(ticket, helped).map(i64::from),
    }) as i32
}

/// # Safety
/// `ben` is null or a live handle, `buffer` null or valid for writing `capacity` bytes.
#[no_mangle]
pub unsafe extern "C" fn ben_save(ben: *mut Ben, buffer: *mut u8, capacity: usize) -> i64 {
    // SAFETY: as in `ben_add_doc`.
    let ben = unsafe { ben.as_ref() };
    let mut state = String::new();
    let n = with(ben, |e| {
        state = e.brains.export(BRAIN).unwrap_or_default();
        Ok(state.len() as i64)
    });
    if n > 0 && !buffer.is_null() && capacity >= state.len() {
        // SAFETY: not null and large enough; a fresh `String` does not overlap memory of the caller.
        unsafe { buffer.copy_from_nonoverlapping(state.as_ptr(), state.len()) };
    }
    n
}

/// # Safety
/// `ben` is null or a live handle, `state` null or valid for `length` bytes.
#[no_mangle]
pub unsafe extern "C" fn ben_load(ben: *mut Ben, state: *const u8, length: usize) -> i32 {
    // SAFETY: as in `ben_add_doc`.
    let ben = unsafe { ben.as_ref() };
    // SAFETY: promised by the caller.
    let state = unsafe { list(state, length, MAX_TEXT) };
    with(ben, |e| {
        let s = std::str::from_utf8(state?).map_err(|_| E_STATE)?;
        e.brains.import(BRAIN, s).map_err(|_| E_STATE)?;
        Ok(OK.into())
    }) as i32
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn a_panic_becomes_a_code_and_disables_the_handle() {
        let ben = ben_create();
        // SAFETY: a live handle.
        let r = unsafe { ben.as_ref() };
        assert_eq!(with(r, |_| panic!("on purpose")), E_PANIC.into());
        // SAFETY: a live handle and valid strings, freed once.
        unsafe {
            assert_eq!(ben_add_doc(ben, 1, c"a".as_ptr()), E_PANIC);
            ben_free(ben);
        }
    }
}
