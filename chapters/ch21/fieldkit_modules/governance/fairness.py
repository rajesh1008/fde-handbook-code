"""Fairness at the governance level: impact ratios with intervals, the four-fifths screen read as a screen,
a search for a less discriminatory alternative inside a stated performance tolerance, and a lint for the
signed fairness decision record. The statistics are standard; which legal test applies, and whether a
difference is lawful, are questions the record routes to counsel."""
import math

Z95 = 1.959963984540054


def wilson(k, n, z=Z95):
    if n == 0:
        return (0.0, 0.0, 1.0)
    p = k / n; d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d; h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (p, max(0.0, c - h), min(1.0, c + h))


def ratio_ci(k1, n1, k2, n2, z=Z95):
    """Katz log interval for the ratio of two proportions p1/p2 (0.5 added to empty cells)."""
    if 0 in (k1, k2):
        k1, k2, n1, n2 = k1 + 0.5, k2 + 0.5, n1 + 0.5, n2 + 0.5
    r = (k1 / n1) / (k2 / n2)
    se = math.sqrt(1 / k1 - 1 / n1 + 1 / k2 - 1 / n2)
    return (r, r * math.exp(-z * se), r * math.exp(z * se))


def two_prop_p(k1, n1, k2, n2):
    """Two-sided p-value of the pooled two-proportion z test."""
    p = (k1 + k2) / (n1 + n2); se = math.sqrt(p * (1 - p) * (1 / n1 + 1 / n2))
    if se == 0:
        return 1.0
    zz = abs(k1 / n1 - k2 / n2) / se
    return math.erfc(zz / math.sqrt(2))


def impact_table(cells, min_share=0.0):
    """cells: {category: (selected, n)}. Returns rows sorted by rate, each with the impact ratio against the
    highest-rate category and its interval. Categories below min_share of the total are reported as excluded,
    never silently dropped."""
    total = sum(n for _, n in cells.values())
    used = {c: v for c, v in cells.items() if v[1] / total >= min_share}
    top = max(used, key=lambda c: used[c][0] / used[c][1])
    kt, nt = used[top]
    rows = []
    for c, (k, n) in cells.items():
        p, lo, hi = wilson(k, n)
        row = dict(cat=c, k=k, n=n, share=n / total, rate=p, lo=lo, hi=hi, excluded=c not in used)
        if c in used:
            r, rlo, rhi = ratio_ci(k, n, kt, nt)
            row.update(ir=r, ir_lo=rlo, ir_hi=rhi, p=two_prop_p(k, n, kt, nt) if c != top else 1.0,
                       screen=screen(r, rlo, rhi) if c != top else "reference")
        rows.append(row)
    return top, sorted(rows, key=lambda r: -r["rate"])


def screen(r, lo, hi):
    """The four-fifths rule is a screen, not a verdict (29 CFR 1607.4(D) says smaller differences may still be
    adverse impact). Read it with the interval: below 0.8 with the whole interval below 0.8 is a clear flag;
    an interval that straddles 0.8 means the sample cannot settle it."""
    if hi < 0.8:
        return "below 4/5, interval below 4/5"
    if r < 0.8:
        return "below 4/5, interval straddles 4/5"
    if lo < 0.8:
        return "at or above 4/5, interval straddles 4/5"
    return "at or above 4/5, interval above 4/5"


def lda_search(models, base, tol_points, group_ref, group_cmp):
    """Pick the model with the highest impact ratio whose bad rate among approvals is within tol_points
    percentage points of the base model's. models: {name: dict(sel={g: (k, n)}, bad=(b, approved), note)}."""
    out = []
    b0 = models[base]["bad"][0] / models[base]["bad"][1]
    for name, m in models.items():
        kc, nc = m["sel"][group_cmp]; kr, nr = m["sel"][group_ref]
        r, lo, hi = ratio_ci(kc, nc, kr, nr)
        bad = m["bad"][0] / m["bad"][1]
        out.append(dict(model=name, ir=r, ir_lo=lo, ir_hi=hi, bad=bad, d_bad=(bad - b0) * 100,
                        within=(bad - b0) * 100 <= tol_points + 1e-12, note=m.get("note", "")))
    ok = [o for o in out if o["within"]]
    pick = max(ok, key=lambda o: o["ir"])["model"]
    return out, pick


RECORD_FIELDS = ("decision", "domain", "legal_frames", "groups_source", "metric", "metric_why",
                 "metrics_not_chosen", "tolerance", "tolerance_set_by", "lda_search", "small_groups",
                 "monitoring", "owner", "signed", "review_due", "applicability")


def lint_record(rec, sources):
    """F1..F9 rules for a signed fairness decision record."""
    f = []
    for k in RECORD_FIELDS:
        if not rec.get(k):
            f.append(("F1", f"missing field: {k}"))
    for sid in rec.get("legal_frames", []):
        s = sources.get(sid)
        if s is None:
            f.append(("F2", f"legal frame {sid} is not in the source register"))
        elif s["status"] in ("withdrawn", "superseded"):
            f.append(("F3", f"legal frame {sid} is {s['status']}: {s['title']}"))
        elif s["status"] == "draft":
            f.append(("F4", f"legal frame {sid} is a draft and cannot be a requirement"))
    if rec.get("metric") and not rec.get("metrics_not_chosen"):
        f.append(("F5", "no record of which metrics were not chosen and why (they cannot all hold at once; Ch 15.18)"))
    if rec.get("tolerance") and rec.get("tolerance_set_by") in (None, "", "FDE", "vendor"):
        f.append(("F6", "the performance tolerance must be set by the customer's accountable owner, not the vendor"))
    if not rec.get("lda_search"):
        f.append(("F7", "no search for a less discriminatory alternative is recorded"))
    if rec.get("applicability") not in (None, "") and not str(rec.get("applicability")).startswith("counsel"):
        f.append(("F8", "applicability of a legal test is recorded by someone other than counsel"))
    if rec.get("small_groups") == "dropped":
        f.append(("F9", "small groups dropped silently; report them with intervals or as excluded with a reason"))
    return f
