//! The read: the tiles under a set of boxes joined into one PBF for the engine, duplicates dropped, every kept
//! relation's member ways from the relation store (tilestore.py join). The boxes are a cities file's, each padded by
//! the ring as the engine pads (tiles.py padded, box_tiles).

use crate::cols::{offsets, undelta, undelta32, unpack_cols};
use crate::npy;
use crate::pbf;
use crate::tiles::{frac_deg, key_of};
use rayon::prelude::*;
use std::collections::HashMap;
use std::fs::{self, File};
use std::io::{BufWriter, Read, Seek, SeekFrom, Write};
use std::os::windows::fs::FileExt;
use std::path::{Path, PathBuf};
use std::time::Instant;

const M_LAT: f64 = 111_320.0;

/// the tile keys under the cities' boxes and their ring, sorted
pub fn tiles_of(cities: &Path, base: &Path, ring: f64, z: u32) -> Vec<u32> {
    let nt = (1u64 << z) as f64;
    let c: serde_json::Value = serde_json::from_slice(&fs::read(cities).expect("the cities file")).unwrap();
    let mut keys = Vec::new();
    for city in c["cities"].as_array().expect("cities") {
        // a city's box inline ("box": [s, w, n, e]) spares opening its boundary file: tens of thousands of fresh
        // small files cost seconds each thousand on Windows (DESIGN, "Release 1: the world day")
        let (s, w, n, e) = if let Some(bx) = city["box"].as_array() {
            let v: Vec<f64> = bx.iter().map(|x| x.as_f64().expect("box")).collect();
            (v[0], v[1], v[2], v[3])
        } else {
            let p = base.join(city["boundary"].as_str().expect("boundary"));
            let b: serde_json::Value = serde_json::from_slice(&fs::read(&p).unwrap_or_else(|e| panic!("{}: {e}", p.display()))).unwrap();
            let f = |k: &str| b["bounds"][k].as_f64().expect("bounds");
            (f("minlat"), f("minlon"), f("maxlat"), f("maxlon"))
        };
        let d_lat = ring / M_LAT;
        let d_lon = ring / (M_LAT * s.abs().max(n.abs()).min(85.0).to_radians().cos());
        let (s, w, n, e) = (s - d_lat, w - d_lon, n + d_lat, e + d_lon);
        let (x0, y1) = frac_deg(s, w, nt);
        let (x1, y0) = frac_deg(n, e, nt);
        for x in x0.floor() as i64..=x1.floor() as i64 {
            for y in y0.floor() as i64..=y1.floor() as i64 {
                keys.push(key_of(x, y, z));
            }
        }
    }
    keys.sort_unstable();
    keys.dedup();
    keys
}

/// "2026-11-12T00:00:00Z" as seconds since 1970
pub fn stamp_seconds(s: &str) -> i64 {
    let n = |a: usize, b: usize| s[a..b].parse::<i64>().unwrap_or_else(|_| panic!("a stamp like 2026-11-12T00:00:00Z, not {s}"));
    assert!(s.len() == 20 && s.ends_with('Z'), "a stamp like 2026-11-12T00:00:00Z, not {s}");
    let (y, m, d) = (n(0, 4), n(5, 7), n(8, 10));
    // days from the civil date (Howard Hinnant's algorithm)
    let y = if m <= 2 { y - 1 } else { y };
    let era = y.div_euclid(400);
    let yoe = y - era * 400;
    let doy = (153 * (if m > 2 { m - 3 } else { m + 9 }) + 2) / 5 + d - 1;
    let doe = yoe * 365 + yoe / 4 - yoe / 100 + doy;
    let days = era * 146_097 + doe - 719_468;
    days * 86_400 + n(11, 13) * 3600 + n(14, 16) * 60 + n(17, 19)
}

/// what one payload holds, decoded: a tile (nodes, ways, relations) or a relation store blob (ways, places)
#[derive(Default)]
pub(crate) struct Part {
    pub(crate) nid: Vec<i64>,
    pub(crate) lat: Vec<i32>,
    pub(crate) lon: Vec<i32>,
    /// per node, its number among the tagged ones, or -1
    pub(crate) tag_of: Vec<i32>,
    pub(crate) tver: Vec<i32>,
    pub(crate) tts: Vec<i64>,
    pub(crate) n_toff: Vec<usize>,
    pub(crate) ntb: Vec<u8>,
    pub(crate) wid: Vec<i64>,
    pub(crate) wver: Vec<i32>,
    pub(crate) wts: Vec<i64>,
    pub(crate) w_roff: Vec<usize>,
    pub(crate) wrefs: Vec<i64>,
    pub(crate) w_toff: Vec<usize>,
    pub(crate) wtb: Vec<u8>,
    pub(crate) rid: Vec<i64>,
    pub(crate) rver: Vec<i32>,
    pub(crate) rts: Vec<i64>,
    pub(crate) r_moff: Vec<usize>,
    pub(crate) rmt: Vec<i8>,
    pub(crate) rmref: Vec<i64>,
    pub(crate) rrl: Vec<i32>,
    /// per member, where its role starts in rroles
    pub(crate) r_rloff: Vec<usize>,
    pub(crate) rroles: Vec<u8>,
    pub(crate) r_toff: Vec<usize>,
    pub(crate) rtb: Vec<u8>,
}

impl Part {
    /// nothing yet, every offset column started (for appending)
    pub(crate) fn empty() -> Part {
        Part { n_toff: vec![0], w_roff: vec![0], w_toff: vec![0], r_moff: vec![0], r_rloff: vec![0], r_toff: vec![0], ..Default::default() }
    }

    fn ways(&mut self, c: &mut impl Iterator<Item = crate::cols::Col>) {
        self.wid = undelta(c.next().unwrap().i64());
        self.wver = c.next().unwrap().i32();
        self.wts = c.next().unwrap().i64();
        self.w_roff = offsets(&c.next().unwrap().i32());
        self.wrefs = undelta(c.next().unwrap().i64());
        self.w_toff = offsets(&c.next().unwrap().i32());
        self.wtb = c.next().unwrap().u8();
    }

    fn places(&mut self, c: &mut impl Iterator<Item = crate::cols::Col>) {
        self.nid = undelta(c.next().unwrap().i64());
        self.lat = undelta32(c.next().unwrap().i32());
        self.lon = undelta32(c.next().unwrap().i32());
        self.tag_of = vec![-1; self.nid.len()];
    }

    pub(crate) fn tile(buf: &[u8]) -> Part {
        let cols = unpack_cols(buf);
        assert!(cols.len() == 25, "a tile payload has 25 columns, not {}", cols.len());
        let mut c = cols.into_iter();
        let mut p = Part::default();
        p.places(&mut c);
        for (j, pos) in c.next().unwrap().i32().into_iter().enumerate() {
            p.tag_of[pos as usize] = j as i32;
        }
        p.tver = c.next().unwrap().i32();
        p.tts = c.next().unwrap().i64();
        p.n_toff = offsets(&c.next().unwrap().i32());
        p.ntb = c.next().unwrap().u8();
        p.ways(&mut c);
        p.rid = undelta(c.next().unwrap().i64());
        p.rver = c.next().unwrap().i32();
        p.rts = c.next().unwrap().i64();
        p.r_moff = offsets(&c.next().unwrap().i32());
        p.rmt = c.next().unwrap().i8();
        p.rmref = undelta(c.next().unwrap().i64());
        p.rrl = c.next().unwrap().i32();
        p.r_rloff = offsets(&p.rrl);
        p.rroles = c.next().unwrap().u8();
        p.r_toff = offsets(&c.next().unwrap().i32());
        p.rtb = c.next().unwrap().u8();
        p
    }

    pub(crate) fn relation_blob(buf: &[u8]) -> Part {
        let cols = unpack_cols(buf);
        assert!(cols.len() == 10, "a relation store blob has 10 columns, not {}", cols.len());
        let mut c = cols.into_iter();
        let mut p = Part::default();
        p.ways(&mut c);
        p.places(&mut c);
        p
    }
}

/// the payloads of these index rows, read one after another
pub(crate) fn payloads(dir: &Path, prefix: &str, rows: &[(i64, i32, i64, i32)]) -> Vec<Vec<u8>> {
    let mut files: HashMap<i32, File> = HashMap::new();
    rows.iter()
        .map(|&(_, pack, off, len)| {
            let f = files.entry(pack).or_insert_with(|| {
                let p = dir.join(format!("{prefix}-{pack:04}.bin"));
                File::open(&p).unwrap_or_else(|e| panic!("{}: {e}", p.display()))
            });
            let mut b = vec![0u8; len as usize];
            f.seek(SeekFrom::Start(off as u64)).unwrap();
            f.read_exact(&mut b).unwrap();
            b
        })
        .collect()
}

/// two payloads of a pack this near each other are read in one call, what lies between them with them: a call
/// costs more than 64 KiB of a pack read and thrown away
const RUN_GAP: i64 = 64 << 10;
/// and a call reads no more than this, unless one payload is larger
const RUN_SPAN: i64 = 8 << 20;

/// one call: the rows `order[a..b]`, all of one pack, inside its bytes [start, end)
#[derive(Debug, PartialEq)]
pub(crate) struct Run {
    pack: i32,
    start: i64,
    end: i64,
    a: usize,
    b: usize,
}

/// the rows by pack and offset (`order`: their places in `rows`), cut into the calls that read them
pub(crate) fn runs(rows: &[(i64, i32, i64, i32)]) -> (Vec<u32>, Vec<Run>) {
    let mut order: Vec<u32> = (0..rows.len() as u32).collect();
    order.sort_unstable_by_key(|&i| (rows[i as usize].1, rows[i as usize].2, i));
    let mut out: Vec<Run> = Vec::new();
    for (j, &i) in order.iter().enumerate() {
        let (_, pack, off, len) = rows[i as usize];
        let end = off + len as i64;
        match out.last_mut() {
            Some(r) if r.pack == pack && off - r.end <= RUN_GAP && end.max(r.end) - r.start <= RUN_SPAN => {
                r.end = r.end.max(end);
                r.b = j + 1;
            }
            _ => out.push(Run { pack, start: off, end, a: j, b: j + 1 }),
        }
    }
    (order, out)
}

fn read_at(f: &File, buf: &mut [u8], off: i64, what: &dyn Fn() -> String) {
    let mut got = 0usize;
    while got < buf.len() {
        let n = f.seek_read(&mut buf[got..], off as u64 + got as u64).unwrap_or_else(|e| panic!("{}: {e}", what()));
        assert!(n > 0, "{} ends before byte {}", what(), off as u64 + got as u64);
        got += n;
    }
}

/// the payloads of these index rows, as `payloads` gives them, read in the order they lie in the packs, near ones
/// in one call, over `depth` threads. Each thread has its own handles: Windows serialises the reads of one
/// synchronous handle, so a shared one would have no depth. Returns the payloads and the number of calls.
pub(crate) fn payloads_ordered(dir: &Path, prefix: &str, rows: &[(i64, i32, i64, i32)], depth: usize) -> (Vec<Vec<u8>>, usize) {
    let (order, runs) = runs(rows);
    let threads = depth.max(1).min(runs.len().max(1));
    let name = |pack: i32| dir.join(format!("{prefix}-{pack:04}.bin"));
    // thread t takes the runs t, t + threads, ...: each walks its packs forward, and the work is even
    let got: Vec<Vec<(u32, Vec<u8>)>> = std::thread::scope(|sc| {
        let hs: Vec<_> = (0..threads)
            .map(|t| {
                let (order, runs, name) = (&order, &runs, &name);
                sc.spawn(move || {
                    let mut files: HashMap<i32, File> = HashMap::new();
                    let mut span: Vec<u8> = Vec::new();
                    let mut out: Vec<(u32, Vec<u8>)> = Vec::new();
                    for r in runs.iter().skip(t).step_by(threads) {
                        let f = files.entry(r.pack).or_insert_with(|| {
                            let p = name(r.pack);
                            File::open(&p).unwrap_or_else(|e| panic!("{}: {e}", p.display()))
                        });
                        let what = || name(r.pack).display().to_string();
                        if r.b - r.a == 1 {
                            let i = order[r.a];
                            let mut b = vec![0u8; rows[i as usize].3 as usize];
                            read_at(f, &mut b, r.start, &what);
                            out.push((i, b));
                        } else {
                            span.resize((r.end - r.start) as usize, 0);
                            read_at(f, &mut span, r.start, &what);
                            for &i in &order[r.a..r.b] {
                                let (_, _, off, len) = rows[i as usize];
                                let o = (off - r.start) as usize;
                                out.push((i, span[o..o + len as usize].to_vec()));
                            }
                        }
                    }
                    out
                })
            })
            .collect();
        // a reader's panic (a pack that is gone or too short) is the read's, in its own words
        hs.into_iter().map(|h| h.join().unwrap_or_else(|e| std::panic::resume_unwind(e))).collect()
    });
    let mut out: Vec<Vec<u8>> = vec![Vec::new(); rows.len()];
    for (i, b) in got.into_iter().flatten() {
        out[i as usize] = b;
    }
    (out, runs.len())
}

pub(crate) fn find(idx: &[(i64, i32, i64, i32)], key: i64) -> Option<(i64, i32, i64, i32)> {
    idx.binary_search_by_key(&key, |r| r.0).ok().map(|i| idx[i])
}

/// how the read finds its index rows (`--index`)
#[derive(Clone, Copy, PartialEq, Debug)]
pub enum IndexMode {
    /// the index file mapped for as long as its rows are looked up, then let go
    Map,
    /// the index file read whole, as before 2026-12-03
    Load,
}

impl IndexMode {
    pub fn parse(s: &str) -> IndexMode {
        match s {
            "map" => IndexMode::Map,
            "load" => IndexMode::Load,
            _ => panic!("--index is map or load, not {s}"),
        }
    }

    pub fn name(self) -> &'static str {
        match self {
            IndexMode::Map => "map",
            IndexMode::Load => "load",
        }
    }
}

/// how the read reads its payloads (`--payloads`)
#[derive(Clone, Copy, PartialEq, Debug)]
pub enum PayloadMode {
    /// by pack and offset, near ones in one call, over `--depth` threads
    Ordered,
    /// one after another in key order on one handle, as before 2026-12-03
    Serial,
}

impl PayloadMode {
    pub fn parse(s: &str) -> PayloadMode {
        match s {
            "ordered" => PayloadMode::Ordered,
            "serial" => PayloadMode::Serial,
            _ => panic!("--payloads is ordered or serial, not {s}"),
        }
    }

    pub fn name(self) -> &'static str {
        match self {
            PayloadMode::Ordered => "ordered",
            PayloadMode::Serial => "serial",
        }
    }
}

/// the rows of these keys, in the keys' order, from a loaded index or from the file mapped for this call only
fn rows_of(loaded: &Option<Vec<(i64, i32, i64, i32)>>, path: &Path, keys: &[i64]) -> Vec<(i64, i32, i64, i32)> {
    match loaded {
        Some(idx) => keys.iter().filter_map(|&k| find(idx, k)).collect(),
        None => {
            let m = npy::IdxMap::open(path);
            // side by side: cold, each lookup's last pages come from the disk
            keys.par_iter().with_min_len(64).filter_map(|&k| m.find(k)).collect()
        }
    }
}

pub struct Args {
    pub store: PathBuf,
    pub gen: i64,
    pub cities: PathBuf,
    pub base: PathBuf,
    pub ring: f64,
    pub out: PathBuf,
    pub stamp: Option<String>,
    /// how the PBF's blobs hold their payload (`--blobs`; zlib level 6 unless asked)
    pub blobs: pbf::Blobs,
    /// `--index`: mapped unless asked
    pub index: IndexMode,
    /// `--payloads`: ordered unless asked
    pub payloads: PayloadMode,
    /// `--depth`: the threads of the ordered payload reads
    pub depth: usize,
}

pub fn read(a: &Args) {
    let t0 = Instant::now();
    let meta: serde_json::Value = serde_json::from_slice(&fs::read(a.store.join("store.json")).expect("store.json")).unwrap();
    let z = meta["z"].as_u64().expect("z") as u32;
    let gens: Vec<i64> = meta["generations"].as_array().expect("generations").iter().map(|g| g["gen"].as_i64().unwrap()).collect();
    let g = if a.gen < 0 { gens[(gens.len() as i64 + a.gen) as usize] } else { a.gen };
    assert!(gens.contains(&g), "the store has no generation {g}");
    let ipath = a.store.join(format!("idx-{g:04}.npy"));
    // the relation index of the newest generation up to g that wrote one
    let rg = gens.iter().copied().filter(|&x| x <= g && a.store.join(format!("relidx-{x:04}.npy")).exists()).max().expect("a relation index");
    let rpath = a.store.join(format!("relidx-{rg:04}.npy"));
    // --index load: both read whole here. --index map: neither; each is mapped where its rows are looked up
    // (rows_of) and let go before a payload is read, so no view outlives the lookups
    let (idx, ridx) = match a.index {
        IndexMode::Load => (Some(npy::load_idx(&ipath)), Some(npy::load_idx(&rpath))),
        IndexMode::Map => (None, None),
    };
    let payloads_by = |prefix: &str, rows: &[(i64, i32, i64, i32)]| match a.payloads {
        PayloadMode::Serial => (payloads(&a.store, prefix, rows), rows.len()),
        PayloadMode::Ordered => payloads_ordered(&a.store, prefix, rows, a.depth),
    };
    // secondsTiles in its parts, each the time since the one before: the index (store.json; with --index load,
    // idx-G and the relation index read whole), the keys (the boxes' tiles and their rows; then the tiles' relation
    // ids, sorted, and their rows; with --index map the index's pages come in here), the payloads (the tiles',
    // then the relation store's: secondsRelPayloads is that part of secondsPayloads) and the decode (the tiles,
    // then the relation blobs, each with its buffers freed)
    let mut last = t0;
    let mut lap = move || {
        let now = Instant::now();
        let s = (now - last).as_secs_f64();
        last = now;
        s
    };
    let t_index = lap();

    let keys = tiles_of(&a.cities, &a.base, a.ring, z);
    let keys64: Vec<i64> = keys.iter().map(|&k| k as i64).collect();
    let rows = rows_of(&idx, &ipath, &keys64);
    let mut t_keys = lap();
    let (bufs, tile_reads) = payloads_by("pack", &rows);
    let t_tile_payloads = lap();
    let tile_bytes: usize = bufs.iter().map(Vec::len).sum();
    let mut parts: Vec<Part> = bufs.par_iter().map(|b| Part::tile(b)).collect();
    drop(bufs);
    let mut t_decode = lap();
    let mut rel_ids: Vec<i64> = parts.iter().flat_map(|p| p.rid.iter().copied()).collect();
    rel_ids.sort_unstable();
    rel_ids.dedup();
    let rrows = rows_of(&ridx, &rpath, &rel_ids);
    t_keys += lap();
    let (bufs, rel_reads) = payloads_by("rel", &rrows);
    let t_rel_payloads = lap();
    let rel_bytes: usize = bufs.iter().map(Vec::len).sum();
    parts.par_extend(bufs.par_iter().map(|b| Part::relation_blob(b)));
    drop(bufs);
    t_decode += lap();
    let t_tiles = t0.elapsed().as_secs_f64();

    // one copy of each id; of a node, a copy that carries its tags if any tile holds one
    let t = Instant::now();
    let mut nodes: Vec<(i64, bool, u32, u32)> = Vec::new();
    let mut ways: Vec<(i64, u32, u32)> = Vec::new();
    let mut rels: Vec<(i64, u32, u32)> = Vec::new();
    for (s, p) in parts.iter().enumerate() {
        nodes.extend(p.nid.iter().enumerate().map(|(i, &id)| (id, p.tag_of[i] < 0, s as u32, i as u32)));
        ways.extend(p.wid.iter().enumerate().map(|(i, &id)| (id, s as u32, i as u32)));
        rels.extend(p.rid.iter().enumerate().map(|(i, &id)| (id, s as u32, i as u32)));
    }
    nodes.par_sort_unstable();
    nodes.dedup_by_key(|n| n.0);
    ways.par_sort_unstable();
    ways.dedup_by_key(|w| w.0);
    rels.par_sort_unstable();
    rels.dedup_by_key(|r| r.0);
    let t_merge = t.elapsed().as_secs_f64();

    let t = Instant::now();
    // blocks by count and by an estimate of their size (refs and members as varints, tags as bytes)
    let node_ranges = pbf::block_ranges(nodes.len(), |k| {
        let (_, _, s, i) = nodes[k];
        let p = &parts[s as usize];
        let j = p.tag_of[i as usize];
        24 + if j < 0 { 0 } else { p.n_toff[j as usize + 1] - p.n_toff[j as usize] }
    });
    let way_ranges = pbf::block_ranges(ways.len(), |k| {
        let (_, s, j) = ways[k];
        let (p, j) = (&parts[s as usize], j as usize);
        32 + 5 * (p.w_roff[j + 1] - p.w_roff[j]) + (p.w_toff[j + 1] - p.w_toff[j])
    });
    let rel_ranges = pbf::block_ranges(rels.len(), |k| {
        let (_, s, j) = rels[k];
        let (p, j) = (&parts[s as usize], j as usize);
        let (m0, m1) = (p.r_moff[j], p.r_moff[j + 1]);
        32 + 8 * (m1 - m0) + (p.r_rloff[m1] - p.r_rloff[m0]) + (p.r_toff[j + 1] - p.r_toff[j])
    });
    let node_blobs = node_ranges.into_par_iter().map(|r| {
        let ch = &nodes[r];
        let v: Vec<pbf::Node> = ch
            .iter()
            .map(|&(id, _, s, i)| {
                let (p, i) = (&parts[s as usize], i as usize);
                let j = p.tag_of[i];
                if j < 0 {
                    // an untagged node has only a place in the store: version 1, no timestamp
                    pbf::Node { id, lat7: p.lat[i], lon7: p.lon[i], version: 1, seconds: 0, tags: &[] }
                } else {
                    let j = j as usize;
                    pbf::Node { id, lat7: p.lat[i], lon7: p.lon[i], version: p.tver[j], seconds: p.tts[j], tags: &p.ntb[p.n_toff[j]..p.n_toff[j + 1]] }
                }
            })
            .collect();
        pbf::blob_as("OSMData", &pbf::node_block(&v), a.blobs)
    });
    let way_blobs = way_ranges.into_par_iter().map(|r| {
        let ch = &ways[r];
        let v: Vec<pbf::Way> = ch
            .iter()
            .map(|&(id, s, j)| {
                let (p, j) = (&parts[s as usize], j as usize);
                pbf::Way { id, version: p.wver[j], seconds: p.wts[j], refs: &p.wrefs[p.w_roff[j]..p.w_roff[j + 1]], tags: &p.wtb[p.w_toff[j]..p.w_toff[j + 1]] }
            })
            .collect();
        pbf::blob_as("OSMData", &pbf::way_block(&v), a.blobs)
    });
    let rel_blobs = rel_ranges.into_par_iter().map(|r| {
        let ch = &rels[r];
        let v: Vec<pbf::Relation> = ch
            .iter()
            .map(|&(id, s, j)| {
                let (p, j) = (&parts[s as usize], j as usize);
                let (m0, m1) = (p.r_moff[j], p.r_moff[j + 1]);
                pbf::Relation {
                    id,
                    version: p.rver[j],
                    seconds: p.rts[j],
                    mtype: &p.rmt[m0..m1],
                    mref: &p.rmref[m0..m1],
                    roles: &p.rroles[p.r_rloff[m0]..p.r_rloff[m1]],
                    role_len: &p.rrl[m0..m1],
                    tags: &p.rtb[p.r_toff[j]..p.r_toff[j + 1]],
                }
            })
            .collect();
        pbf::blob_as("OSMData", &pbf::relation_block(&v), a.blobs)
    });
    let blobs: Vec<Vec<u8>> = node_blobs.chain(way_blobs).chain(rel_blobs).collect();
    if let Some(d) = a.out.parent() {
        fs::create_dir_all(d).unwrap();
    }
    let mut f = BufWriter::with_capacity(1 << 22, File::create(&a.out).unwrap());
    f.write_all(&pbf::blob_as("OSMHeader", &pbf::header_block(a.stamp.as_deref().map(stamp_seconds)), a.blobs)).unwrap();
    let mut bytes = 0usize;
    for b in &blobs {
        f.write_all(b).unwrap();
        bytes += b.len();
    }
    f.flush().unwrap();
    let t_write = t.elapsed().as_secs_f64();

    let st = format!(
        "{{\"by\": \"tilestore (Rust)\", \"gen\": {g}, \"tiles\": {}, \"tileBytes\": {tile_bytes}, \"relBlobs\": {}, \"relBytes\": {rel_bytes}, \"nodes\": {}, \"ways\": {}, \"relations\": {}, \"blobs\": \"{}\", \"pbfBytes\": {bytes}, \"secondsTiles\": {t_tiles:.2}, \"secondsIndex\": {t_index:.2}, \"secondsKeys\": {t_keys:.2}, \"secondsPayloads\": {:.2}, \"secondsRelPayloads\": {t_rel_payloads:.2}, \"secondsDecode\": {t_decode:.2}, \"secondsMerge\": {t_merge:.2}, \"secondsWrite\": {t_write:.2}, \"seconds\": {:.2}, \"peakPrivateGiB\": {:.2}, \"index\": \"{}\", \"payloads\": \"{}\", \"depth\": {}, \"payloadReads\": {}, \"relPayloadReads\": {rel_reads}}}",
        rows.len(),
        rrows.len(),
        nodes.len(),
        ways.len(),
        rels.len(),
        a.blobs.name(),
        t_tile_payloads + t_rel_payloads,
        t0.elapsed().as_secs_f64(),
        crate::ptime::peak_private(),
        a.index.name(),
        a.payloads.name(),
        if a.payloads == PayloadMode::Ordered { a.depth } else { 1 },
        tile_reads + rel_reads
    );
    fs::write(format!("{}.json", a.out.display()), &st).unwrap();
    eprintln!("read: {st}");
}

#[cfg(test)]
mod tests {
    use super::*;

    type Row = (i64, i32, i64, i32);

    fn scratch(name: &str) -> PathBuf {
        let d = std::env::temp_dir().join(format!("tilestore-test-{name}-{}", std::process::id()));
        let _ = fs::remove_dir_all(&d);
        fs::create_dir_all(&d).unwrap();
        d
    }

    /// a small generator: the tests need spread, not randomness
    fn next(x: &mut u64) -> u64 {
        *x = x.wrapping_mul(6364136223846793005).wrapping_add(1442695040888963407);
        *x >> 33
    }

    #[test]
    fn runs_join_near_payloads_of_one_pack() {
        let g = RUN_GAP;
        let rows: Vec<Row> = vec![
            (5, 1, 0, 10),                    // pack 1: [0, 10)
            (1, 0, 1000, 100),                // pack 0: [1000, 1100)
            (2, 0, 1100 + g, 50),             // at the gap exactly: joined
            (3, 0, 1100 + g + 50 + g + 1, 7), // one byte past the gap: its own call
            (4, 1, 10, 0),                    // nothing to read, still a row
            (6, 0, 0, 20),                    // before the others of pack 0, 980 bytes off: joined
        ];
        let (order, rs) = runs(&rows);
        assert_eq!(order, vec![5, 1, 2, 3, 0, 4]);
        assert_eq!(
            rs,
            vec![
                Run { pack: 0, start: 0, end: 1100 + g + 50, a: 0, b: 3 },
                Run { pack: 0, start: 1100 + g + 50 + g + 1, end: 1100 + g + 50 + g + 8, a: 3, b: 4 },
                Run { pack: 1, start: 0, end: 10, a: 4, b: 6 },
            ]
        );
    }

    #[test]
    fn a_run_stops_at_its_span_but_holds_a_larger_payload_whole() {
        let big = (RUN_SPAN + 5) as i32;
        let rows: Vec<Row> =
            vec![(1, 0, 0, big), (2, 0, big as i64, 10), (3, 0, big as i64 + 10, (RUN_SPAN - 10) as i32), (4, 0, big as i64 + RUN_SPAN, 1)];
        let (_, rs) = runs(&rows);
        assert_eq!(rs.iter().map(|r| (r.a, r.b)).collect::<Vec<_>>(), vec![(0, 1), (1, 3), (3, 4)]);
        assert!(rs.iter().skip(1).all(|r| r.end - r.start <= RUN_SPAN));
    }

    #[test]
    fn ordered_payloads_are_the_serial_ones() {
        let d = scratch("payloads");
        let mut x = 7u64;
        let mut rows: Vec<Row> = Vec::new();
        for pack in [0i32, 3, 12] {
            let n = 3_000_000usize;
            let bytes: Vec<u8> = (0..n).map(|_| next(&mut x) as u8).collect();
            fs::write(d.join(format!("pack-{pack:04}.bin")), &bytes).unwrap();
            // payloads near and far, some empty, some overlapping their neighbour
            let mut off = 0i64;
            while (off as usize) < n - 70_000 {
                let len = (next(&mut x) % 3000) as i32 * (next(&mut x) % 4 != 0) as i32;
                rows.push((rows.len() as i64, pack, off, len));
                if next(&mut x) % 50 == 0 {
                    rows.push((rows.len() as i64, pack, off + len as i64 / 2, len));
                }
                off += len as i64 + (next(&mut x) % 5 == 0) as i64 * (next(&mut x) % (3 * RUN_GAP as u64)) as i64;
            }
            rows.push((rows.len() as i64, pack, n as i64 - 9, 9)); // the file's last bytes
        }
        // the caller's order is the keys', not the packs'
        for i in (1..rows.len()).rev() {
            rows.swap(i, next(&mut x) as usize % (i + 1));
        }
        let want = payloads(&d, "pack", &rows);
        assert!(want.iter().any(Vec::is_empty) && want.iter().any(|b| b.len() > 2000));
        for depth in [0usize, 1, 3, 8, 64] {
            let (got, calls) = payloads_ordered(&d, "pack", &rows, depth);
            assert!(got == want, "depth {depth}");
            assert!(calls < rows.len(), "{calls} calls for {} rows", rows.len());
        }
        let (none, calls) = payloads_ordered(&d, "pack", &[], 8);
        assert!(none.is_empty() && calls == 0);
        fs::remove_dir_all(&d).unwrap();
    }

    #[test]
    #[should_panic(expected = "ends before byte")]
    fn a_payload_past_the_packs_end_is_refused() {
        let d = scratch("short");
        fs::write(d.join("pack-0000.bin"), [1u8; 100]).unwrap();
        payloads_ordered(&d, "pack", &[(1, 0, 90, 20)], 2);
    }

    #[test]
    fn a_mapped_index_finds_what_a_loaded_one_finds() {
        let d = scratch("idx");
        let mut x = 11u64;
        let mut rows: Vec<Row> = Vec::new();
        let mut key = -5i64;
        for i in 0..50_000 {
            key += 1 + (next(&mut x) % 7) as i64;
            rows.push((key, (i % 9) as i32, next(&mut x) as i64 * 1000, next(&mut x) as i32));
        }
        let p = d.join("idx-0001.npy");
        npy::save_idx(&p, &rows);
        let loaded = npy::load_idx(&p);
        assert!(loaded == rows);
        let m = npy::IdxMap::open(&p);
        assert_eq!(m.len(), rows.len());
        for k in -10..key + 10 {
            assert_eq!(m.find(k), find(&loaded, k), "key {k}");
        }
        let keys: Vec<i64> = (-10..key + 10).rev().step_by(3).collect();
        assert!(rows_of(&None, &p, &keys) == rows_of(&Some(loaded), &p, &keys));
        drop(m);
        // no row at all
        let e = d.join("idx-0000.npy");
        npy::save_idx(&e, &[]);
        let m = npy::IdxMap::open(&e);
        assert!(m.len() == 0 && m.find(0).is_none());
        drop(m);
        fs::remove_dir_all(&d).unwrap();
    }

    /// `compact` renames a new index over the newest one and removes the older ones; `update` creates one. What
    /// Windows lets them do to a file a read has mapped depends on its version (run with --nocapture to see), so the
    /// read lets its view go before it reads a payload. Held here: whatever was allowed, the view keeps the rows it
    /// was opened on, and once it is let go the file is anyone's.
    #[test]
    fn a_mapped_index_keeps_its_rows_and_frees_the_file_when_let_go() {
        let d = scratch("held");
        let (p, tmp) = (d.join("idx-0002.npy"), d.join("idx-0002.npy.tmp"));
        npy::save_idx(&p, &[(1, 0, 0, 1)]);
        let m = npy::IdxMap::open(&p);
        // update's way: the file created again in place
        let created = File::create(&p).map(|_| ());
        assert!(m.find(1) == Some((1, 0, 0, 1)), "the view lost its row to a create ({created:?})");
        // compact's ways: a new file renamed over it, and the file removed
        npy::save_idx(&tmp, &[(2, 0, 0, 1)]);
        let replaced = fs::rename(&tmp, &p);
        assert!(m.find(1) == Some((1, 0, 0, 1)) && m.find(2).is_none(), "the view changed under a rename ({replaced:?})");
        let removed = fs::remove_file(&p);
        assert!(m.find(1) == Some((1, 0, 0, 1)), "the view lost its row to a remove ({removed:?})");
        eprintln!("while mapped: create in place {created:?}, rename over it {replaced:?}, remove {removed:?}");
        drop(m);
        npy::save_idx(&tmp, &[(3, 0, 0, 1)]);
        fs::rename(&tmp, &p).unwrap();
        assert!(npy::IdxMap::open(&p).find(3).is_some());
        fs::remove_file(&p).unwrap();
        fs::remove_dir_all(&d).unwrap();
    }
}
