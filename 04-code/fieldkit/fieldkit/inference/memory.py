"""Memory arithmetic for private inference: weights, KV cache per token, and how many sequences fit."""
from __future__ import annotations
import math
import random
from .world import ModelShape, Card, GB, USABLE, RUNTIME_GB, BLOCK_TOKENS, MAX_CONTEXT

BITS = {"fp16": 16, "int8": 8, "int4": 4}


def weight_bytes(shape: ModelShape, fmt: str = "fp16", group: int = 128) -> float:
    """Weights at `fmt`; quantized formats add one fp16 scale per `group` weights (an approximation)."""
    b = shape.params * BITS[fmt] / 8
    if fmt != "fp16":
        b += shape.params / group * 2
    return b


def kv_bytes_per_token(shape: ModelShape, kv_fmt: str = "fp16") -> int:
    """K and V, for every layer and every KV head: 2 x layers x kv_heads x head_dim x bytes."""
    return int(2 * shape.layers * shape.kv_heads * shape.head_dim * BITS[kv_fmt] // 8)


def free_for_kv(shape: ModelShape, card: Card, fmt: str = "fp16", n_cards: int = 1) -> float:
    return n_cards * (card.mem_gb * GB * USABLE - RUNTIME_GB * GB) - weight_bytes(shape, fmt)


def fit(shape: ModelShape, card: Card, fmt: str = "fp16", kv_fmt: str = "fp16", n_cards: int = 1,
        context: int = MAX_CONTEXT) -> dict:
    """Sequences that fit if each one reserves `context` tokens of KV cache."""
    free = free_for_kv(shape, card, fmt, n_cards)
    per_seq = kv_bytes_per_token(shape, kv_fmt) * context
    seqs = max(0, math.floor(free / per_seq)) if free > 0 else 0
    return {"model": shape.name, "card": card.name, "n_cards": n_cards, "fmt": fmt, "kv_fmt": kv_fmt,
            "weights_gb": round(weight_bytes(shape, fmt) / GB, 2), "free_gb": round(free / GB, 2),
            "kv_per_token_kib": kv_bytes_per_token(shape, kv_fmt) / 1024, "context": context,
            "seqs": seqs, "fits": free > 0 and seqs >= 1}


def lint_plan(shape: ModelShape, card: Card, fmt: str, n_cards: int, need_seqs: int, mean_tokens: float,
              kv_fmt: str = "fp16") -> list[str]:
    """Refuse a serving plan whose weights do not fit or whose KV cache cannot hold the needed concurrency."""
    p = []
    free = free_for_kv(shape, card, fmt, n_cards)
    if free <= 0:
        p.append(f"weights {weight_bytes(shape, fmt) / GB:.1f} GB do not fit in {n_cards} x {card.name} "
                 f"({n_cards * (card.mem_gb * USABLE - RUNTIME_GB):.1f} GB usable)")
        return p
    cap = math.floor(free / (kv_bytes_per_token(shape, kv_fmt) * mean_tokens))
    if cap < need_seqs:
        p.append(f"KV cache holds {cap} sequence{'' if cap == 1 else 's'} of {mean_tokens:,.0f} tokens; "
                 f"the plan needs {need_seqs}")
    return p


def lengths(n: int, seed: int, prompt=(2000, 0.55, (200, 7000)), output=(260, 0.60, (20, 1100))):
    rnd = random.Random(seed)
    out = []
    for _ in range(n):
        p = int(min(max(rnd.lognormvariate(math.log(prompt[0]), prompt[1]), prompt[2][0]), prompt[2][1]))
        o = int(min(max(rnd.lognormvariate(math.log(output[0]), output[1]), output[2][0]), output[2][1]))
        out.append((p, o))
    return out


def paged_vs_reserved(shape: ModelShape, card: Card, fmt: str, n_cards: int, seqs: list, kv_fmt="fp16",
                      reserve: int = MAX_CONTEXT, block: int = BLOCK_TOKENS) -> dict:
    """How many of these sequences fit at once if each reserves `reserve` tokens, against paged blocks."""
    free = free_for_kv(shape, card, fmt, n_cards)
    kv = kv_bytes_per_token(shape, kv_fmt)
    reserved = math.floor(free / (kv * reserve))
    used = 0.0; paged = 0; frag = 0
    for p, o in seqs:
        need = math.ceil((p + o) / block) * block
        if used + need * kv > free:
            break
        used += need * kv; paged += 1; frag += need - (p + o)
    actual = sum(p + o for p, o in seqs[:paged])
    return {"reserved": reserved, "paged": paged, "ratio": round(paged / reserved, 2) if reserved else None,
            "reserved_waste": round(1 - (sum(p + o for p, o in seqs[:reserved]) / (reserved * reserve)), 4)
            if reserved else None,
            "paged_fragmentation": round(frag / (actual + frag), 4) if paged else None}
