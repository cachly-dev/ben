//! The contract of `include/ben_ocdb.h`, called the way C calls it.
use ben_ocdb::*;
use std::ffi::CString;
use std::ptr::{null, null_mut};

struct Handle(*mut Ben);
// SAFETY: the header allows calls from several threads.
unsafe impl Sync for Handle {}

impl Drop for Handle {
    fn drop(&mut self) {
        // SAFETY: from `ben_create`, freed once.
        unsafe { ben_free(self.0) }
    }
}

impl Handle {
    fn new(docs: &[(u64, &str)]) -> Handle {
        let h = Handle(ben_create());
        assert!(!h.0.is_null());
        docs.iter().for_each(|(id, t)| assert_eq!(h.add(*id, t), OK));
        h
    }
    fn add(&self, id: u64, text: &str) -> i32 {
        let t = CString::new(text).unwrap();
        // SAFETY: a live handle and a valid string.
        unsafe { ben_add_doc(self.0, id, t.as_ptr()) }
    }
    fn rerank(&self, query: &str, ids: Option<&[u64]>, k: usize) -> Result<(Vec<Hit>, u64), i32> {
        let q = CString::new(query).unwrap();
        let (mut out, mut ticket) = (vec![Hit::default(); k], 0);
        let (p, n) = ids.map_or((null(), 0), |i| (i.as_ptr(), i.len()));
        // SAFETY: a live handle, valid buffers of the given sizes.
        let n = unsafe { ben_rerank(self.0, q.as_ptr(), p, n, out.as_mut_ptr(), k, &mut ticket) };
        out.truncate(usize::try_from(n).map_err(|_| n)?);
        Ok((out, ticket))
    }
    fn ids(&self, query: &str, ids: Option<&[u64]>) -> Vec<u64> {
        self.rerank(query, ids, 50).unwrap().0.iter().map(|h| h.id).collect()
    }
    fn feedback(&self, ticket: u64, helped: &[u64]) -> i32 {
        // SAFETY: a live handle and a valid list.
        unsafe { ben_feedback(self.0, ticket, helped.as_ptr(), helped.len()) }
    }
    fn save(&self) -> Vec<u8> {
        // SAFETY: a live handle; the buffer is as large as stated.
        unsafe {
            let mut b = vec![0; ben_save(self.0, null_mut(), 0) as usize];
            assert_eq!(ben_save(self.0, b.as_mut_ptr(), b.len()), b.len() as i64);
            b
        }
    }
    fn load(&self, state: &[u8]) -> i32 {
        // SAFETY: a live handle and valid bytes.
        unsafe { ben_load(self.0, state.as_ptr(), state.len()) }
    }
}

const DOCS: [(u64, &str); 5] = [
    (u64::MAX, "Healing potion: restores health slowly over time"),
    (0, "Healing potion recipe for the alchemist"),
    (7, "Healing spring north of the village restores health"),
    (8, "Sword of the north"),
    (9, "The village blacksmith sells iron"),
];

#[test]
fn the_header_states_the_same_numbers() {
    let h = include_str!("../include/ben_ocdb.h");
    let define = |name: &str| -> i64 {
        let line = h.lines().find(|l| l.split(' ').nth(1) == Some(name)).expect(name);
        let value = line.split("/*").next().unwrap().split_once(name).unwrap().1.trim();
        let value = value.trim_matches(['(', ')']);
        value.split(" * ").map(|v| v.parse::<i64>().unwrap()).product()
    };
    for (name, value) in [
        ("BEN_ABI_VERSION", ABI_VERSION as i64),
        ("BEN_MAX_POOL", MAX_POOL as i64),
        ("BEN_MAX_TEXT", MAX_TEXT as i64),
        ("BEN_TICKETS", TICKETS as i64),
        ("BEN_OK", OK.into()),
        ("BEN_RESET", RESET.into()),
        ("BEN_EARG", E_ARG.into()),
        ("BEN_EUTF8", E_UTF8.into()),
        ("BEN_ETOOBIG", E_TOO_BIG.into()),
        ("BEN_EID", E_ID.into()),
        ("BEN_ETICKET", E_TICKET.into()),
        ("BEN_ENOTHING", E_NOTHING.into()),
        ("BEN_ESTATE", E_STATE.into()),
        ("BEN_EPANIC", E_PANIC.into()),
    ] {
        assert_eq!(define(name), value, "{name}");
    }
    assert_eq!((size_of::<Hit>(), align_of::<Hit>()), (16, 8));
}

#[test]
fn bad_arguments_are_refused() {
    let h = Handle::new(&DOCS);
    let (q, bad, mut out, mut t) = (c"potion", c"\xff\xfe", [Hit::default(); 2], 0u64);
    let (o, ids) = (out.as_mut_ptr(), [0u64; 51]);
    // SAFETY: every pointer is null or valid; that is what is tested.
    unsafe {
        assert_eq!(ben_add_doc(null_mut(), 1, q.as_ptr()), E_ARG);
        assert_eq!(ben_add_doc(h.0, 1, null()), E_ARG);
        assert_eq!(ben_add_doc(h.0, 1, bad.as_ptr()), E_UTF8);
        assert_eq!(ben_rerank(null_mut(), q.as_ptr(), null(), 0, o, 2, &mut t), E_ARG);
        assert_eq!(ben_rerank(h.0, null(), null(), 0, o, 2, &mut t), E_ARG);
        assert_eq!(ben_rerank(h.0, q.as_ptr(), null(), 3, o, 2, &mut t), E_ARG);
        assert_eq!(ben_rerank(h.0, q.as_ptr(), ids.as_ptr(), 51, o, 2, &mut t), E_ARG);
        assert_eq!(ben_rerank(h.0, q.as_ptr(), null(), 0, null_mut(), 2, &mut t), E_ARG);
        assert_eq!(ben_rerank(h.0, q.as_ptr(), null(), 0, o, 0, &mut t), E_ARG);
        assert_eq!(ben_feedback(h.0, 1, null(), 0), E_ARG);
        assert_eq!(ben_feedback(null_mut(), 1, ids.as_ptr(), 1), E_ARG);
        assert_eq!(ben_save(null_mut(), null_mut(), 0), E_ARG as i64);
        assert_eq!(ben_load(h.0, null(), 0), E_ARG);
        ben_free(null_mut());
        // Without a ticket nothing is remembered, and `k` may be larger than the pool.
        assert_eq!(ben_rerank(h.0, q.as_ptr(), null(), 0, o, 2, null_mut()), 2);
    }
    assert_eq!((t, h.feedback(1, &[0])), (0, E_TICKET));
    assert_eq!(h.add(1, &"a".repeat(MAX_TEXT + 1)), E_TOO_BIG);
    assert_eq!(h.rerank("potion", Some(&[0, 12345]), 3), Err(E_ID));
    assert_eq!(h.ids("blacksmith", None), [9], "a refused document is not there");
}

#[test]
fn candidates_are_all_ordered_and_a_search_only_finds_matches() {
    let h = Handle::new(&DOCS);
    assert_eq!(h.ids("sword", None), [8]);
    assert_eq!(h.ids("sword", Some(&[9, 8, 0, 8]))[0], 8);
    assert_eq!(h.ids("sword", Some(&[9, 8, 0, 8])).len(), 3);
    assert!(h.ids("sword", Some(&[])).is_empty());
    assert!(h.ids("", None).is_empty() && h.ids("?!", None).is_empty());
    assert_eq!(h.rerank("healing", None, 1).unwrap().0.len(), 1);
    assert!(Handle::new(&[]).ids("sword", None).is_empty());
}

#[test]
fn a_replaced_document_leaves_no_trace() {
    let h = Handle::new(&DOCS);
    h.ids("sword", None);
    h.add(8, "Shield of the north");
    h.add(10, "A sword of bronze");
    let mut fresh = DOCS.to_vec();
    fresh[3].1 = "Shield of the north";
    fresh.push((10, "A sword of bronze"));
    let fresh = Handle::new(&fresh);
    for q in ["sword", "shield north", "healing potion"] {
        assert_eq!(
            h.rerank(q, None, 9).unwrap().0,
            fresh.rerank(q, None, 9).unwrap().0,
            "{q}"
        );
    }
    assert_eq!(h.ids("sword", None), [10]);
}

#[test]
fn feedback_teaches_and_only_what_it_should() {
    let h = Handle::new(&DOCS);
    let spring = h.ids("healing spring", None);
    let (hits, t) = h.rerank("healing potion", None, 9).unwrap();
    let wanted = hits[1].id;
    assert_eq!(h.feedback(t, &[9]), E_ID, "was no candidate");
    assert_eq!(h.feedback(t, &hits.iter().map(|h| h.id).collect::<Vec<_>>()), E_NOTHING);
    assert!(h.save().is_empty(), "refused feedback changes nothing");
    assert_eq!(h.feedback(t, &[wanted, wanted]), OK);
    assert_eq!(h.feedback(t, &[wanted]), E_TICKET);
    assert_eq!(h.ids("healing potion", None)[0], wanted);
    assert_eq!(h.ids("healing spring", None)[0], spring[0]);
    // The correction: the right document was a candidate, but not among the shown.
    let (top, t) = h.rerank("healing", None, 1).unwrap();
    let other = h.ids("healing", None).into_iter().find(|id| *id != top[0].id).unwrap();
    assert_eq!(h.feedback(t, &[other]), OK);
}

/// What the header promises about the limits of learning.
#[test]
fn no_number_of_clicks_lifts_a_document_without_a_common_word() {
    let h = Handle::new(&DOCS);
    let all: Vec<u64> = DOCS.iter().map(|d| d.0).collect();
    let score = |id| {
        let hits = h.rerank("healing potion", Some(&all), 9).unwrap().0;
        hits.iter().find(|h| h.id == id).unwrap().score
    };
    let (best, before) = (h.ids("healing potion", None)[0], score(9));
    for i in 0..200 {
        let (_, t) = h.rerank("healing potion", Some(&all), 9).unwrap();
        assert!(h.feedback(t, &[9]) >= 0);
        assert!((score(9) - before).abs() < if i == 0 { 1.01 } else { 4.01 });
    }
    assert_ne!(h.ids("healing potion", Some(&all))[0], 9);
    assert!(score(best) > score(9));
}

#[test]
fn tickets_age_and_survive_changes_to_the_documents() {
    let h = Handle::new(&DOCS);
    let (hits, first) = h.rerank("healing potion", None, 9).unwrap();
    let mut last = 0;
    for _ in 0..TICKETS - 1 {
        last = h.rerank("north", None, 9).unwrap().1;
    }
    DOCS.iter().for_each(|d| assert_eq!(h.add(d.0, "all new"), OK));
    assert_eq!(h.feedback(first, &[hits[1].id]), OK);
    for _ in 0..TICKETS {
        h.rerank("new", None, 9).unwrap();
    }
    assert_eq!(h.feedback(last, &[8]), E_TICKET);
}

#[test]
fn a_state_moves_to_another_handle_and_damage_is_refused() {
    let h = Handle::new(&DOCS);
    let (hits, t) = h.rerank("healing potion", None, 9).unwrap();
    assert_eq!(h.feedback(t, &[hits[1].id]), OK);
    let state = h.save();
    let other = Handle::new(&DOCS);
    for bad in [&state[..state.len() / 2], b"", b"\xff", b"cortex-ltr-online 2"] {
        assert_eq!(other.load(bad), E_STATE);
    }
    assert!(other.save().is_empty());
    assert_eq!(other.load(&state), OK);
    let of = |h: &Handle| h.rerank("healing potion", None, 9).unwrap().0;
    assert_eq!((of(&other), other.save()), (of(&h), state.clone()));
    // Too small a buffer is left alone.
    let mut small = vec![7u8; 10];
    // SAFETY: a live handle and a buffer of the stated size.
    assert_eq!(unsafe { ben_save(h.0, small.as_mut_ptr(), 10) }, state.len() as i64);
    assert_eq!(small, [7; 10]);
}

#[test]
fn threads_share_a_handle() {
    let h = Handle::new(&DOCS);
    std::thread::scope(|s| {
        for n in 0..4u64 {
            let h = &h;
            s.spawn(move || {
                for i in 0..100 {
                    assert_eq!(h.add(1000 * (n + 1) + i % 10, &format!("healing number {i}")), OK);
                    let (hits, t) = h.rerank("healing potion", None, 5).unwrap();
                    let done = h.feedback(t, &[hits[1].id]);
                    assert!(done >= 0 || done == E_TICKET, "{done}");
                }
            });
        }
    });
    assert_eq!(h.ids("healing", None).len(), 43);
}

/// Cheap generated garbage: odd scripts, marks, long words, repeated words. Nothing may panic or give NaN.
#[test]
fn garbage_in_finite_numbers_out() {
    let parts = [
        "ß",
        "İ",
        "ς",
        "東",
        "か\u{3099}",
        "\u{200d}",
        "🗡",
        "٣",
        "?",
        ".",
        " ",
        " ",
        " ",
        "a",
        "9",
        "\u{feff}",
        "\n",
    ];
    let mut x = 1u64;
    let mut next = |n: usize| {
        x = x
            .wrapping_mul(0x5851_f42d_4c95_7f2d)
            .wrapping_add(0x1405_7b7e_f767_814f);
        (x >> 33) as usize % n
    };
    let h = Handle::new(&[]);
    for i in 0..400u64 {
        let len = [0, 3, 30, 3000][next(4)];
        let text: String = (0..len).map(|_| parts[next(parts.len())]).collect();
        assert_eq!(h.add(i % 60, &text), OK);
        let ids: Vec<u64> = (0..(i + 1).min(60)).filter(|_| next(3) == 0).take(50).collect();
        let (hits, t) = h.rerank(&text, (i % 2 == 0).then_some(&ids[..]), 50).unwrap();
        assert!(hits.iter().all(|h| h.score.is_finite()), "{text:?}");
        if hits.len() > 1 {
            assert!(h.feedback(t, &[hits[next(hits.len())].id]) >= 0);
        }
    }
}
