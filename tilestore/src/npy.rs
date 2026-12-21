//! The two .npy files the Python store reads: the index (key, pack, off, len) and the (id, key) pairs.

use std::fs::File;
use std::io::{BufWriter, Seek, SeekFrom, Write};
use std::path::Path;

pub fn header(f: &mut impl Write, descr: &str, n: usize) {
    let mut h = format!("{{'descr': {descr}, 'fortran_order': False, 'shape': ({n},), }}");
    // magic (6) + version (2) + header length (2) + header, a multiple of 64, ending in a newline
    while (10 + h.len() + 1) % 64 != 0 {
        h.push(' ');
    }
    h.push('\n');
    f.write_all(b"\x93NUMPY\x01\x00").unwrap();
    f.write_all(&(h.len() as u16).to_le_bytes()).unwrap();
    f.write_all(h.as_bytes()).unwrap();
}

pub fn save_idx(path: &Path, rows: &[(i64, i32, i64, i32)]) {
    let mut f = BufWriter::with_capacity(1 << 22, File::create(path).unwrap());
    header(&mut f, "[('key', '<i8'), ('pack', '<i4'), ('off', '<i8'), ('len', '<i4')]", rows.len());
    for &(key, pack, off, len) in rows {
        f.write_all(&key.to_le_bytes()).unwrap();
        f.write_all(&pack.to_le_bytes()).unwrap();
        f.write_all(&off.to_le_bytes()).unwrap();
        f.write_all(&len.to_le_bytes()).unwrap();
    }
    f.flush().unwrap();
}

pub fn save_pairs(path: &Path, rows: &[(i64, i64)]) {
    let mut f = BufWriter::with_capacity(1 << 22, File::create(path).unwrap());
    header(&mut f, "[('id', '<i8'), ('key', '<i8')]", rows.len());
    for &(id, key) in rows {
        f.write_all(&id.to_le_bytes()).unwrap();
        f.write_all(&key.to_le_bytes()).unwrap();
    }
    f.flush().unwrap();
}

/// an index file's rows: (key, pack, off, len)
pub fn load_idx(path: &Path) -> Vec<(i64, i32, i64, i32)> {
    let b = std::fs::read(path).unwrap_or_else(|e| panic!("{}: {e}", path.display()));
    assert!(b.starts_with(b"\x93NUMPY\x01"), "{}: not a version 1 .npy", path.display());
    let start = 10 + u16::from_le_bytes([b[8], b[9]]) as usize;
    let head = std::str::from_utf8(&b[10..start]).unwrap();
    assert!(head.contains("('key', '<i8'), ('pack', '<i4'), ('off', '<i8'), ('len', '<i4')"), "{}: {head}", path.display());
    b[start..]
        .chunks_exact(24)
        .map(|r| {
            (
                i64::from_le_bytes(r[0..8].try_into().unwrap()),
                i32::from_le_bytes(r[8..12].try_into().unwrap()),
                i64::from_le_bytes(r[12..20].try_into().unwrap()),
                i32::from_le_bytes(r[20..24].try_into().unwrap()),
            )
        })
        .collect()
}

/// an index file mapped, not read: a read asks for a few thousand of the planet's 32 million rows, and loading
/// them all is 0.4 s of every read. The rows are 24 bytes with no padding, so they are read from the bytes, not
/// cast. Hold it only as long as the rows are looked up: Windows refuses to replace or delete a file while a view
/// of it is mapped, and `compact` does both to index files.
pub struct IdxMap {
    map: memmap2::Mmap,
    start: usize,
    n: usize,
}

impl IdxMap {
    pub fn open(path: &Path) -> IdxMap {
        let f = File::open(path).unwrap_or_else(|e| panic!("{}: {e}", path.display()));
        // SAFETY: read only; an index file is written whole under another name or before its generation is readable
        let map = unsafe { memmap2::Mmap::map(&f) }.unwrap_or_else(|e| panic!("map {}: {e}", path.display()));
        assert!(map.len() >= 10 && map.starts_with(b"\x93NUMPY\x01"), "{}: not a version 1 .npy", path.display());
        let start = 10 + u16::from_le_bytes([map[8], map[9]]) as usize;
        assert!(map.len() >= start, "{}: shorter than its header", path.display());
        let head = std::str::from_utf8(&map[10..start]).unwrap();
        assert!(head.contains("('key', '<i8'), ('pack', '<i4'), ('off', '<i8'), ('len', '<i4')"), "{}: {head}", path.display());
        // a tail shorter than a row is ignored, as load_idx ignores it
        let n = (map.len() - start) / 24;
        IdxMap { map, start, n }
    }

    #[cfg(test)]
    pub fn len(&self) -> usize {
        self.n
    }

    fn key(&self, i: usize) -> i64 {
        let o = self.start + 24 * i;
        i64::from_le_bytes(self.map[o..o + 8].try_into().unwrap())
    }

    pub fn row(&self, i: usize) -> (i64, i32, i64, i32) {
        let r = &self.map[self.start + 24 * i..self.start + 24 * i + 24];
        (
            i64::from_le_bytes(r[0..8].try_into().unwrap()),
            i32::from_le_bytes(r[8..12].try_into().unwrap()),
            i64::from_le_bytes(r[12..20].try_into().unwrap()),
            i32::from_le_bytes(r[20..24].try_into().unwrap()),
        )
    }

    /// the row of this key, if the index has it (its keys are sorted and each is there once)
    pub fn find(&self, key: i64) -> Option<(i64, i32, i64, i32)> {
        let (mut lo, mut hi) = (0usize, self.n);
        while lo < hi {
            let mid = lo + (hi - lo) / 2;
            if self.key(mid) < key {
                lo = mid + 1;
            } else {
                hi = mid;
            }
        }
        if lo < self.n && self.key(lo) == key {
            debug_assert!(lo + 1 == self.n || self.key(lo + 1) != key, "key {key} is in the index twice");
            Some(self.row(lo))
        } else {
            None
        }
    }
}

/// a pair file mapped, not read: the planet's way pairs are 22 GB
pub struct PairMap {
    map: Option<memmap2::Mmap>,
    start: usize,
}

impl PairMap {
    pub fn open(path: &Path) -> PairMap {
        let f = File::open(path).unwrap_or_else(|e| panic!("{}: {e}", path.display()));
        // SAFETY: read only; a generation's pair files are never written after they are made
        let map = unsafe { memmap2::Mmap::map(&f) }.unwrap_or_else(|e| panic!("map {}: {e}", path.display()));
        assert!(map.len() >= 10 && map[1..6] == *b"NUMPY" && map[6] == 1, "{}: not a version 1 .npy", path.display());
        let start = 10 + u16::from_le_bytes([map[8], map[9]]) as usize;
        let head = std::str::from_utf8(&map[10..start]).unwrap();
        assert!(head.contains("('id', '<i8'), ('key', '<i8')"), "{}: {head}", path.display());
        assert!((map.len() - start) % 16 == 0 && (map.as_ptr() as usize + start) % 8 == 0, "{}: pairs not whole or not aligned", path.display());
        PairMap { map: Some(map), start }
    }

    /// the (id, key) rows, sorted by id then key
    pub fn rows(&self) -> &[[i64; 2]] {
        let m = self.map.as_ref().unwrap();
        let b = &m[self.start..];
        // SAFETY: aligned and a whole number of 16-byte rows (checked in open); little-endian on this machine
        unsafe { std::slice::from_raw_parts(b.as_ptr() as *const [i64; 2], b.len() / 16) }
    }
}

/// the rows of `rows` (sorted by id, then key) with each of `ids`, as (from, to), in the ids' order. The planet's way
/// pairs are 22 GB, mapped, and cold right after an update: each id's last few pages come from the disk one at a time,
/// so 837,000 ids one after another took 81 s of page faults (2026-12-21). Here the ids go in runs that lie near each
/// other in the file, `threads` runs at a time; a thread waits on its fault, it does not compute, so more threads than
/// cores make sense.
pub fn spans(rows: &[[i64; 2]], ids: &[i64], threads: usize) -> Vec<(usize, usize)> {
    let mut order: Vec<usize> = (0..ids.len()).collect();
    if !ids.is_sorted() {
        order.sort_by_key(|&i| ids[i]);
    }
    const RUN: usize = 256;
    let next = std::sync::atomic::AtomicUsize::new(0);
    let got: Vec<Vec<(usize, (usize, usize))>> = std::thread::scope(|sc| {
        let hs: Vec<_> = (0..threads.clamp(1, ids.len().div_ceil(RUN).max(1)))
            .map(|_| {
                sc.spawn(|| {
                    let mut out = Vec::new();
                    loop {
                        let a = next.fetch_add(1, std::sync::atomic::Ordering::Relaxed) * RUN;
                        if a >= order.len() {
                            return out;
                        }
                        let mut from = 0usize;
                        for &i in &order[a..(a + RUN).min(order.len())] {
                            // forward from the id before, in doubling steps: near ids share their pages
                            let (mut lo, mut step) = (from, 1usize);
                            if from > 0 {
                                while lo + step < rows.len() && rows[lo + step][0] < ids[i] {
                                    lo += step;
                                    step *= 2;
                                }
                            } else {
                                step = rows.len();
                            }
                            let hi = (lo + step).min(rows.len());
                            let s = lo + rows[lo..hi].partition_point(|r| r[0] < ids[i]);
                            let mut e = s;
                            while e < rows.len() && rows[e][0] == ids[i] {
                                e += 1;
                            }
                            out.push((i, (s, e)));
                            from = s;
                        }
                    }
                })
            })
            .collect();
        hs.into_iter().map(|h| h.join().unwrap_or_else(|e| std::panic::resume_unwind(e))).collect()
    });
    let mut out = vec![(0, 0); ids.len()];
    for (i, s) in got.into_iter().flatten() {
        out[i] = s;
    }
    out
}

/// the rows of `old` that `keep` keeps merged with `add` (sorted), written as a pair file; returns the count
pub fn merge_pairs(path: &Path, old: &[[i64; 2]], keep: impl Fn(&[i64; 2]) -> bool, add: &[[i64; 2]]) -> u64 {
    assert!(add.windows(2).all(|w| w[0] <= w[1]), "pairs to add are not sorted");
    let mut w = PairWriter::new(path);
    let mut j = 0;
    for r in old.iter().filter(|r| keep(r)) {
        while j < add.len() && add[j] < *r {
            w.push(add[j][0], add[j][1]);
            j += 1;
        }
        w.push(r[0], r[1]);
    }
    for a in &add[j..] {
        w.push(a[0], a[1]);
    }
    w.finish()
}

/// (id, key) pairs written as they come; the count goes into the header at the end
pub struct PairWriter {
    f: BufWriter<File>,
    n: u64,
}

const PAIR_HEADER: usize = 128;

fn pair_header(n: u64) -> Vec<u8> {
    let mut h = format!("{{'descr': [('id', '<i8'), ('key', '<i8')], 'fortran_order': False, 'shape': ({n},), }}");
    while 10 + h.len() + 1 < PAIR_HEADER {
        h.push(' ');
    }
    h.push('\n');
    let mut b = b"\x93NUMPY\x01\x00".to_vec();
    b.extend_from_slice(&(h.len() as u16).to_le_bytes());
    b.extend_from_slice(h.as_bytes());
    assert!(b.len() == PAIR_HEADER);
    b
}

impl PairWriter {
    pub fn new(path: &Path) -> PairWriter {
        let mut f = BufWriter::with_capacity(1 << 22, File::create(path).unwrap());
        f.write_all(&pair_header(0)).unwrap();
        PairWriter { f, n: 0 }
    }

    pub fn push(&mut self, id: i64, key: i64) {
        self.f.write_all(&id.to_le_bytes()).unwrap();
        self.f.write_all(&key.to_le_bytes()).unwrap();
        self.n += 1;
    }

    pub fn finish(mut self) -> u64 {
        self.f.flush().unwrap();
        let mut f = self.f.into_inner().unwrap();
        f.seek(SeekFrom::Start(0)).unwrap();
        f.write_all(&pair_header(self.n)).unwrap();
        self.n
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn spans_are_what_two_binary_searches_find() {
        let mut x = 5u64;
        let mut next = || {
            x = x.wrapping_mul(6364136223846793005).wrapping_add(1442695040888963407);
            (x >> 33) as i64
        };
        let mut rows: Vec<[i64; 2]> = Vec::new();
        let mut id = -3i64;
        while rows.len() < 60_000 {
            id += 1 + next() % 5 * (next() % 9);
            for k in 0..1 + next() % 4 {
                rows.push([id, k]);
            }
        }
        let want = |w: i64| {
            let lo = rows.partition_point(|r| r[0] < w);
            (lo, lo + rows[lo..].partition_point(|r| r[0] <= w))
        };
        let sorted: Vec<i64> = (-10..id + 10).collect();                  // before the first, absent ones, past the last
        let sparse: Vec<i64> = (0..700).map(|_| next() % (id + 20) - 5).collect(); // out of order, some twice
        for ids in [&sorted, &sparse, &vec![id], &vec![]] {
            for threads in [0, 1, 7, 64] {
                let got = spans(&rows, ids, threads);
                assert!(got.iter().zip(ids).all(|(g, &w)| *g == want(w)) && got.len() == ids.len(), "{threads} threads");
            }
        }
        assert_eq!(spans(&[], &[1, 2], 3), vec![(0, 0), (0, 0)]);
    }
}
