"""A step-time model and a continuous-batching simulator for one serving replica.

Decode is modeled as memory-bound: each step reads the weights once and the KV cache of every running
sequence, at an achieved share of peak bandwidth, or is compute-bound if that is slower. Prefill is
compute-bound. Admitted prompts are prefilled in the same iteration as the decode step (no chunking),
which is why a burst of long prompts stretches the time per output token of everyone already running.
All constants are stand-ins from world.py.
"""
from __future__ import annotations
import math
import random
from collections import deque
from .world import (ModelShape, Card, BW_EFF, MFU_PREFILL, MFU_DECODE, STEP_OVERHEAD_S, TP_OVERHEAD_S,
                    PROMPT_MEDIAN, PROMPT_SIGMA, PROMPT_CLIP, OUTPUT_MEDIAN, OUTPUT_SIGMA, OUTPUT_CLIP)
from .memory import weight_bytes, kv_bytes_per_token, free_for_kv, BLOCK_TOKENS


class Engine:
    def __init__(self, shape: ModelShape, card: Card, fmt: str = "fp16", n_cards: int = 1, kv_fmt: str = "fp16"):
        self.shape, self.card, self.fmt, self.n, self.kv_fmt = shape, card, fmt, n_cards, kv_fmt
        self.w = weight_bytes(shape, fmt)
        self.kv = kv_bytes_per_token(shape, kv_fmt)
        self.bw = n_cards * card.bw_gbs * 1e9 * BW_EFF
        self.flops = n_cards * card.tflops * 1e12
        self.free = free_for_kv(shape, card, fmt, n_cards)
        self.overhead = STEP_OVERHEAD_S + (TP_OVERHEAD_S if n_cards > 1 else 0.0)

    def decode_step(self, batch: int, ctx_tokens_total: float) -> float:
        if batch == 0:
            return 0.0
        mem = (self.w + ctx_tokens_total * self.kv) / self.bw
        comp = 2 * self.shape.params * batch / (self.flops * MFU_DECODE)
        return max(mem, comp) + self.overhead

    def prefill(self, tokens: int) -> float:
        return 2 * self.shape.params * tokens / (self.flops * MFU_PREFILL) if tokens else 0.0

    def tokens_per_s(self, batch: int, mean_ctx: float) -> float:
        return batch / self.decode_step(batch, batch * mean_ctx)


def arrivals(rate: float, seconds: float, seed: int, start: float = 0.0) -> list:
    """Poisson arrivals with lognormal prompt and output lengths (seeded)."""
    rnd = random.Random(seed)
    t, out = start, []
    while True:
        t += rnd.expovariate(rate)
        if t >= start + seconds:
            return out
        p = int(min(max(rnd.lognormvariate(math.log(PROMPT_MEDIAN), PROMPT_SIGMA), PROMPT_CLIP[0]), PROMPT_CLIP[1]))
        o = int(min(max(rnd.lognormvariate(math.log(OUTPUT_MEDIAN), OUTPUT_SIGMA), OUTPUT_CLIP[0]), OUTPUT_CLIP[1]))
        out.append((t, p, o))


def pct(xs, q):
    if not xs:
        return float("nan")
    s = sorted(xs)
    k = (len(s) - 1) * q
    f = math.floor(k); c = min(f + 1, len(s) - 1)
    return s[f] + (s[c] - s[f]) * (k - f)


def simulate(engine: Engine, reqs: list, max_batch: int, horizon: float | None = None) -> dict:
    """Continuous batching on one replica. A request is admitted when a batch slot is free and the KV
    cache can hold its full length (paged blocks); its first token appears at the end of the iteration
    that prefilled it. Returns latency percentiles, throughput and a sampled check of Little's law."""
    q = deque(sorted(reqs))
    waiting: deque = deque()
    running = []          # [arrival, prompt, out_left, out_total, first_token_time, kv_tokens]
    t = 0.0; kv_used = 0.0
    done = []             # (arrival, first, finish, out_total)
    horizon = horizon or (reqs[-1][0] if reqs else 0.0)
    while q or waiting or running:
        while q and q[0][0] <= t:
            waiting.append(q.popleft())
        if not running and not waiting:
            t = q[0][0]
            continue
        admitted = []
        while waiting and len(running) + len(admitted) < max_batch:
            a, p, o = waiting[0]
            need = math.ceil((p + o) / BLOCK_TOKENS) * BLOCK_TOKENS
            if kv_used + need * engine.kv > engine.free:
                break
            waiting.popleft(); kv_used += need * engine.kv
            admitted.append([a, p, o, o, None, need])
        ctx = sum(r[1] + (r[3] - r[2]) for r in running)
        step = engine.decode_step(len(running), ctx) + engine.prefill(sum(r[1] for r in admitted))
        if step == 0.0:
            step = engine.overhead
        t += step
        keep = []
        for r in running:
            r[2] -= 1
            if r[2] <= 0:
                done.append((r[0], r[4], t, r[3])); kv_used -= r[5] * engine.kv
            else:
                keep.append(r)
        for r in admitted:
            r[4] = t; r[2] -= 1
            if r[2] <= 0:
                done.append((r[0], t, t, r[3])); kv_used -= r[5] * engine.kv
            else:
                keep.append(r)
        running = keep
    ttft = [f - a for a, f, e, o in done]
    tpot = [(e - f) / (o - 1) for a, f, e, o in done if o > 1]
    e2e = [e - a for a, f, e, o in done]
    span = max(e for a, f, e, o in done) - min(a for a, f, e, o in done) if done else 0.0
    # Little's law, sampled: count requests in the system at 1-second marks inside the arrival window
    marks = [m + 0.5 for m in range(int(horizon * 0.1), int(horizon * 0.9))]
    occ = 0
    if marks:
        ev = sorted([(a, 1) for a, f, e, o in done] + [(e, -1) for a, f, e, o in done])
        i = 0; cur = 0
        for m in marks:
            while i < len(ev) and ev[i][0] <= m:
                cur += ev[i][1]; i += 1
            occ += cur
    L_obs = occ / len(marks) if marks else 0.0
    inwin = [x for x in done if horizon * 0.1 <= x[0] < horizon * 0.9]
    lam = len(inwin) / (horizon * 0.8) if horizon else 0.0
    W = sum(e - a for a, f, e, o in inwin) / len(inwin) if inwin else 0.0
    return {"n": len(done), "ttft_p50": pct(ttft, .5), "ttft_p95": pct(ttft, .95), "tpot_p50": pct(tpot, .5),
            "tpot_p95": pct(tpot, .95), "e2e_mean": sum(e2e) / len(e2e) if e2e else 0.0,
            "out_tok_s": sum(o for *_, o in done) / span if span else 0.0,
            "little_L_observed": L_obs, "little_lambda_W": lam * W, "lambda": lam, "W": W}


def meets(res: dict, slo: dict) -> bool:
    return res["ttft_p95"] <= slo["ttft_p95_s"] and res["tpot_p95"] <= slo["tpot_p95_s"]


def max_rate(engine: Engine, max_batch: int, slo: dict, seed: int, seconds: float = 900.0,
             grid=None, seeds: int = 3) -> tuple[float, dict]:
    """Highest arrival rate on the (ascending) grid at which one replica meets the SLO on every one of
    `seeds` independent arrival streams. One stream is one sample; a capacity figure needs several."""
    best, best_res = 0.0, None
    for lam in grid or [x / 4 for x in range(1, 41)]:
        runs = [simulate(engine, arrivals(lam, seconds, seed + k), max_batch, seconds) for k in range(seeds)]
        if all(meets(r, slo) for r in runs):
            best, best_res = lam, max(runs, key=lambda r: r["ttft_p95"])
        else:
            break
    return best, best_res
