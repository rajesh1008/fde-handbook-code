"""A quantized build is a model change: paired comparison on the expert set, per slice, before it serves."""
from __future__ import annotations
from ..finetune import PairedComparison, wilson

# Designed cells on a 600-document expert set (labeled synthetic): (both right, fp16 only, candidate only, both wrong)
SLICES = {"prose": 360, "tables": 120, "long": 120}
CELLS = {
    "int8": {"prose": (335, 4, 3, 18), "tables": (100, 2, 2, 16), "long": (104, 2, 1, 13)},
    "int4": {"prose": (333, 6, 5, 16), "tables": (88, 14, 1, 17), "long": (101, 5, 2, 12)},
}
MAX_POINT_LOSS = 1.0     # percentage points, overall, written before the run


def compare(fmt: str) -> dict:
    out = {}
    tot = [0, 0, 0, 0]
    for s, cells in CELLS[fmt].items():
        assert sum(cells) == SLICES[s]
        pc = PairedComparison(SLICES[s], *cells)
        out[s] = pc
        tot = [a + b for a, b in zip(tot, cells)]
    out["overall"] = PairedComparison(sum(SLICES.values()), *tot)
    return out


def gate(fmt: str) -> dict:
    res = compare(fmt)
    fails = []
    for s, pc in res.items():
        if pc.verdict() == "A better":
            fails.append(f"{s}: fp16 better ({pc.a_only} vs {pc.b_only} discordant, p={pc.p_value:.4f})")
    o = res["overall"]
    loss = 100 * (o.right_a - o.right_b) / o.n
    if loss > MAX_POINT_LOSS:
        fails.append(f"overall: {loss:.2f} points below fp16 (limit {MAX_POINT_LOSS:.1f})")
    rows = {s: {"n": pc.n, "fp16": pc.right_a, "cand": pc.right_b, "a_only": pc.a_only, "b_only": pc.b_only,
                "p": pc.p_value, "verdict": pc.verdict(), "cand_ci": wilson(pc.right_b, pc.n)} for s, pc in res.items()}
    return {"fmt": fmt, "rows": rows, "point_loss": loss, "fails": fails, "passed": not fails}
