"""Routing and failover inside a residency boundary: endpoint registry, a route lint, cold start and zones."""
from __future__ import annotations
import math
from dataclasses import dataclass, field
from .world import CLASSES, HOME_REGION, GB

LOAD_GBS = 1.2          # stand-in: weight load rate from in-account object storage, GB/s
WARMUP_S = 40.0         # stand-in: engine start, graph capture and health check


@dataclass(frozen=True)
class Endpoint:
    name: str
    region: str
    zone: str
    boundary: str              # "private" (inside the customer's account) or "external"
    model_digest: str          # what actually answers; a different digest is a different model
    evaluated: bool = True     # passed the customer's evaluation as a release (Chapter 16)


@dataclass
class RouteTable:
    endpoints: dict
    routes: dict                       # data class -> ordered endpoint names (primary first)
    allowed_regions: dict = field(default_factory=dict)   # data class -> set of regions
    allow_external: dict = field(default_factory=dict)    # data class -> bool
    health: dict = field(default_factory=dict)            # interval_s, fail_after, breaker_open_s


def lint_routes(rt: RouteTable, primary_digest: str) -> list[str]:
    p = []
    for c in CLASSES:
        names = rt.routes.get(c, [])
        if not names:
            p.append(f"{c}: no route"); continue
        eps = [rt.endpoints[n] for n in names]
        for e in eps:
            if e.boundary == "external" and not rt.allow_external.get(c, False):
                p.append(f"{c}: {e.name} is outside the boundary and {c} data may not leave it")
            if e.region not in rt.allowed_regions.get(c, {HOME_REGION}):
                p.append(f"{c}: {e.name} is in {e.region}, not an approved region for {c}")
            if e.model_digest != primary_digest and not e.evaluated:
                p.append(f"{c}: fallback {e.name} answers with model {e.model_digest}, which has not passed "
                         f"the evaluation gate")
        zones = {(e.region, e.zone) for e in eps}
        if len(zones) < 2:
            p.append(f"{c}: every route is in one failure domain {sorted(zones)[0]}")
    h = rt.health
    for k in ("interval_s", "fail_after", "breaker_open_s"):
        if k not in h:
            p.append(f"health: {k} not set")
    return p


def cold_start_s(weights_bytes: float) -> float:
    return weights_bytes / (LOAD_GBS * GB) + WARMUP_S


def detection_s(health: dict) -> float:
    return health.get("interval_s", 0) * health.get("fail_after", 0)


def replicas_needed(rate: float, per_replica: float) -> int:
    return max(1, math.ceil(rate / per_replica - 1e-9))


def plan(peak_rate: float, per_replica: float) -> dict:
    """N for peak, N+1 for a lost replica, and two zones each able to carry the peak for a lost zone."""
    n = replicas_needed(peak_rate, per_replica)
    return {"peak_rate": peak_rate, "per_replica": per_replica, "n": n, "n_plus_1": n + 1, "zone_safe": 2 * n}
