"""What a run costs, read from outside it: every second, the private bytes (the commit charge it takes) and the CPU
seconds of a process and everything under it, by kind. It only reads (PROCESS_QUERY_LIMITED_INFORMATION), so it can
watch the live loop as well as a replay.

  python tools/stream/tilecheck/memwatch.py run OUT.json -- python script.py args...    start it and watch it
  python tools/stream/tilecheck/memwatch.py pid OUT.json PID                            watch one already running
  python tools/stream/tilecheck/memwatch.py loop OUT.json --until 17:45                 wait for the loop's RUNNING

Kinds: root (the run's own Python), python (its pool workers), tilestore, java (the engines), other. OUT.json has the
peaks, the moment of each, the CPU seconds and the mean; OUT.csv beside it has every sample, to lay against the log.
A process that lives under one sample can be missed: its CPU is then missed too.
"""
import ctypes
import json
import subprocess
import sys
import time
from ctypes import wintypes as wt
from pathlib import Path

MAIN = Path(r"C:\Users\kk\Code\sc-open-quests")
RUNNING = MAIN / ".scratch" / "planet-cut" / "RUNNING"
KINDS = ("root", "python", "tilestore", "java", "other")
GIB = 1 << 30
EVERY = 1.0


class ENTRY(ctypes.Structure):
    _fields_ = [("dwSize", wt.DWORD), ("cntUsage", wt.DWORD), ("pid", wt.DWORD), ("heap", ctypes.c_size_t),
                ("module", wt.DWORD), ("threads", wt.DWORD), ("parent", wt.DWORD), ("pri", wt.LONG),
                ("flags", wt.DWORD), ("exe", wt.WCHAR * 260)]


class MEM(ctypes.Structure):
    _fields_ = [("cb", wt.DWORD), ("faults", wt.DWORD)] + [(n, ctypes.c_size_t) for n in (
        "peakWs", "ws", "qpp", "qp", "qpnp", "qnp", "pagefile", "peakPagefile", "private")]


class IO(ctypes.Structure):
    _fields_ = [(n, ctypes.c_ulonglong) for n in ("rops", "wops", "oops", "rbytes", "wbytes", "obytes")]


k = ctypes.WinDLL("kernel32", use_last_error=True)
k.CreateToolhelp32Snapshot.restype, k.CreateToolhelp32Snapshot.argtypes = wt.HANDLE, [wt.DWORD, wt.DWORD]
k.Process32FirstW.argtypes = k.Process32NextW.argtypes = [wt.HANDLE, ctypes.POINTER(ENTRY)]
k.OpenProcess.restype, k.OpenProcess.argtypes = wt.HANDLE, [wt.DWORD, wt.BOOL, wt.DWORD]
k.CloseHandle.argtypes = [wt.HANDLE]
k.GetProcessTimes.argtypes = [wt.HANDLE] + [ctypes.POINTER(wt.FILETIME)] * 4
k.K32GetProcessMemoryInfo.argtypes = [wt.HANDLE, ctypes.POINTER(MEM), wt.DWORD]
k.GetProcessIoCounters.argtypes = [wt.HANDLE, ctypes.POINTER(IO)]


def ft(x) -> int:
    return (x.dwHighDateTime << 32) | x.dwLowDateTime


def processes() -> dict[int, tuple[int, str]]:
    snap = k.CreateToolhelp32Snapshot(0x2, 0)
    if snap is None or snap == wt.HANDLE(-1).value:
        return {}
    out = {}
    try:
        e = ENTRY()
        e.dwSize = ctypes.sizeof(e)
        ok = k.Process32FirstW(snap, ctypes.byref(e))
        while ok:
            out[e.pid] = (e.parent, e.exe.lower())
            ok = k.Process32NextW(snap, ctypes.byref(e))
    finally:
        k.CloseHandle(snap)
    return out


def read(pid: int):
    """(born, CPU seconds, private bytes, bytes read, bytes written), or None"""
    h = k.OpenProcess(0x1000, False, pid)
    if not h:
        return None
    try:
        c, x, kt, ut = wt.FILETIME(), wt.FILETIME(), wt.FILETIME(), wt.FILETIME()
        m, io = MEM(), IO()
        m.cb = ctypes.sizeof(m)
        if not k.GetProcessTimes(h, ctypes.byref(c), ctypes.byref(x), ctypes.byref(kt), ctypes.byref(ut)):
            return None
        if not k.K32GetProcessMemoryInfo(h, ctypes.byref(m), m.cb):
            return None
        k.GetProcessIoCounters(h, ctypes.byref(io))
        return ft(c), (ft(kt) + ft(ut)) / 1e7, int(m.private), int(io.rbytes), int(io.wbytes)
    finally:
        k.CloseHandle(h)


def kind(pid: int, root: int, exe: str) -> str:
    if pid == root:
        return "root"
    for n in ("python", "tilestore", "java"):
        if exe.startswith(n):
            return n
    return "other"


def watch(root: int, out: Path, alive=None) -> dict:
    born0 = read(root)
    if born0 is None:
        raise SystemExit(f"process {root} cannot be read")
    cpu, io, peak = {}, {}, {n: (0.0, "") for n in (*KINDS, "all", "all but engines")}
    total = dict.fromkeys(peak, 0.0)
    n, t0 = 0, time.time()
    with open(out.with_suffix(".csv"), "w", encoding="utf-8", newline="\n") as f:
        f.write("time," + ",".join([f"{x} GiB" for x in KINDS] + [f"{x} cpu s" for x in KINDS]
                                   + [f"{x} read GiB" for x in KINDS] + [f"{x} written GiB" for x in KINDS]) + "\n")
        while True:
            r = read(root)
            procs = processes()
            if r is None or r[0] != born0[0] or root not in procs or (alive is not None and not alive()):
                break
            kids: dict[int, list[int]] = {}
            for p, (par, _) in procs.items():
                kids.setdefault(par, []).append(p)
            now = dict.fromkeys(KINDS, 0)
            todo, seen = [(root, r[0])], set()
            while todo:
                p, born = todo.pop()
                if p in seen:
                    continue
                seen.add(p)
                q = r if p == root else read(p)
                if q is None or q[0] < born:      # a pid used again: a child is no older than its parent
                    continue
                kd = kind(p, root, procs[p][1])
                now[kd] += q[2]
                cpu[(p, q[0])] = (kd, q[1])
                io[(p, q[0])] = (kd, q[3], q[4])
                todo += [(c, q[0]) for c in kids.get(p, ())]
            at = time.strftime("%Y-%m-%dT%H:%M:%S")
            g = {x: v / GIB for x, v in now.items()}
            sums = []   # cumulative from the start of the watch, so a step's share is a difference of two lines
            for vals, scale in ((cpu, 1), (io, GIB)):
                for i in range(1, len(next(iter(vals.values())))):
                    by = dict.fromkeys(KINDS, 0)
                    for v in vals.values():
                        by[v[0]] += v[i]
                    sums += [by[x] / scale for x in KINDS]
            f.write(at + "," + ",".join([f"{g[x]:.2f}" for x in KINDS] + [f"{x:.1f}" for x in sums]) + "\n")
            f.flush()
            g["all"] = sum(g[x] for x in KINDS)
            g["all but engines"] = g["all"] - g["java"]
            for x, v in g.items():
                total[x] += v
                if v > peak[x][0]:
                    peak[x] = (round(v, 2), at)
            n += 1
            time.sleep(EVERY)
    rep = {"seconds": round(time.time() - t0, 1), "samples": n,
           "peak GiB": {x: {"GiB": v, "at": at} for x, (v, at) in peak.items()},
           "mean GiB": {x: round(v / max(n, 1), 2) for x, v in total.items()},
           "cpu s": {x: round(sum(s for kd, s in cpu.values() if kd == x), 1) for x in KINDS},
           "read GiB": {x: round(sum(a for kd, a, _ in io.values() if kd == x) / GIB, 2) for x in KINDS},
           "written GiB": {x: round(sum(b for kd, _, b in io.values() if kd == x) / GIB, 2) for x in KINDS}}
    out.write_text(json.dumps(rep, indent=1), encoding="utf-8", newline="\n")
    print(json.dumps(rep, indent=1), flush=True)
    return rep


def main():
    what, out = sys.argv[1], Path(sys.argv[2])
    out.parent.mkdir(parents=True, exist_ok=True)
    if what == "run":
        p = subprocess.Popen(sys.argv[sys.argv.index("--") + 1:])
        watch(p.pid, out, alive=lambda: p.poll() is None)
        sys.exit(p.wait())
    if what == "pid":
        watch(int(sys.argv[3]), out)
    elif what == "loop":
        until = sys.argv[sys.argv.index("--until") + 1]
        while time.strftime("%H:%M") < until:
            try:
                pid = int(RUNNING.read_text(encoding="utf-8").split()[1])
            except (OSError, IndexError, ValueError):
                time.sleep(5)
                continue
            return watch(pid, out)
        print(f"no run by {until}")
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main()
