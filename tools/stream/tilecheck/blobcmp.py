"""Two PBFs blob for blob, in file order: each blob's type (OSMHeader, OSMData) and its payload as a reader gets it,
inflated where the blob is deflated. Written for `tilestore read --blobs zlib1|raw` against the default (zlib level
6): the same blocks in the same order, whatever holds them. Says nothing about the objects inside a block; that is
pbfcmp.py. Exits 1 if anything differs.

  blobcmp.py A.osm.pbf B.osm.pbf     the two compared
  blobcmp.py --digest A.osm.pbf      one file's blobs as a sha256 over (type, payload length, payload) in order,
                                     so two files need not be on the disk together: equal digests, equal blobs

One blob in memory at a time (a blob is under 32 MiB); the files are read in order, never mapped.
"""
import hashlib
import json
import struct
import sys
import zlib


def varint(b: bytes, at: int) -> tuple[int, int]:
    v = shift = 0
    while True:
        x = b[at]
        at += 1
        v |= (x & 0x7F) << shift
        if x < 0x80:
            return v, at
        shift += 7


def fields(b: bytes) -> dict[int, object]:
    """a message's fields: number -> the varint's value or the bytes (the last, if one is there twice)"""
    out: dict[int, object] = {}
    at = 0
    while at < len(b):
        k, at = varint(b, at)
        wire = k & 7
        if wire == 0:
            out[k >> 3], at = varint(b, at)
        elif wire == 2:
            n, at = varint(b, at)
            out[k >> 3] = b[at:at + n]
            at += n
        else:
            raise SystemExit(f"blobcmp: wire type {wire} in a blob's header")
    return out


def blobs(path: str):
    """(type, how it is held, the bytes on disk, the payload) of each blob of a file"""
    with open(path, "rb") as f:
        while True:
            head = f.read(4)
            if not head:
                return
            (hn,) = struct.unpack(">I", head)
            h = fields(f.read(hn))
            body = f.read(h[3])
            if len(body) != h[3]:
                raise SystemExit(f"blobcmp: {path} ends inside a blob")
            b = fields(body)
            if 1 in b:
                how, payload = "raw", bytes(b[1])
            elif 3 in b:
                how, payload = "zlib", zlib.decompress(b[3])
                if len(payload) != b.get(2):
                    raise SystemExit(f"blobcmp: {path}: a blob of {len(payload)} bytes says raw_size {b.get(2)}")
            else:
                raise SystemExit(f"blobcmp: {path}: a blob neither raw nor zlib (fields {sorted(b)})")
            yield h[1].decode(), how, 4 + hn + len(body), payload


def digest(path: str) -> dict:
    d = hashlib.sha256()
    out = {"file": path, "blobs": 0, "held": {}, "fileBytes": 0, "payloadBytes": 0}
    for kind, how, size, payload in blobs(path):
        d.update(kind.encode() + b"\0" + struct.pack("<Q", len(payload)))
        d.update(payload)
        out["blobs"] += 1
        out["held"][how] = out["held"].get(how, 0) + 1
        out["fileBytes"] += size
        out["payloadBytes"] += len(payload)
    out["sha256"] = d.hexdigest()
    return out


def _say(v) -> dict | None:
    return v and {"type": v[0], "held": v[1], "payloadBytes": len(v[3]), "sha256": hashlib.sha256(v[3]).hexdigest()[:16]}


def compare(a: str, b: str) -> dict:
    out = {"a": a, "b": b, "blobs": 0, "heldA": {}, "heldB": {}, "fileBytesA": 0, "fileBytesB": 0, "payloadBytes": 0,
           "different": 0, "examples": []}
    ia, ib = blobs(a), blobs(b)
    while True:
        x, y = next(ia, None), next(ib, None)
        if x is None and y is None:
            break
        out["blobs"] += 1
        for side, v in (("A", x), ("B", y)):
            if v is not None:
                out["held" + side][v[1]] = out["held" + side].get(v[1], 0) + 1
                out["fileBytes" + side] += v[2]
        if x is None or y is None or x[0] != y[0] or x[3] != y[3]:
            out["different"] += 1
            if len(out["examples"]) < 5:
                out["examples"].append({"blob": out["blobs"] - 1, "a": _say(x), "b": _say(y)})
        else:
            out["payloadBytes"] += len(x[3])
    out["equal"] = out["different"] == 0 and out["blobs"] > 0
    return out


def main():
    if len(sys.argv) == 3 and sys.argv[1] == "--digest":
        print(json.dumps(digest(sys.argv[2])))
        return
    if len(sys.argv) != 3:
        raise SystemExit(__doc__)
    out = compare(sys.argv[1], sys.argv[2])
    print(json.dumps(out))
    sys.exit(0 if out["equal"] else 1)


if __name__ == "__main__":
    main()
