"""Inference unit economics and FinOps: cost per request at a utilization, monthly TCO, commitments,
showback by cost center and a spend anomaly check. Every price is a stand-in."""
from __future__ import annotations
import math
import random
from statistics import median
from .world import HOURLY, BUSINESS_DAYS, WEEKEND_DAYS, WEEKEND_SHARE

HOURS_MONTH = 730
API_IN, API_OUT = 0.60, 2.40          # stand-in $ per million tokens, in-region provider endpoint
OPS_HOURS, OPS_RATE = 24, 95.0        # stand-in: patching, on-call and capacity reviews per month
EVAL_MONTHLY = 380.0                  # stand-in: quarterly re-evaluation of the served build, per month
STORAGE_MONTHLY = 60.0                # stand-in: weights, images and logs in the customer's account
COMMIT_DISCOUNT = 0.35                # stand-in: one-year commitment, all hours paid
REWORK = 2.10                         # stand-in $ to fix one wrong document downstream


def monthly_requests() -> float:
    day = sum(HOURLY)
    return day * BUSINESS_DAYS + day * WEEKEND_SHARE * WEEKEND_DAYS


def api_cost_per_request(tok_in: float, tok_out: float) -> float:
    return (tok_in * API_IN + tok_out * API_OUT) / 1e6


def cost_per_1k(price_hour_replica: float, rate_at_slo: float, utilization: float) -> float:
    """$ per 1,000 requests for a replica that can serve `rate_at_slo` req/s and is busy `utilization` of the time."""
    return price_hour_replica / (rate_at_slo * 3600 * utilization) * 1000


def break_even_utilization(price_hour_replica: float, rate_at_slo: float, api_per_request: float) -> float:
    return price_hour_replica / (rate_at_slo * 3600 * api_per_request)


def hourly_need(per_replica: float, floor: int, spare: int = 1) -> list[int]:
    return [max(floor, math.ceil(h / 3600 / per_replica - 1e-9) + spare) for h in HOURLY]


def ownership() -> float:
    return OPS_HOURS * OPS_RATE + EVAL_MONTHLY + STORAGE_MONTHLY


def always_on(replicas: int, price_hour_replica: float) -> float:
    return replicas * HOURS_MONTH * price_hour_replica


def scheduled(need: list[int], floor: int, price_hour_replica: float) -> float:
    """Business days follow the hourly need; weekend and holiday hours run at the floor."""
    bd = sum(need) * BUSINESS_DAYS
    other = (HOURS_MONTH - 24 * BUSINESS_DAYS) * floor
    return (bd + other) * price_hour_replica


def replica_hours_profile(need: list[int], floor: int) -> list[int]:
    """Replicas running in each hour of a 730-hour month (business days first, then floor hours)."""
    hrs = need * BUSINESS_DAYS
    return hrs + [floor] * (HOURS_MONTH - len(hrs))


def commit_plan(need: list[int], floor: int, price_hour_replica: float, discount: float = COMMIT_DISCOUNT) -> dict:
    prof = replica_hours_profile(need, floor)
    best = None
    rows = []
    for k in range(0, max(prof) + 1):
        committed = k * HOURS_MONTH * price_hour_replica * (1 - discount)
        burst = sum(max(0, r - k) for r in prof) * price_hour_replica
        rows.append((k, committed + burst))
        if best is None or committed + burst < best[1]:
            best = (k, committed + burst)
    # the k-th replica is worth committing when it runs more than (1 - discount) of the month
    share = {k: sum(1 for r in prof if r >= k) / HOURS_MONTH for k in range(1, max(prof) + 1)}
    return {"rows": rows, "best_k": best[0], "best_cost": best[1], "on_demand": rows[0][1], "busy_share": share}


def tco(compute: float) -> dict:
    own = ownership()
    return {"compute": compute, "ownership": own, "total": compute + own}


def cost_per_correct(cost_per_request: float, error_rate: float, rework: float = REWORK) -> float:
    return (cost_per_request + error_rate * rework) / (1 - error_rate)


# Showback: a month of requests by cost-center tag (designed shares, labeled synthetic)
TAGS = {"claims-ops": 0.46, "underwriting": 0.27, "legal": 0.09, "customer-care": 0.07, "(untagged)": 0.11}
MAX_UNTAGGED = 0.05


def showback(total_requests: float, blended_per_request: float) -> dict:
    rows = {k: (v * total_requests, v * total_requests * blended_per_request) for k, v in TAGS.items()}
    flags = []
    if TAGS["(untagged)"] > MAX_UNTAGGED:
        flags.append(f"untagged spend {TAGS['(untagged)']:.0%} exceeds {MAX_UNTAGGED:.0%}: no chargeback "
                     f"until every caller sends a cost-center tag")
    return {"rows": rows, "flags": flags}


def daily_series(seed: int, days: int = 30, storm_day: int = 19, storm_factor: float = 2.6,
                 storm_center: str = "customer-care") -> list[dict]:
    """Daily requests per cost center; on `storm_day` one caller retries on timeouts (designed)."""
    rnd = random.Random(seed)
    base = monthly_requests() / 30
    out = []
    for d in range(1, days + 1):
        wk = 0.35 if d % 7 in (6, 0) else 1.0
        row = {k: base * v * wk * rnd.uniform(0.93, 1.07) for k, v in TAGS.items()}
        if d == storm_day:
            row[storm_center] *= storm_factor
        out.append({"day": d, **row, "total": sum(row.values())})
    return out


def anomalies(series: list[dict], key: str, k: float = 4.0, window: int = 14) -> list[int]:
    """Days whose value exceeds the median of the same weekday type in the previous `window` days by k MADs."""
    flagged = []
    for i, r in enumerate(series):
        same = [s[key] for s in series[max(0, i - window):i] if (s["day"] % 7 in (6, 0)) == (r["day"] % 7 in (6, 0))]
        if len(same) < 4:
            continue
        m = median(same); mad = median(abs(x - m) for x in same) or 1.0
        if r[key] > m + k * 1.4826 * mad:
            flagged.append(r["day"])
    return flagged
