"""The C11 replay: 2,000 labeled synthetic extraction outputs through a strict contract and a lenient parser."""
from __future__ import annotations
import json
import re
from collections import Counter
from .world import u, pick, N_OUTPUTS, DEFECTS, REPAIR, DAY_FIRST, NAMES, LONG_NAMES, CAUSES
from .contract import c11_v1, check, parse_strict, LOSS_TYPES, CHANNELS

C = c11_v1()
ROUTE_NOT_REPAIR = {("/claimant_name", "maxLength")}     # a long name is routed, never shortened by a model


def truth(i: int) -> dict:
    lt = LOSS_TYPES[int(u("lt", i) * 6)] if u("lt-water", i) > 0.35 else "water"
    m, d = 1 + int(u("m", i) * 9), 1 + int(u("d", i) * 27)
    rec = dict(policy_number=f"HO-{int(u('pol', i) * 9_000_000) + 1_000_000}-{int(u('cd', i) * 10)}",
               claimant_name=NAMES[int(u("name", i) * len(NAMES))],
               loss_date=f"2026-{m:02d}-{d:02d}", date_received=f"2026-{m:02d}-{min(28, d + 1):02d}",
               loss_type=lt, loss_location="kitchen, ground floor" if lt == "water" else "rear lot",
               injury_reported="yes" if u("inj", i) < 0.12 else "no",
               police_report_ref=None if lt not in ("theft", "collision") else f"PR-{int(u('pr', i) * 99999):05d}",
               other_party=None, intake_channel=CHANNELS[int(u("ch", i) * 4)],
               summary="Stand-in first-notice summary.")
    if lt == "water":
        rec["cause_code"] = CAUSES[int(u("cc", i) * 4)]
    cites = {k: f"X-{i:04d} p1" for k in ("policy_number", "claimant_name", "loss_date", "date_received",
                                          "loss_type", "loss_location", "injury_reported")}
    if "cause_code" in rec:
        cites["cause_code"] = f"X-{i:04d} p2"
    rec["citations"] = cites
    return rec


def assign() -> dict:
    ids = list(range(N_OUTPUTS)); cls = {}
    for name, n, _ in DEFECTS:
        pool = [i for i in ids if i not in cls]
        if name == "water loss without a cause code" or name == "citation missing or without a page":
            pool = [i for i in pool if truth(i)["loss_type"] == "water"]
        for i in pick(pool, n, "defect", name):
            cls[i] = name
    return cls


def emit(i: int, cls: str | None, t: dict) -> str:
    r = json.loads(json.dumps(t))
    if cls is None:
        return json.dumps(r)
    if cls == "truncated JSON":
        s = json.dumps(r); return s[: int(len(s) * 0.7)]
    if cls == "prose around the JSON":
        return "Here is the extracted record:\n" + json.dumps(r)
    if cls == "required field missing":
        r.pop("loss_location"); r["citations"].pop("loss_location", None)
    if cls == "property not in the contract":
        r["adjuster_note"] = "check the basement too"
    if cls == "loss type outside the enum":
        r["loss_type"] = "flood" if t["loss_type"] == "water" else "storm"
    if cls == "date not RFC 3339":
        y, m, d = t["loss_date"].split("-")
        day_first = i in _day_first()
        r["loss_date"] = f"{d}/{m}/{y}" if day_first else f"{m}/{d}/{y}"
    if cls == "claimant name over 30 characters":
        r["claimant_name"] = LONG_NAMES[i % len(LONG_NAMES)]
    if cls == "wrong JSON type":
        r["injury_reported"] = t["injury_reported"] == "yes"
    if cls == "citation missing or without a page":
        if u("cite-kind", i) < 0.5:
            r["citations"].pop("cause_code", None)
        else:
            r["citations"]["cause_code"] = "see attached"
    if cls == "water loss without a cause code":
        r.pop("cause_code", None); r["citations"].pop("cause_code", None)
    return json.dumps(r)


_DF = None


def _day_first():
    global _DF
    if _DF is None:
        cls = assign()
        pool = [i for i, c in cls.items() if c == "date not RFC 3339"]
        _DF = set(pick(pool, DAY_FIRST, "day-first"))
    return _DF


def _truth_for_long(i):
    t = truth(i); t["claimant_name"] = LONG_NAMES[i % len(LONG_NAMES)]; return t


def repair_plan(cls_map) -> dict:
    out = {}
    for name, (right, wrong, still) in REPAIR.items():
        ids = sorted(i for i, c in cls_map.items() if c == name)
        order = sorted(ids, key=lambda i: u("repair", name, i))
        for k, i in enumerate(order):
            out[i] = "right" if k < right else "wrong" if k < right + wrong else "still"
    return out


def repaired(i, cls, t, how, first_raw):
    if how == "still":
        return first_raw
    r = json.loads(json.dumps(t))
    if how == "wrong":
        if cls == "loss type outside the enum":
            r["loss_type"] = "other"
        elif cls == "date not RFC 3339":
            y, m, d = t["loss_date"].split("-"); r["loss_date"] = f"{y}-{d}-{m}" if int(d) <= 12 else t["date_received"]
        elif cls == "required field missing":
            r["loss_location"] = "address on policy"
        elif cls == "water loss without a cause code":
            r["cause_code"] = "WL-01" if t["cause_code"] != "WL-01" else "WL-03"
    return json.dumps(r)


def strict(i, raw, cls, t, plan) -> dict:
    rec, errs = parse_strict(raw)
    if rec is not None:
        errs = check(rec, C)
    if not errs:
        return dict(path="valid first pass", record=rec)
    if any((p, k) in ROUTE_NOT_REPAIR for p, k, _ in errs):
        return dict(path="routed: contract says a person", errors=errs)
    raw2 = repaired(i, cls, t, plan.get(i, "still"), raw)
    rec2, errs2 = parse_strict(raw2)
    if rec2 is not None:
        errs2 = check(rec2, C)
    if errs2:
        return dict(path="routed after one repair", errors=errs2)
    return dict(path="valid after one repair (to review band)", record=rec2)


def lenient(raw: str) -> dict | None:
    """What a forgiving parser does: find braces, coerce, fill, cut, map. Never routes unless it cannot parse."""
    m = re.search(r"\{.*\}", raw, re.S)
    if not m:
        return None
    try:
        r = json.loads(m.group(0))
    except json.JSONDecodeError:
        return None
    r.pop("adjuster_note", None)
    r.setdefault("loss_location", "")
    if r.get("loss_type") not in LOSS_TYPES:
        r["loss_type"] = "other"
    ld = r.get("loss_date", "")
    mm = re.match(r"^(\d{2})/(\d{2})/(\d{4})$", ld)
    if mm:
        r["loss_date"] = f"{mm.group(3)}-{mm.group(1)}-{mm.group(2)}"      # month first
    r["claimant_name"] = str(r.get("claimant_name", ""))[:30]
    if isinstance(r.get("injury_reported"), bool):
        r["injury_reported"] = "yes" if r["injury_reported"] else "no"
    return r


VALUE_FIELDS = ("policy_number", "claimant_name", "loss_date", "date_received", "loss_type", "loss_location",
                "injury_reported", "police_report_ref", "other_party", "intake_channel", "cause_code")


def wrong_fields(rec, t):
    return [f for f in VALUE_FIELDS if rec.get(f) != t.get(f)]


def run() -> dict:
    cls_map = assign(); plan = repair_plan(cls_map)
    s_paths, l_out = Counter(), Counter()
    s_wrong, l_wrong, l_uncited, l_rule = [], [], 0, 0
    by_class = {name: Counter() for name, _, _ in DEFECTS}
    first_errors = Counter()
    for i in range(N_OUTPUTS):
        cls = cls_map.get(i)
        t = _truth_for_long(i) if cls == "claimant name over 30 characters" else truth(i)
        raw = emit(i, cls, t)
        s = strict(i, raw, cls, t, plan)
        s_paths[s["path"]] += 1
        if cls:
            by_class[cls][s["path"]] += 1
            rec, errs = parse_strict(raw)
            for p, k, _ in (errs if rec is None else check(rec, C)):
                first_errors[k] += 1
        if "record" in s and wrong_fields(s["record"], t):
            s_wrong.append((i, cls, wrong_fields(s["record"], t)))
        lr = lenient(raw)
        if lr is None:
            l_out["routed: could not parse"] += 1
            continue
        wf = wrong_fields(lr, t)
        uncited = isinstance(lr.get("citations"), dict) and lr.get("cause_code") and not re.match(
            r"^\S+ p\d+$", str(lr["citations"].get("cause_code", "")))
        rule = lr.get("loss_type") == "water" and not lr.get("cause_code")
        if wf:
            l_wrong.append((i, cls, wf)); l_out["accepted with a wrong value"] += 1
        elif uncited:
            l_uncited += 1; l_out["accepted, value without a page citation"] += 1
        elif rule:
            l_rule += 1; l_out["accepted, breaks V-118 (water loss, no cause code)"] += 1
        else:
            l_out["accepted, right"] += 1
    return dict(n=N_OUTPUTS, defective=len(cls_map), strict=dict(s_paths), strict_wrong=s_wrong,
                lenient=dict(l_out), lenient_wrong=l_wrong, by_class={k: dict(v) for k, v in by_class.items()},
                first_errors=dict(first_errors))
