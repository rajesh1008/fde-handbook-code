"""The Chapter 19 replay sets: labeled synthetic stand-ins (seed 19) for the workshop's added sections.

Nothing here is Caldwell data and nothing here is a new engagement event. The C11 replay set is 2,000
stand-in extraction outputs with designed counts of ten defect classes; the repair outcomes are designed
counts for a stand-in model asked once to fix its own output; the review-desk volumes are the workshop's
published shadow bands spread over a stand-in hourly profile, with stand-in handle times.
"""
import hashlib

SEED = 19
CASE = "WS-1931"
NOTE = ("Labeled synthetic (workshop replay sets, case WS-1931, seed 19): stand-in extraction outputs, defect "
        "counts, repair outcomes, trajectories, volumes and handle times chosen to make the methods visible. "
        "Not Caldwell data, not a new engagement event, not a published study and not a vendor's model.")


def u(*key) -> float:
    h = hashlib.sha256("|".join(map(str, (SEED,) + key)).encode()).hexdigest()
    return int(h[:12], 16) / 16 ** 12


def pick(keys, k, *salt):
    return sorted(keys, key=lambda x: u(*salt, x))[:k]


N_OUTPUTS = 2000
# (class, documents, what the stand-in model emitted)
DEFECTS = [
    ("truncated JSON", 12, "output cut off mid-object"),
    ("prose around the JSON", 20, "a sentence before the object"),
    ("required field missing", 24, "loss_location left out"),
    ("property not in the contract", 16, "an extra 'adjuster_note'"),
    ("loss type outside the enum", 30, "'flood' or 'storm'"),
    ("date not RFC 3339", 28, "'04/05/2026' style"),
    ("claimant name over 30 characters", 10, "a correct, long name"),
    ("wrong JSON type", 14, "injury_reported as true/false"),
    ("citation missing or without a page", 18, "cause_code uncited, or 'see attached'"),
    ("water loss without a cause code", 12, "V-118 not met"),
]
# one repair attempt with the validator's errors: (fixed and right, fixed but wrong, still invalid)
REPAIR = {
    "truncated JSON": (11, 0, 1),
    "prose around the JSON": (20, 0, 0),
    "required field missing": (9, 2, 13),
    "property not in the contract": (16, 0, 0),
    "loss type outside the enum": (18, 6, 6),
    "date not RFC 3339": (21, 3, 4),
    "claimant name over 30 characters": (0, 0, 10),     # never sent for repair: the contract routes it
    "wrong JSON type": (14, 0, 0),
    "citation missing or without a page": (12, 0, 6),
    "water loss without a cause code": (7, 1, 4),
}
DAY_FIRST = 9          # of the 28 ambiguous dates, written day first
NAMES = ["Emily Carter", "Marcus Bell", "Ana Lucia Ferreira", "Tom Okafor", "Priya Raman", "Jonah Whitley",
         "Grace Huang", "Luis Ortega", "Hannah Novak", "Sam Adeyemi"]
LONG_NAMES = ["Maria Guadalupe Hernandez-Castillo", "Alexandra Konstantinopoulou-Bright",
              "Jean-Baptiste Montgomery-Okonkwo", "Christopher Wellington Ashby III",
              "Siobhan Fitzgerald-MacGillivray", "Bartholomew Achterberg-Vanderveen",
              "Oluwaseun Adebayo-Williamson Jr.", "Anastasia Romanova-Kittredge-Lowe",
              "Maximilian von Hohenberg-Lindqvist", "Guinevere Pemberton-Abernathy Ross"]
CAUSES = ["WL-03", "WL-01", "WL-07", "WL-11"]

# ---- trajectory replay: documents per channel and the planner variant (stand-in rates per trial)
TRAJ_DOCS = 200
TRIALS = 8
PLANNER = dict(early_frontier=0.035, skip_claim_match=0.015)

# ---- the pilot review desk: the workshop's shadow bands over ten days, spread over a stand-in hourly profile
SHADOW_DOCS, SHADOW_DAYS_N = 2410, 10
BANDS = dict(review=714, escalate=189)                 # published in the workshop's shadow run listing
HOURS = list(range(8, 18))
PROFILE = [0.06, 0.12, 0.14, 0.13, 0.10, 0.08, 0.11, 0.11, 0.09, 0.06]
# review 60 s and escalation 240 s are the chapter's own cost-model times (Listing 19.1); decide-first 90 s is a stand-in
HANDLE = {"review, AI draft first": 1.0, "review, decide first": 1.5, "escalate": 4.0}
IN_SCOPE_MONTH, WORK_DAYS = 11244, 21          # signed in-scope volume (Table 19.1); 21 working days is a stand-in
WAIT_T_MIN, WAIT_TARGET, MAX_UTIL, SHRINKAGE = 30.0, 0.10, 0.80, 0.30
