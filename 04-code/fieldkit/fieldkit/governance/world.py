"""Labeled synthetic world for Chapter 21's governance labs (case GV-2122, seed 22).

A stand-in lender, the Solstice Decision Desk's credit-line unit, operating in the United States and in one
EU member state, plus a stand-in employment screen and a stand-in public-sector pilot. Counts are designed
(chosen to teach), not sampled from any customer; the factor contributions of the declines are drawn from a
seeded generator. None of it is Caldwell, Greystone, Pennant or Harbourline data, and none of it is an
engagement event. People named here are fictional."""
import copy, random
from . import sources as S

SEED = 22
NOTE = "Labeled synthetic (case GV-2122, seed 22): designed counts and stand-in records; not customer data, not an engagement event."

# ---------------------------------------------------------------- fairness: lending models (designed counts)
LENDING = {
    "M0 base (with device signal)": dict(sel={"under 62": (975, 1500), "62 and over": (245, 500)}, bad=(50, 1220),
                                         note="uses app-device and channel signals"),
    "M1 device signal removed": dict(sel={"under 62": (960, 1500), "62 and over": (280, 500)}, bad=(53, 1240),
                                     note="same features minus the device signal"),
    "M2 M1 plus cash-flow features": dict(sel={"under 62": (945, 1500), "62 and over": (300, 500)}, bad=(62, 1245),
                                          note="adds 12-month account cash-flow features"),
}
TOLERANCE_POINTS = 0.25          # set by the customer's head of credit risk (fictional: Dana Whitcombe)

# ---------------------------------------------------------------- fairness: employment screen (designed counts)
EMPLOY = {("Male", "White"): (135, 270), ("Male", "Black or African American"): (53, 110),
          ("Male", "Hispanic or Latino"): (49, 115), ("Male", "Asian"): (26, 57),
          ("Male", "Native Hawaiian or Pacific Islander"): (3, 8),
          ("Female", "White"): (104, 250), ("Female", "Black or African American"): (31, 100),
          ("Female", "Hispanic or Latino"): (43, 115), ("Female", "Asian"): (26, 65),
          ("Female", "Native Hawaiian or Pacific Islander"): (3, 10)}
EMPLOY_UNKNOWN = 40


def employ_by(axis):
    out = {}
    for (sx, rc), (k, n) in EMPLOY.items():
        key = sx if axis == "sex" else rc
        a, b = out.get(key, (0, 0)); out[key] = (a + k, b + n)
    return out


def employ_cells():
    return {f"{sx} x {rc}": v for (sx, rc), v in EMPLOY.items()}


def records(version):
    base = dict(decision="credit-line increase: approve or decline", domain="consumer credit (US) and EU unit",
                legal_frames=["ECOA-REGB", "EEOC-UGESP", "NYC-AEDT", "CO-ADMT", "EU-AIA", "GDPR"],
                groups_source="age band from the application; other groups only through a self-test reviewed by counsel (12 CFR 1002.5(b), 1002.15)",
                metric="impact ratio of approval rates with Katz interval, plus error rates by group (Ch 15.18)",
                metric_why="approval is the outcome applicants experience; error rates show whether it is accurate",
                metrics_not_chosen="equal PPV across groups: incompatible with equal TPR and FPR when base rates differ (Ch 15.18)",
                tolerance="0.25 points of bad rate among approvals", tolerance_set_by="head of credit risk",
                lda_search="M0, M1, M2 compared inside the tolerance; M1 chosen", small_groups="reported with intervals or excluded with a reason",
                monitoring="monthly impact ratio by group with interval, alarm if the upper bound falls below 0.8",
                owner="head of credit risk", signed="2026-11-20", review_due="2027-02-20",
                applicability="counsel (open: which tests apply in each jurisdiction)")
    if version == "v1":
        r = dict(base)
        r["legal_frames"] = ["ECOA-REGB", "CFPB-CIRC-2022-03", "EU-AIA-ORIG-10-5", "NIST-IR-8596"]
        r["metrics_not_chosen"] = ""; r["tolerance_set_by"] = "vendor"; r["lda_search"] = ""
        r["small_groups"] = "dropped"; r["applicability"] = "FDE: ECOA applies, AI Act does not"
        return r
    return base


# ---------------------------------------------------------------- contestability: 40 declines
FACTORS = ("utilization", "recent delinquency", "income volatility", "credit file age", "inquiries",
           "debt-to-income", "device signal")


def declines(version):
    rng = random.Random(SEED)
    out = []
    for i in range(40):
        contrib = {f: round(rng.gauss(0, 1), 3) for f in FACTORS}
        if version == "v2":
            contrib["device signal"] = 0.0          # M1 does not use it
        top = sorted(((v, f) for f, v in contrib.items() if v < 0))
        rid = f"D-{i + 1:03d}"
        prov = dict(input_digest=f"sha256:{rng.getrandbits(48):012x}", model_pin="credit-M1@2026-11-18" if version == "v2" else ("credit-M0@2026-09-30" if i % 7 else ""),
                    policy_version="CL-POL-7", threshold="0.62", reviewer="credit analyst" if i % 5 else "auto with review",
                    timestamp=f"2026-11-{1 + i % 28:02d}T10:{i:02d}:00Z")
        if version == "v1":
            reasons = ["did not meet internal standards"] if i % 4 == 0 else ["debt-to-income", "credit file age"]
            path = "" if i % 5 == 2 else "written appeal to credit operations"
            owner = "" if i % 5 == 2 else "credit operations lead"
            deadline = 0 if i % 5 == 2 else 30
        else:
            reasons = [f for v, f in top[:2]]
            path, owner, deadline = "written or online appeal; human re-review", "credit operations lead", 30
        rec = dict(id=rid, contrib=contrib, reasons=reasons, path=path, owner=owner, deadline_days=deadline, prov=prov)
        if version == "v2" and i % 4 == 1:          # 10 appeals
            rec.update(appealed=True, replayed=True, days_to_decision=12 + (i % 9) * 2)
            if i in (5, 13, 21):
                rec.update(outcome="overturned", overturn_cause="income documents not in the file at decision time")
            elif i == 29:
                rec.update(outcome="overturned", overturn_cause="stale delinquency record from the bureau feed")
            else:
                rec.update(outcome="upheld")
            if i == 33:
                rec["days_to_decision"] = 41
        out.append(rec)
    return out


# ---------------------------------------------------------------- purposes register
def purposes(version):
    rows = [
        dict(id="P1", name="credit-line decision support (score, reasons, human review of declines)", basis="contract (privacy owner)",
             automated_decision=True, significant_effect=True, dpia="done", owner="privacy officer (EU unit)", retention_ref="S04"),
        dict(id="P2", name="prompt and response logging for operations", basis="legitimate interests (assessment LIA-12)", screen_recorded=True,
             owner="platform owner", retention_ref="S01"),
        dict(id="P3", name="reuse of operations logs to evaluate a candidate model", basis="legitimate interests (assessment LIA-14)", reuse_of="P2",
             compatibility="compatibility assessment CA-3, signed", screen_recorded=True, owner="model risk lead", retention_ref="S06"),
        dict(id="P4", name="fairness testing by age band", basis="legal obligation and legitimate interests (privacy owner)", screen_recorded=True,
             owner="head of credit risk", retention_ref="S06"),
        dict(id="P5", name="bias testing with voluntarily reported ethnicity (EU unit)", basis="legitimate interests (privacy owner)",
             special_category=True, art9_condition="recorded by the privacy owner with counsel; AI Act Art 4a conditions logged",
             screen_recorded=True, owner="privacy officer (EU unit)", retention_ref="S15"),
        dict(id="P6", name="appeal handling and human re-review", basis="legal obligation (privacy owner)", screen_recorded=True,
             owner="credit operations lead", retention_ref="S05"),
        dict(id="P7", name="fine-tuning a reason-drafting model on analyst notes", basis="legitimate interests (assessment LIA-17)", screen_recorded=True,
             owner="model owner", retention_ref="S08"),
        dict(id="P8", name="vendor support access to production records", basis="contract (DPA schedule 2)", screen_recorded=True,
             owner="platform owner", retention_ref="S14"),
        dict(id="P9", name="usage analytics on the analyst review screen", basis="legitimate interests (assessment LIA-19)", screen_recorded=True,
             owner="product owner", retention_ref="S03"),
    ]
    if version == "v1":
        rows = copy.deepcopy(rows)
        rows[0]["dpia"] = ""; rows[2]["compatibility"] = ""; rows[4]["art9_condition"] = ""
        rows[6]["basis"] = ""; rows[6]["retention_ref"] = ""; rows[7]["owner"] = ""; rows[8]["screen_recorded"] = False
    return rows


# ---------------------------------------------------------------- retention schedule
D25M = 761      # 25 months, 12 CFR 1002.12(b)(1)
def stores(version):
    s = [
        dict(id="S01", name="prompt and response log", owner="platform owner", personal=True, set_days=190,
             min=[(183, "AI Act Art 26(6) at least six months, if the system is high-risk (counsel)")],
             max=[(190, "privacy notice amended after counsel's decision CD-4")]),
        dict(id="S02", name="gateway metadata (no content)", owner="platform owner", personal=False, set_days=400,
             min=[(183, "AI Act Art 26(6) at least six months, if high-risk (counsel)")], max=[(730, "records schedule RS-4")]),
        dict(id="S03", name="traces (content attributes stripped)", owner="SRE lead", personal=True, set_days=30,
             max=[(30, "records schedule RS-9")]),
        dict(id="S04", name="decision records (input digest, score, reasons, reviewer)", owner="credit operations lead", personal=True,
             set_days=1095, min=[(D25M, "12 CFR 1002.12(b)(1), 25 months after notice"), (1095, "Colorado SB 26-189: compliance records at least 3 years (counsel: whether these records are among them)")],
             max=[(2555, "records schedule RS-1, 7 years")], hold=True, auto_delete=True, hold_suspends_delete=True),
        dict(id="S05", name="appeal records", owner="credit operations lead", personal=True, set_days=1095, derived_from=["S04"],
             min=[(1095, "Colorado SB 26-189: compliance records at least 3 years (counsel)")], max=[(2555, "records schedule RS-1")],
             hold=True, auto_delete=True, hold_suspends_delete=True),
        dict(id="S06", name="evaluation and gold sets sampled from decisions", owner="model risk lead", personal=True, set_days=1460,
             derived_from=["S04"], outlive_reason="validation history kept for the model's life plus one review cycle (model-risk policy MR-3)",
             max=[(1825, "records schedule RS-6")]),
        dict(id="S07", name="fine-tune training snapshot (analyst notes)", owner="model owner", personal=True, set_days=730, derived_from=["S04"],
             max=[(730, "records schedule RS-6")]),
        dict(id="S08", name="fine-tuned reason-drafting weights", owner="model owner", personal=True, set_days=730, derived_from=["S07"],
             erasable=False, erasure_plan="retrain from S07 without the subject at the next scheduled refresh (at most 90 days); meanwhile suppress the subject in S06",
             max=[(730, "same as its training snapshot")]),
        dict(id="S09", name="embedding index of policy documents", owner="platform owner", personal=False, set_days=3650, derived_from=["S10"]),
        dict(id="S10", name="credit policy documents", owner="credit policy owner", personal=False, set_days=3650),
        dict(id="S11", name="backups of S01 and S04", owner="SRE lead", personal=True, set_days=28, derived_from=["S01", "S04"], erasable=False,
             erasure_plan="expire within 28 days, inside the one-month response window; re-apply logged erasures on any restore"),
        dict(id="S12", name="provider abuse-monitoring store", owner="model provider (contract)", personal=True, set_days=30,
             max=[(30, "provider DPA: 30 days")]),
        dict(id="S13", name="append-only audit log", owner="security lead", personal=True, set_days=2555, erasable=False,
             erasure_plan="keep the event, lose the person: the log holds keys and hashes, and the fields they point to are erased in S04", max=[(2555, "records schedule RS-1")]),
        dict(id="S14", name="support tickets with record extracts", owner="support lead", personal=True, set_days=365,
             max=[(365, "records schedule RS-8")]),
        dict(id="S15", name="bias-testing extract with special-category data", owner="privacy officer (EU unit)", personal=True, set_days=90,
             max=[(90, "AI Act Art 4a(1)(e): delete once bias corrected or at end of retention, whichever first (counsel)")]),
    ]
    if version == "v1":
        s = copy.deepcopy(s); by = {x["id"]: x for x in s}
        by["S01"]["set_days"] = 90; by["S01"]["max"] = [(90, "customer privacy notice: operations logs 90 days")]
        by["S06"]["outlive_reason"] = ""; by["S08"]["set_days"] = None; by["S08"]["erasure_plan"] = ""
        by["S14"]["owner"] = ""; by["S05"]["hold_suspends_delete"] = False; by["S15"]["set_days"] = 365
        by["S09"]["set_days"] = 3650
    return s


# ---------------------------------------------------------------- cards
def cards(version):
    sysc = dict(id="SYS-CL", type="system", generated=True, pin="credit-line system r7",
                sections={k: True for k in ("Decides", "Never decides", "Components", "Human oversight", "Limits and controls",
                                           "Monitoring", "Contest path", "Owners and contacts")},
                limits=[dict(text="new-to-credit applicants under-represented in validation", control="route to analyst", owner="credit operations lead")])
    mc = dict(id="MC-M1", type="model", generated=True, pin="credit-M1@2026-11-18",
              sections={k: True for k in ("Model Details", "Intended Use", "Factors", "Metrics", "Evaluation Data", "Training Data",
                                         "Quantitative Analyses", "Ethical Considerations", "Caveats and Recommendations")},
              claims=[dict(text="bad rate among approvals 4.27%", data="holdout-2026Q3", scorer="credit risk analytics", n=1240, interval="3.3% to 5.5%")],
              groups=[dict(group="62 and over", n=500), dict(group="under 62", n=1500)],
              limits=[dict(text="cash-flow features not validated for thin files", control="M2 not deployed", owner="head of credit risk")])
    ds = dict(id="DS-GOLD", type="dataset", generated=True, pin="gold-2026Q3 sha256:4c1e",
              sections={k: True for k in ("Motivation", "Composition", "Collection Process", "Preprocessing/cleaning/labeling", "Uses",
                                         "Distribution", "Maintenance")})
    out = [sysc, mc, ds]
    if version == "v1":
        out = copy.deepcopy(out)
        out[0]["sections"]["Never decides"] = False; out[0]["sections"]["Contest path"] = False
        out[1]["sections"]["Factors"] = False; out[1]["claims"][0].update(scorer="", interval="")
        out[1]["groups"][0]["n"] = None; out[1]["pin"] = ""; out[1]["generated"] = False
        out[2]["sections"]["Maintenance"] = False
        out[0]["limits"][0]["owner"] = ""
    return out


# ---------------------------------------------------------------- crosswalk
def _m(src, clause, **kw):
    d = dict(src=src, clause=clause); d.update(kw); return d


def controls(version):
    c = [
        dict(id="GV-01", text="AI system and component inventory, versioned", evidence="component register r3", owner="model risk lead",
             maps=[_m("NIST-AI-100-1", "GOVERN 1.6"), _m("OSFI-E23", "Principle 2.1"), _m("SR-26-2", "vendor and third-party products"), _m("ISO-42001", "")]),
        dict(id="GV-02", text="Decommissioning plan per component", evidence="decommissioning runbook", owner="platform owner",
             maps=[_m("NIST-AI-100-1", "GOVERN 1.7")]),
        dict(id="GV-03", text="Third-party model and data risk review", evidence="vendor risk file", owner="vendor risk lead",
             maps=[_m("NIST-AI-100-1", "GOVERN 6.1"), _m("SR-26-2", "vendor and third-party products")]),
        dict(id="GV-04", text="Intended use and context documented (system card)", evidence="system card SYS-CL", owner="product owner",
             maps=[_m("NIST-AI-100-1", "MAP 1.1"), _m("EU-AIA", "Art 11"), _m("CO-ADMT", "developer documentation")]),
        dict(id="GV-05", text="Human oversight defined and tested (Ch 18 review plan)", evidence="human review plan", owner="credit operations lead",
             maps=[_m("NIST-AI-100-1", "MAP 3.5"), _m("EU-AIA", "Art 14"), _m("OMB-M-25-21", "4(b)(v) oversight and accountability")]),
        dict(id="GV-06", text="Impact likelihood and magnitude assessed per group", evidence="harm register (Ch 15.17)", owner="head of credit risk",
             maps=[_m("NIST-AI-100-1", "MAP 5.1"), _m("OMB-M-25-21", "4(b)(ii) impact assessment")]),
        dict(id="GV-07", text="Fairness decision record with LDA search", evidence="fairness record FR-2", owner="head of credit risk",
             maps=[_m("NIST-AI-100-1", "MEASURE 2.11"), _m("EEOC-UGESP", "1607.4(D)"), _m("NYC-AEDT", "impact ratio"),
                   _m("EU-AIA", "Art 10(2)(f)"), _m("EU-AIA", "Art 10(2)(g)")]),
        dict(id="GV-08", text="Special-category data for bias testing under stated conditions", evidence="Art 4a log and purpose P5", owner="privacy officer (EU unit)",
             maps=[_m("EU-AIA", "Art 4a"), _m("GDPR", "Art 9")]),
        dict(id="GV-09", text="Adverse-outcome reasons from the factors actually used", evidence="reason accuracy test", owner="credit operations lead",
             maps=[_m("ECOA-REGB", "1002.9(b)(2)"), _m("CO-ADMT", "adverse-outcome notice"), _m("EU-AIA", "Art 86")]),
        dict(id="GV-10", text="Contest path with human re-review and deadline", evidence="appeal register", owner="credit operations lead",
             maps=[_m("GDPR", "Art 22(3)"), _m("NIST-AI-100-1", "MEASURE 3.3"), _m("CO-ADMT", "human review"), _m("OMB-M-25-21", "4(b)(vi) remedies or appeals")]),
        dict(id="GV-11", text="Purpose register and DPIA screen", evidence="purpose register", owner="privacy officer (EU unit)",
             maps=[_m("GDPR", "Art 6(1)"), _m("GDPR", "Art 35(1)"), _m("GDPR", "Art 35(3)"), _m("NIST-AI-100-1", "MEASURE 2.10")]),
        dict(id="GV-12", text="Retention schedule with floors, ceilings and owners", evidence="retention schedule", owner="records owner",
             maps=[_m("GDPR", "Art 5(1)(e)"), _m("EU-AIA", "Art 26(6)"), _m("ECOA-REGB", "1002.12(b)"), _m("CO-ADMT", "records 3 years"),
                   _m("HIPAA-164-316", "164.316(b)(2)(i)", note="documentation only; not a log or PHI retention rule")]),
        dict(id="GV-13", text="Erasure path through derived stores, rehearsed", evidence="erasure rehearsal", owner="privacy officer (EU unit)",
             maps=[_m("GDPR", "Art 17")]),
        dict(id="GV-14", text="Logs kept and protected", evidence="log design", owner="security lead",
             maps=[_m("EU-AIA", "Art 12"), _m("EU-AIA", "Art 19(1)"), _m("SOC2-TSC", "")]),
        dict(id="GV-15", text="Model card and datasheets generated from the register", evidence="cards MC-M1, DS-GOLD", owner="model risk lead",
             maps=[_m("NIST-AI-100-1", "MEASURE 2.9"), _m("NIST-AI-100-1", "MEASURE 2.8"), _m("EU-AIA", "Art 11")]),
        dict(id="GV-16", text="Monitoring with customer-computable metrics", evidence="monitoring plan (Section 21.6)", owner="model risk lead",
             maps=[_m("NIST-AI-100-1", "MANAGE 4.1"), _m("SR-26-2", "ongoing monitoring"), _m("OMB-M-25-21", "4(b)(iii) ongoing monitoring")]),
        dict(id="GV-17", text="Incident communication to affected parties", evidence="incident playbook (Ch 20.21)", owner="security lead",
             maps=[_m("NIST-AI-100-1", "MANAGE 4.3")]),
        dict(id="GV-18", text="Pre-deployment testing on the customer's data", evidence="evaluation suite (Ch 15)", owner="model risk lead",
             maps=[_m("OMB-M-25-21", "4(b)(i) pre-deployment testing"), _m("SR-26-2", "ongoing monitoring")]),
        dict(id="GV-19", text="Reviewer training and assessment", evidence="training records (Ch 18.8)", owner="credit operations lead",
             maps=[_m("OMB-M-25-21", "4(b)(iv) human training")]),
        dict(id="GV-20", text="End-user feedback channel", evidence="feedback queue", owner="product owner",
             maps=[_m("OMB-M-25-21", "4(b)(vii) end-user feedback"), _m("NIST-AI-100-1", "MEASURE 3.3")]),
        dict(id="GV-21", text="Fundamental rights impact assessment before first use (Art 27(1) names credit deployers)", evidence="FRIA draft", owner="privacy officer (EU unit)",
             maps=[_m("EU-AIA", "Art 27")]),
    ]
    if version == "v1":
        c = copy.deepcopy(c); by = {x["id"]: x for x in c}
        by["GV-07"]["maps"].append(_m("EU-AIA-ORIG-10-5", "Art 10(5)"))
        by["GV-09"]["maps"].append(_m("CFPB-CIRC-2022-03", "adverse action and complex algorithms"))
        by["GV-01"]["maps"].append(_m("SR-11-7", "SR 11-7"))
        by["GV-14"]["maps"].append(_m("NIST-IR-8596", "Cyber AI Profile", **{"as": "requirement"}))
        by["GV-01"]["maps"][3] = _m("ISO-42001", "A.6.2.4")
        by["GV-14"]["maps"][2] = _m("SOC2-TSC", "CC7.2")
        by["GV-12"]["maps"][4] = _m("HIPAA-164-316", "164.316(b)(2)(i)", applies="FDE: logs kept 6 years")
        by["GV-13"]["owner"] = ""; by["GV-02"]["evidence"] = ""
        by["GV-04"]["maps"].append(_m("EU-AIA", "Art 13"))
    return c


def sources_v1():
    s = copy.deepcopy(S.SOURCES)
    s["OSFI-E23"]["checked"] = "2026-06-15"
    return s


PROFILES = {
    "us-federal": dict(name="U.S. federal agency (OMB M-25-21, Section 508)", items=[
        ("OMB-M-25-21", "4(b)(i) pre-deployment testing"), ("OMB-M-25-21", "4(b)(ii) impact assessment"),
        ("OMB-M-25-21", "4(b)(iii) ongoing monitoring"), ("OMB-M-25-21", "4(b)(iv) human training"),
        ("OMB-M-25-21", "4(b)(v) oversight and accountability"), ("OMB-M-25-21", "4(b)(vi) remedies or appeals"),
        ("OMB-M-25-21", "4(b)(vii) end-user feedback"), ("US-508", "E205.4")]),
    "us-state-local": dict(name="U.S. state or local government (ADA Title II web rule)", items=[("ADA-T2", "35.200(b)")]),
    "ca-federal": dict(name="Government of Canada (Directive on Automated Decision-Making)", items=[
        ("TBS-DADM", "6.1 algorithmic impact assessment"), ("TBS-DADM", "6.4 recourse")]),
    "eu-public": dict(name="EU public body deploying an Annex III system (AI Act Art 27)", items=[("EU-AIA", "Art 27")]),
}


def public_controls():
    """The public-sector pilot adds controls for the profile items the lender's crosswalk does not have."""
    return [
        dict(id="PS-01", text="Accessibility conformance of the public-facing surface (WCAG 2.0 AA for 508; 2.1 AA for Title II)",
             evidence="accessibility conformance report and the Ch 13.15 audit", owner="agency accessibility lead",
             maps=[_m("US-508", "E205.4"), _m("ADA-T2", "35.200(b)")]),
        dict(id="PS-02", text="Algorithmic impact assessment and recourse notice", evidence="AIA and recourse notice", owner="agency program owner",
             maps=[_m("TBS-DADM", "6.1 algorithmic impact assessment"), _m("TBS-DADM", "6.4 recourse")]),
        dict(id="PS-03", text="Fundamental rights impact assessment before first use", evidence="FRIA", owner="agency program owner",
             maps=[_m("EU-AIA", "Art 27")]),
    ]
