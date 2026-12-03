"""Tamarack Inference Desk: a labeled synthetic private-inference lab (case TI-1709, seed 17).

Tamarack is a stand-in document desk (summaries and field extraction over long customer documents) served
from the customer's own account. The model shapes are illustrative transformer configurations, the
accelerator cards are stand-ins (not vendor specifications), the prices are stand-ins, the arrival stream
is drawn from random.Random with a stated seed, and the quality counts are designed. It is not a
Caldwell, Greystone, Pennant, Northline, Meridian, Solstice or Larkspur event, and not a published
benchmark. Replace every number with the customer's measured ones before quoting a plan.
"""
from __future__ import annotations
from dataclasses import dataclass

SEED = 17
CASE = "TI-1709"
DESK = "Tamarack Inference Desk"
NOTE = ("Labeled synthetic (seed 17, case TI-1709): illustrative model shapes, stand-in accelerator cards and "
        "prices, a seeded arrival stream and designed quality counts; not a Caldwell, Greystone, Pennant, "
        "Northline, Meridian, Solstice or Larkspur event; not vendor specifications; not a published benchmark.")
GB = 1e9          # decimal gigabytes throughout


@dataclass(frozen=True)
class ModelShape:
    name: str
    params: float      # parameters
    layers: int
    q_heads: int
    kv_heads: int      # kv_heads < q_heads is grouped-query attention; 1 is multi-query
    head_dim: int


@dataclass(frozen=True)
class Card:
    name: str
    mem_gb: float      # memory on the card
    bw_gbs: float      # memory bandwidth, GB/s
    tflops: float      # dense 16-bit throughput, TFLOP/s
    price_hour: float  # stand-in on-demand price, $ per card-hour


SHAPES = {
    "T-8B": ModelShape("T-8B", 8.0e9, 32, 32, 8, 128),
    "T-8B-mha": ModelShape("T-8B-mha", 8.0e9, 32, 32, 32, 128),
    "T-70B": ModelShape("T-70B", 70.0e9, 80, 64, 8, 128),
}
CARDS = {
    "G24": Card("G24", 24, 900, 120, 0.90),
    "G48": Card("G48", 48, 860, 180, 1.60),
    "G80": Card("G80", 80, 2000, 400, 4.10),
}
# Serving-engine constants (stand-ins): usable share of card memory, runtime reserve per card,
# achieved share of peak bandwidth and of peak compute, fixed per-step overhead, tensor-parallel overhead.
USABLE = 0.90
RUNTIME_GB = 1.5
BW_EFF = 0.75
MFU_PREFILL = 0.45
MFU_DECODE = 0.50
STEP_OVERHEAD_S = 0.004
TP_OVERHEAD_S = 0.0015
BLOCK_TOKENS = 16
MAX_CONTEXT = 8192

# Workload (stand-in): prompt and output lengths are lognormal around these medians, clipped.
PROMPT_MEDIAN, PROMPT_SIGMA, PROMPT_CLIP = 2000, 0.55, (200, 7000)
OUTPUT_MEDIAN, OUTPUT_SIGMA, OUTPUT_CLIP = 260, 0.60, (20, 1100)
# Requests per hour on a business day, hour 0 to 23 (stand-in).
HOURLY = [1800, 1200, 900, 900, 1200, 2700, 6600, 13800, 22200, 25800, 27000, 28200,
          24600, 26400, 27600, 25800, 21000, 14400, 9000, 6600, 5100, 3900, 3000, 2400]
BUSINESS_DAYS, WEEKEND_DAYS, WEEKEND_SHARE = 21, 9, 0.18
SLO = {"ttft_p95_s": 2.0, "tpot_p95_s": 0.080}

# Data classes and the residency boundary
CLASSES = ("public", "internal", "restricted")
CLASS_SHARE = {"public": 0.15, "internal": 0.45, "restricted": 0.40}
HOME_REGION = "region-1"
