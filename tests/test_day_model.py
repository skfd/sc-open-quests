"""tools/stream/day_model.py: the kept days as a line per step, limits, the cores by step, the qos trial, the publish."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools" / "stream"))
import day_model as m  # noqa: E402


def write_day(world: Path, day: str, keys_m: float, update: float, compact: float = 3.0, resumes: int = 0,
              steps: bool = True, qos: str | None = None, engines: dict | None = None) -> None:
    d = world / "days" / day
    d.mkdir(parents=True)
    (d / "day.json").write_text(json.dumps({"changedKeys": int(keys_m * 1e6), "rectangles": {"rectangles": 1000, "rectKm2": 5000.0}}),
                                encoding="utf-8", newline="\n")
    finish = {"read diff": 10.0, "cover": 20.0, "tier 1": 30.0, "tier 1: engines": 12.0, "tier 2 reads": 100.0,
              "tier 2 engine": 100.0, "tier 2 delta": 60.0, "notes": 40.0}
    rec = {"day": day, "steps": {"world prepare": {"s": 10.0, "runs": 1, "exit": 0}, "update": {"s": update, "runs": 1, "exit": 0},
                                 "world finish": {"s": 300.0, "runs": 1, "exit": 0}, "compact": {"s": compact, "runs": 1, "exit": 0}},
           "gate": {"a": 5.0}, "prepare": {"read diff": 10}, "finish": finish,
           "started": f"{day}T10:00:00", "wall s": update + compact + 320.0, "unaccounted s": 5.0}
    if resumes:
        rec["resumes"] = resumes
    if steps:
        (d / "steps.json").write_text(json.dumps(rec), encoding="utf-8", newline="\n")
    if qos:
        (d / "qos.json").write_text(json.dumps({"mode": qos, "fast % mean": 40.0, "slow % mean": 50.0}), encoding="utf-8", newline="\n")
    if engines is not None:
        (d / "engines.json").write_text(json.dumps({"engines": engines, "reads": {}}), encoding="utf-8", newline="\n")


def test_theil_sen_recovers_a_line_and_resists_an_outlier():
    x = [1, 2, 3, 4, 5, 6, 7]
    y = [100 + 3 * v for v in x]
    f = m.theil_sen(x, y)
    assert abs(f["slope"] - 3) < 1e-9 and abs(f["intercept"] - 100) < 1e-9
    y[3] = 5000                                              # one wild day
    f = m.theil_sen(x, y)
    assert abs(f["slope"] - 3) < 1e-9 and abs(f["intercept"] - 100) < 1e-9
    assert f["low"] <= f["intercept"] <= f["high"]


def test_model_finds_the_fixed_cost_and_leaves_resumed_days_out(tmp_path):
    w = tmp_path / "world"
    keys = [4.0, 4.5, 5.0, 5.5, 6.0, 6.5, 7.0]
    for i, k in enumerate(keys):
        write_day(w, f"2026-11-{15 + i:02d}", k, update=100 + 50 * k)
    write_day(w, "2026-11-22", 5.0, update=9000, resumes=2)   # stopped and resumed
    write_day(w, "2026-11-23", 5.0, update=9000, steps=False)  # no steps.json at all
    r = m.model(m.read_days([w]))
    assert set(r["left out"]) == {"2026-11-22", "2026-11-23"} and len(r["days"]) == 7
    u = r["steps"]["update"]
    assert u["measure"] == "M changed keys" and u["n"] == 7
    assert abs(u["intercept"] - 100) < 1e-6 and abs(u["slope"] - 50) < 1e-6 and abs(u["fixed s"] - 100) < 1e-6
    assert all(abs(v) < 1e-6 for v in u["residuals"].values())
    c = r["steps"]["compact"]                                # the same every day: no line, all of it fixed
    assert c["measure"] is None and c["fixed s"] == 3.0
    assert r["steps"]["prepare: read diff"]["n"] == 7 and "finish: read diff" not in r["steps"]
    # the totals add the loop's steps with finish and prepare by their parts: update's 100 among them, never 9000
    assert r["totals"]["low"] <= r["totals"]["fixed s"] <= r["totals"]["high"] < r["totals"]["median wall s"] + 1
    m.print_model(r)


def test_a_line_is_not_fitted_on_four_days(tmp_path):
    w = tmp_path / "world"
    for i, k in enumerate([4.0, 5.0, 6.0, 7.0]):
        write_day(w, f"2026-11-{15 + i:02d}", k, update=100 + 50 * k)
    u = m.model(m.read_days([w]))["steps"]["update"]
    assert u["measure"] is None and "n < 5" in u["why"] and u["fixed s"] == u["median s"]


def test_limits_flag_the_planted_day(tmp_path):
    w = tmp_path / "world"
    for i in range(8):
        write_day(w, f"2026-11-{15 + i:02d}", 5.0, update=400 + i, compact=774.0 if i == 5 else 2.0 + i % 2)
    write_day(w, "2026-11-23", 5.0, update=5000, resumes=1)
    days = m.read_days([w])
    r = m.limits(days)
    assert [(b["day"], b["step"]) for b in r["beyond"] if b["step"] == "compact"] == [("2026-11-20", "compact")]
    assert not [b for b in r["beyond"] if b["step"] == "update"]      # a second of drift is under the floor
    assert "2026-11-23" in r["left out"] and "2026-11-23" not in r["basis"]
    one = m.limits(days, day="2026-11-20")
    assert one["basis"] == [f"2026-11-{d}" for d in (15, 16, 17, 18, 19)] and one["checked"] == ["2026-11-20"]
    assert any(b["step"] == "compact" for b in one["beyond"])
    assert not m.limits(days, day="2026-11-19")["beyond"]
    m.print_limits(r)


LOG = """[2026-11-28T09:00:00] == day 2026-11-27: diff 1 on generation 1
[2026-11-28T09:50:00] == day 2026-11-27 done: generation 2
[2026-11-28T10:00:00] == day 2026-11-28: diff 2 on generation 2; the world at 2026-11-27T00:00:00Z
[2026-11-28T10:10:00] world prepare 2026-11-28: 600 s; {"read diff": 600}
[2026-11-28T10:20:00] update 2: exit 0 in 600 s
[2026-11-28T10:30:10] tilestore read: 10.0 s
[2026-11-28T10:35:00] tilestore read: 5.0 s
[2026-11-28T10:35:00] tier 2 old: group f0 (100 MB) engine 20 s; 1 of 2 done
[2026-11-28T10:35:00] tier 2 old: group f1 (50 MB) engine 20 s; 2 of 2 done
[2026-11-28T10:40:00] engine room: tier 2 old: most 4 at once, waited 0 s summed (2 engines)
[2026-11-28T10:40:10] tilestore read: 10.0 s
[2026-11-28T10:45:00] tilestore read: 5.0 s
[2026-11-28T10:45:00] tier 2 new: group f0 (200 MB) engine 20 s; 1 of 2 done
[2026-11-28T10:50:00] engine room: tier 2 new: most 4 at once, waited 0 s summed (2 engines)
[2026-11-28T10:55:00] world finish 2026-11-28: 2100 s; {"cover": 600}
[2026-11-28T11:00:00] == day 2026-11-28 done: generation 3
[2026-11-28T11:00:01] == day 2026-11-29: diff 3 on generation 3
[2026-11-28T11:00:02] tier 2 old: group f0 (999 MB) engine 20 s; 1 of 2 done
"""


def cores_csv(path: Path) -> None:
    """a sample a minute from 09:56 to 11:00: 10/20 % before tier 2's first read, 80/90 in tier 2, 30/40 after"""
    rows = ["time,fast %,slow %,cpu0"]
    for i in range(65):
        hh, mm = divmod(9 * 60 + 56 + i, 60)
        t = f"2026-11-28T{hh:02d}:{mm:02d}:00"
        fast, slow = (10, 20) if t <= "2026-11-28T10:30:00" else (80, 90) if t <= "2026-11-28T10:50:00" else (30, 40)
        rows.append(f"{t},{fast},{slow},0")
    path.write_text("\n".join(rows) + "\n", encoding="utf-8", newline="\n")


def test_cores_are_cut_at_the_steps_of_the_log(tmp_path):
    w = tmp_path / "world"
    write_day(w, "2026-11-28", 5.0, update=600, qos="default")
    cores_csv(w / "days" / "2026-11-28" / "cores.csv")
    lines = LOG.splitlines()
    assert m.block(lines, "2026-11-28")[0].endswith("2026-11-27T00:00:00Z") and len(m.block(lines, "2026-11-28")) == 14
    r = m.cores(m.read_days([w]), lines)["2026-11-28"]
    by = {x["window"]: x for x in r["windows"]}
    assert (by["before tier 2"]["fast %"], by["before tier 2"]["slow %"]) == (10.0, 20.0) and by["before tier 2"]["samples"] == 30
    assert (by["tier 2, both sides"]["fast %"], by["tier 2, both sides"]["slow %"]) == (80.0, 90.0)
    assert by["tier 2, both sides"]["samples"] == 20 and by["tier 2 old"]["s"] == 600 and by["tier 2 new"]["s"] == 600
    assert by["tier 2 old: reads going"]["s"] == 300 and by["tier 2 old: engines only"]["samples"] == 5
    assert (by["after tier 2"]["fast %"], by["after tier 2"]["samples"]) == (30.0, 10)
    assert by["update"]["samples"] == 10 and by["update"]["fast %"] == 10.0
    assert by["before the day's first line"]["samples"] == 5       # 09:56 to 10:00
    assert by["the day"]["samples"] == 60
    assert by["~ cover"]["from"] == "2026-11-28T10:20:00" and by["~ cover"]["s"] == 20    # laid from the finish's start
    # tier 2's reads and engines are cut at the log's lines, not laid end to end; the delta after them is
    assert "~ tier 2 reads" not in by and "~ tier 2 engine" not in by
    assert by["~ tier 2 delta"]["from"] == "2026-11-28T10:24:10" and by["~ tier 2 delta"]["s"] == 60
    m.print_cores({"2026-11-28": r})


def test_qos_finds_a_planted_effect_and_says_when_it_cannot_tell(tmp_path):
    def engines(scale: float, mb: dict) -> dict:
        out = {}
        for i in range(12):
            for side in ("old", "new"):
                k = f"t2/groups/f{i}/{side}"
                out[k] = {"cpu s": scale * mb[k] * (2 + i % 3), "total s": mb[k] * 0.5}
            out[f"t1/f{i}"] = {"cpu s": 10.0 + i, "total s": 5.0}
        return out

    w = tmp_path / "world"
    mbs = {}
    for j, (day, mode) in enumerate((("2026-11-28", "default"), ("2026-11-29", "high"), ("2026-11-30", "high"),
                                     ("2026-12-01", "default"))):
        mbs[day] = {f"t2/groups/f{i}/{side}": 50.0 + 10 * i + 7 * j for i in range(12) for side in ("old", "new")}
        write_day(w, day, 5.0 + j, update=600, qos=mode, engines=engines(1.2 if mode == "high" else 1.0, mbs[day]))
    r = m.qos(m.read_days([w], engines=True), mbs)
    cpu = r["phases"]["t2 old, cpu s"]
    assert cpu["n"] == 12 and abs(cpu["ratio"] - 1.2) < 1e-3 and cpu["low"] <= cpu["ratio"] <= cpu["high"]
    assert cpu["clear"] and all(abs(v - 1.2) < 1e-3 for v in cpu["across the arms"].values())
    assert all(abs(v - 1.0) < 1e-3 for v in cpu["inside an arm"].values())
    assert abs(r["phases"]["t2 new, total s"]["ratio"] - 1.0) < 1e-3 and not r["phases"]["t2 new, total s"]["clear"]
    assert abs(r["phases"]["t1, cpu s"]["ratio"] - 1.0) < 1e-3 and r["phases"]["t1, cpu s"]["size"].startswith("plain")
    assert "t2 old cpu s 1.20x" in r["verdict"] and "1 time in 3" in r["verdict"]
    m.print_qos(r)
    # without the planted effect nothing stands clear
    w2 = tmp_path / "world2"
    for j, (day, mode) in enumerate((("2026-11-28", "default"), ("2026-11-29", "high"), ("2026-11-30", "high"),
                                     ("2026-12-01", "default"))):
        write_day(w2, day, 5.0, update=600, qos=mode, engines=engines(1.0 + 0.05 * j, mbs[day]))
    assert m.qos(m.read_days([w2], engines=True), mbs)["verdict"].startswith("cannot tell")


def test_group_mb_reads_only_the_days_own_lines():
    mb = m.group_mb(m.block(LOG.splitlines(), "2026-11-28"))
    assert mb == {"t2/groups/f0/old": 100.0, "t2/groups/f1/old": 50.0, "t2/groups/f0/new": 200.0}


SITE = """[2026-12-01T17:33:24-05:00] [world] [17:15:26] 31 gated days 2026-11-01..2026-12-01; children against 2026-11-03
[2026-12-01T17:33:24-05:00] [world] [17:16:54] 2026-12-01: 27,001,961 pairs, 162,537 changed, 969,679 places (43 s)
[2026-12-01T17:33:24-05:00] [world] [17:18:40] place/: 969,532 files, 28,907 written (103 s)
[2026-12-01T17:33:24-05:00] [world] [17:19:33] children/: 93,517 files, 16,986 written (53 s)
[2026-12-01T17:33:24-05:00] [world] [17:19:34] built C:\\x\\site2 for 2026-12-01 (v 14a4b310e57b) in 250 s
[2026-12-01T17:33:24-05:00] [world] [17:20:29] verify 2026-11-01: 2000 places checked
[2026-12-01T17:33:24-05:00] [world] [17:24:45] verify: 0 mismatches over 2000 places
[2026-12-01T17:33:24-05:00] [world] [17:24:47] plan: 46,050 files to upload of 1,063,049, 0 to delete
[2026-12-01T17:33:24-05:00] [world] [spend] ok: $15.90
[2026-12-01T17:33:24-05:00] [world] [17:24:50] rclone copy: files 1 to 46,050 of 46,050
[2026-12-01T17:33:24-05:00] [world] [17:33:12] uploaded 2026-12-01 (v 14a4b310e57b)
[2026-12-01T17:33:24-05:00] [world] [17:33:23] check: 0 mismatches over latest.json and 40 files
[2026-12-01T17:33:24-05:00] site: docs/ changed since the last deploy
[2026-12-01T17:33:24-05:00] === history ===
[2026-12-01T17:33:47-05:00] === publish ===
[2026-12-01T17:33:50-05:00] pushed
[2026-12-01T17:33:50-05:00] === cloud ===
[2026-12-01T17:34:06-05:00] site done
[2026-12-02T14:47:55-05:00] [world] [14:45:36] 31 gated days 2026-11-01..2026-12-01
[2026-12-02T14:47:55-05:00] [world] [14:47:18] place/: 972,506 files, 0 written (61 s)
[2026-12-02T14:47:55-05:00] [world] [14:47:51] built C:\\x\\site2 for 2026-12-01 (v 51be418d12a0) in 168 s
[2026-12-02T14:47:55-05:00] [world] [14:47:55] nothing new: 2026-12-01 is uploaded
[2026-12-02T14:47:55-05:00] site: docs/ and config/ are as deployed; nothing to do
[2026-12-02T14:47:56-05:00] pushed
"""


def test_publish_split_from_the_site_log():
    r = m.publish(SITE.splitlines(), ["[2026-12-01T17:34:06] publish: exit 0 in 1122 s (logs/site.log)"])
    a, b = r["runs"]
    assert (a["day"], a["uploaded"], a["build s"], a["verify s"], a["plan s"], a["upload s"], a["check s"]) == \
           ("2026-12-01", True, 250.0, 311, 5, 502, 11)
    assert (a["build: place/ s"], a["files to upload"], a["history s"], a["git s"], a["cloud s"]) == (103.0, 46050, 23, 3, 16)
    assert a["total s"] == 1122 and a["the loop's s"] == 1122.0 and a["in none of these s"] == 1
    assert (b["uploaded"], b["build s"], b["verify s"], b["upload s"], b["the loop's s"]) == (False, 168.0, None, None, None)
    m.print_publish(r)


def test_a_file_is_taken_from_the_first_world_that_has_it(tmp_path):
    old, new = tmp_path / "world-a", tmp_path / "world-b"
    write_day(old, "2026-11-28", 5.0, update=600)
    (new / "days" / "2026-11-28").mkdir(parents=True)                  # the new world holds the day's folder, no steps
    (new / "days" / "2026-11-28" / "gate.json").write_text("{}", encoding="utf-8", newline="\n")
    write_day(new, "2026-11-29", 5.0, update=700)                      # and a later day of its own
    days = m.read_days([old, new])
    assert [d["day"] for d in days] == ["2026-11-28", "2026-11-29"] and not days[0]["left out"]
    assert days[0]["steps"]["steps"]["update"]["s"] == 600 and days[1]["steps"]["steps"]["update"]["s"] == 700
    assert m.main(["limits", "--world", str(old), "--world", str(new), "--json"]) == 0
