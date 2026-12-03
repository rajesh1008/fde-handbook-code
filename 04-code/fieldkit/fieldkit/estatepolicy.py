"""Estate policy checks on published identity, network, pin and review evidence.

The functions measure records that earlier chapters already printed: the fourteen-check
parity days, the stand-in model catalog 75 days after extract-2026-04, Greystone's day-89
review findings, and each estate's recorded pin and residency rule. They do not invent
new engagement events.
"""
from __future__ import annotations

IDENTITY = ("I1", "I2", "I3")
NETWORK = ("N1", "N2", "N3")
IDENTITY_NETWORK = IDENTITY + NETWORK

# Recorded parity failures from 04-code/ch20/output/parity.txt. An empty list is 14/14.
PARITY_DAYS = {
    ("Caldwell", 100): (),
    ("Pennant EU", 102): ("I1", "M1", "L1", "L2", "E1", "C1"),
    ("Pennant EU", 106): ("N3", "M2", "C2"),
    ("Pennant EU", 109): ("M2",),
    ("Pennant EU", 116): (),
    ("Greystone", 113): ("I1", "I2", "I3", "N2", "M3", "E1", "C1"),
    ("Greystone", 117): ("L2", "E1", "C1"),
    ("Greystone", 120): (),
}

# Published OBO recheck counts from 04-code/ch17/output/obo_recheck.txt.
OBO = {
    "searches": 600,
    "results": 3000,
    "design_a_wrong": 105,
    "other_unit": 83,
    "temporal": 22,
    "design_b_wrong": 0,
    "design_b_withheld": 105,
}

# Stand-in catalog lags, in days from first release of each version in that region.
# None means the version is not offered. NOW = 75 is the published comparison date.
NOW = 75
LAG = {
    "aws": {
        "us-east-1": {"extract-2025-10": 0, "extract-2026-01": 0, "extract-2026-04": 0},
        "us-west-2": {"extract-2025-10": 9, "extract-2026-01": 7, "extract-2026-04": 14},
    },
    "azure": {
        "eastus2": {"extract-2025-10": 0, "extract-2026-01": 3, "extract-2026-04": 4},
        "westus3": {"extract-2025-10": 21, "extract-2026-01": 18, "extract-2026-04": 27},
        "centralus": {"extract-2025-10": 30, "extract-2026-01": 44, "extract-2026-04": None},
    },
    "gcp": {
        "us-central1": {"extract-2025-10": 0, "extract-2026-01": 0, "extract-2026-04": 3},
        "europe-west4": {"extract-2025-10": 35, "extract-2026-01": 62, "extract-2026-04": None},
    },
}

# Published estate residency and pins (estate_configs.py and the recorded EU pin change).
ESTATES = {
    "Caldwell": {
        "cloud": "aws", "region": "us-east-1",
        "allowed_regions": ("us-east-1", "us-west-2"),
        "pin": "extract-2026-04", "log_sink": "customer",
    },
    "Greystone": {
        "cloud": "azure", "region": "westus3",
        "allowed_regions": ("westus3", "centralus"),
        "pin": "extract-2026-04", "log_sink": "customer",
    },
    "Pennant US": {
        "cloud": "gcp", "region": "us-central1",
        "allowed_regions": ("us-central1",),
        "pin": "extract-2026-04", "log_sink": "customer",
    },
    "Pennant EU": {
        "cloud": "gcp", "region": "europe-west4",
        "allowed_regions": ("europe-west4",),
        "pin": "extract-2026-01", "log_sink": "customer",
    },
}

# Greystone day-89 review, taken from 04-code/ch17/output/greystone_review.txt, as a
# structured environment document the policy pack can scan. Remediated values are the
# changes the review itself required, not a new event.
GREYSTONE_DAY89 = {
    "credential": "static_key",
    "egress": "*.openai.azure.com",
    "private_dns": "template_created",
    "release": "app_identity_no_recheck",
}
GREYSTONE_REMEDIATED = {
    "credential": "workload",
    "egress": "pe-openai.named",
    "private_dns": "provider_hub_zone",
    "release": "obo_recheck_ehr",
}

# The five stand-in scanner rules from 04-code/ch20/iac_check.py, written against the
# fields a rendered resource has. On a review document they can only fire when the
# review itself stated the field.
BASE_RULES = (
    # Resource-level rules apply only when the document states that field. A review
    # that never mentioned tags or public access must not fail those checks.
    ("public network access disabled",
     lambda e: "public_network_access" not in e or not e.get("public_network_access")),
    ("diagnostics to the customer's log sink",
     lambda e: "type" not in e or e.get("type") not in {"storage_account", "log_sink", "runner"}
     or e.get("diagnostics") == "customer"),
    ("required tags present",
     lambda e: "tags" not in e or {"owner", "cost-center", "data-class"} <= set(e.get("tags", {}))),
    ("region inside the residency rule",
     lambda e: "region" not in e or e.get("region") in e.get("allowed_regions", (e.get("region"),))),
    ("no key-based credential",
     lambda e: ("credential" not in e and "key_based" not in e)
     or not e.get("key_based", e.get("credential") == "static_key")),
)

REVIEW_RULES = (
    ("customer-held identity, no vendor-held secret", lambda e: e.get("credential") != "static_key"),
    ("named endpoint only, no wildcard destination", lambda e: "*" not in str(e.get("egress", ""))),
    ("no vendor-created private DNS", lambda e: e.get("private_dns") != "template_created"),
    ("on-behalf-of release with a rights recheck", lambda e: e.get("release") == "obo_recheck_ehr"),
)


def family_share(failing, family=IDENTITY_NETWORK):
    """How many of a recorded failing-check list sit in a named family (default: I* and N*)."""
    failing = tuple(failing)
    hit = tuple(c for c in failing if c in family)
    return {
        "failing": len(failing),
        "in_family": len(hit),
        "codes": hit,
        "share": (len(hit) / len(failing)) if failing else 0.0,
    }


def first_deploy_day(customer):
    """The earliest recorded parity day for a customer (Caldwell's is already 14/14)."""
    days = sorted(d for (c, d) in PARITY_DAYS if c == customer)
    if not days:
        raise KeyError(customer)
    return days[0]


def first_deploy_share(customer, family=IDENTITY_NETWORK):
    day = first_deploy_day(customer)
    return {"customer": customer, "day": day, **family_share(PARITY_DAYS[(customer, day)], family)}


def offered(cloud, region, version, now=NOW):
    """True when the stand-in catalog offers this version in this region by day `now`."""
    lag = LAG[cloud][region][version]
    return lag is not None and lag <= now


def versions_in(cloud, region, now=NOW):
    return tuple(v for v, lag in LAG[cloud][region].items() if lag is not None and lag <= now)


def latest_in(cloud, region, now=NOW):
    offered_versions = versions_in(cloud, region, now)
    if not offered_versions:
        return None
    return max(offered_versions)


def pin_sites(estate, version, now=NOW):
    """Where a pin is offered inside the residency rule, and where it is offered outside it."""
    cloud = estate["cloud"]
    inside, outside = [], []
    for c, regions in LAG.items():
        for region in regions:
            if not offered(c, region, version, now):
                continue
            if c == cloud and region in estate["allowed_regions"]:
                inside.append(f"{c}:{region}")
            else:
                outside.append(f"{c}:{region}")
    return {"inside": tuple(inside), "outside": tuple(outside)}


def pin_resolves(estate, version=None, now=NOW):
    version = version or estate["pin"]
    sites = pin_sites(estate, version, now)
    return bool(sites["inside"])


def shareable_versions(estates, versions=("extract-2025-10", "extract-2026-01", "extract-2026-04"), now=NOW):
    """Versions that every named estate can pin inside its own residency rule."""
    names = list(estates)
    rows = []
    for version in versions:
        ok = [n for n in names if pin_resolves(estates[n], version, now)]
        rows.append({
            "version": version,
            "estates_ok": tuple(ok),
            "estates_refused": tuple(n for n in names if n not in ok),
            "shareable": len(ok) == len(names),
        })
    return rows


def scan(doc, rules):
    """Return the rule names that fail on a single environment document."""
    return tuple(name for name, ok in rules if not ok(doc))


def pack_coverage(review_findings, pack_findings):
    """How many of a written review's findings a policy pack also raises.

    `review_findings` and `pack_findings` are iterables of rule names. The review pack
    uses the same names as the written findings, so coverage is the size of the intersection.
    """
    review, pack = set(review_findings), set(pack_findings)
    caught = tuple(sorted(review & pack))
    missed = tuple(sorted(review - pack))
    return {"review": len(review), "caught": len(caught), "missed": len(missed),
            "caught_names": caught, "missed_names": missed}


def compare_packs(doc, review_names=None):
    """Base IaC pack against the four review rules, on one document."""
    review_names = tuple(review_names) if review_names is not None else tuple(n for n, _ in REVIEW_RULES)
    base = scan(doc, BASE_RULES)
    review = scan(doc, REVIEW_RULES)
    # The base pack's only overlapping concern is vendor-held key material.
    mapped_base = tuple(n for n in review_names if n == "customer-held identity, no vendor-held secret"
                        and "no key-based credential" in base)
    return {
        "base_findings": base,
        "review_findings": review,
        "base_coverage": pack_coverage(review_names, mapped_base),
        "review_coverage": pack_coverage(review_names, review),
    }


def sovereignty_ledger(name, estate=None, pin=None, now=NOW):
    """What a residency rule can still refuse for one published estate and pin."""
    estate = dict(estate or ESTATES[name])
    pin = pin or estate["pin"]
    sites = pin_sites(estate, pin, now)
    latest = latest_in(estate["cloud"], estate["region"], now)
    refusals = []
    if not sites["inside"]:
        refusals.append(f"pin {pin} is not offered in any allowed region")
    if estate.get("log_sink") != "customer":
        refusals.append("logs are not in the customer's sink")
    return {
        "estate": name,
        "region": estate["region"],
        "allowed_regions": estate["allowed_regions"],
        "pin": pin,
        "latest_in_region": latest,
        "pin_equals_latest": pin == latest,
        "pin_offered_inside": sites["inside"],
        "pin_offered_outside": sites["outside"],
        "log_sink": estate.get("log_sink"),
        "resolves": not refusals,
        "refusals": tuple(refusals),
    }


def failover_ledger(name, failover_region, pin=None, now=NOW):
    """The same pin, restricted to a single failover region (Greystone centralus)."""
    estate = dict(ESTATES[name])
    pin = pin or estate["pin"]
    narrowed = dict(estate, region=failover_region, allowed_regions=(failover_region,))
    return sovereignty_ledger(f"{name} failover {failover_region}", narrowed, pin, now)
