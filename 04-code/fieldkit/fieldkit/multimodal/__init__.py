"""fieldkit.multimodal (Definitive Edition, backfill B1, Chapters 13 and 11): inputs that are not typed text.

Modules: voice (word error rate, critical-slot error, read-back confirmation with a keypad fallback, the turn
latency budget and barge-in), photos (intake checks for claim photos: resolution, capture metadata that is
evidence of nothing on its own, near-duplicates across claims, a model description that stays a draft), pages
(page images routed between the OCR text path and a vision-language model, with a region-grounding gate and
region-level lineage).

Everything measured with this package is labeled synthetic (seed 21): stand-in calls, transcripts, photos,
pages, model behavior, latencies and relative costs chosen to make the methods visible. Case VX-1321 (voice
and photos, stand-in insurer Wrenfield Mutual) and case PI-1121 (pages, stand-in shipper Tessaline Freight).
No vendor's model or speech engine was measured, and nothing here is a Caldwell, Greystone or Pennant event."""
from . import voice, photos, pages  # noqa: F401
