"""The source register: every legal or framework statement used in a governance artifact cites a row here.
Each row records what kind of text it is and the date it was last checked against the primary text (or a
reliable reproduction). Checked on 2 December 2026 (IST) for this edition; evidence files are listed in
run21/citation_check_DE022.md. Applicability is never recorded here: that is counsel's field."""
AS_OF = "2026-12-02"

# status: final | voluntary | draft | withdrawn | superseded | not-read
SOURCES = {
    "NIST-AI-100-1": dict(title="NIST AI 100-1, AI Risk Management Framework 1.0", status="voluntary", checked="2026-12-02"),
    "NIST-AI-600-1": dict(title="NIST AI 600-1, Generative AI Profile", status="voluntary", checked="2026-12-02"),
    "NIST-IR-8596": dict(title="NIST IR 8596 (initial preliminary draft), Cyber AI Profile", status="draft", checked="2026-12-02"),
    "EU-AIA": dict(title="Regulation (EU) 2024/1689 (AI Act) as amended by Regulation (EU) 2026/1744", status="final", checked="2026-12-02"),
    "EU-AIA-ORIG-10-5": dict(title="AI Act Article 10(5) as first published (deleted by Regulation (EU) 2026/1744)", status="superseded", checked="2026-12-02"),
    "EN-18286": dict(title="EN 18286:2026, QMS for EU AI Act regulatory purposes (reference published 14 Oct 2026)", status="voluntary", checked="2026-12-02"),
    "GDPR": dict(title="Regulation (EU) 2016/679 (GDPR)", status="final", checked="2026-12-02"),
    "ECOA-REGB": dict(title="12 CFR Part 1002 (Regulation B)", status="final", checked="2026-12-02"),
    "CFPB-CIRC-2022-03": dict(title="CFPB Circular 2022-03 (withdrawn as of 12 May 2025, Federal Register document 2025-08286)", status="withdrawn", checked="2026-12-02"),
    "EEOC-UGESP": dict(title="29 CFR 1607.4(D), Uniform Guidelines, four-fifths rule", status="final", checked="2026-12-02"),
    "NYC-AEDT": dict(title="NYC Local Law 144 rules, 6 RCNY 5-300 (DCWP notice of adoption, April 2023)", status="final", checked="2026-12-02"),
    "CO-ADMT": dict(title="Colorado SB 26-189 (ADMT Act; signed 14 May 2026; enacted-bill summary, Colorado General Assembly), effective 1 Jan 2027; rules adopted 19 Nov 2026, not yet effective", status="final", checked="2026-12-02"),
    "HIPAA-164-316": dict(title="45 CFR 164.316 (documentation, retention 6 years)", status="final", checked="2026-12-02"),
    "SR-26-2": dict(title="SR 26-2 / OCC Bulletin 2026-13, revised model risk guidance (17 Apr 2026)", status="final", checked="2026-12-02"),
    "SR-11-7": dict(title="SR 11-7 (superseded by SR 26-2 on 17 Apr 2026)", status="superseded", checked="2026-12-02"),
    "OSFI-E23": dict(title="OSFI Guideline E-23 (2027), effective 1 May 2027", status="final", checked="2026-12-02"),
    "ISO-42001": dict(title="ISO/IEC 42001:2023 (clause text not read for this edition)", status="not-read", checked="2026-12-02"),
    "SOC2-TSC": dict(title="AICPA Trust Services Criteria (criteria text not read for this edition)", status="not-read", checked="2026-12-02"),
    "OMB-M-25-21": dict(title="OMB M-25-21 (3 Apr 2025), Section 4 minimum practices for high-impact AI", status="final", checked="2026-12-02"),
    "TBS-DADM": dict(title="Treasury Board of Canada, Directive on Automated Decision-Making (modified 24 Jun 2025)", status="final", checked="2026-12-02"),
    "US-508": dict(title="36 CFR 1194, Appendix A, E205.4 (WCAG 2.0 Level A and AA)", status="final", checked="2026-12-02"),
    "ADA-T2": dict(title="28 CFR 35.200 (WCAG 2.1 Level A and AA; from 26 Apr 2027 or 26 Apr 2028)", status="final", checked="2026-12-02"),
}

# clause ids that were read; a mapping to anything else is a lint finding
CLAUSES = {
    "NIST-AI-100-1": {"GOVERN 1.6", "GOVERN 1.7", "GOVERN 6.1", "MAP 1.1", "MAP 3.5", "MAP 5.1",
                      "MEASURE 2.8", "MEASURE 2.9", "MEASURE 2.10", "MEASURE 2.11", "MEASURE 3.3", "MANAGE 4.1", "MANAGE 4.3"},
    "EU-AIA": {"Art 4a", "Art 10(2)(f)", "Art 10(2)(g)", "Art 11", "Art 12", "Art 14", "Art 19(1)", "Art 26(6)", "Art 27", "Art 50(2)", "Art 86"},
    "GDPR": {"Art 5(1)(e)", "Art 6(1)", "Art 6(4)", "Art 9", "Art 17(3)(e)", "Art 17", "Art 22(3)", "Art 35(1)", "Art 35(3)"},
    "ECOA-REGB": {"1002.5(b)", "1002.9(a)", "1002.9(b)(2)", "1002.12(b)", "1002.15"},
    "EEOC-UGESP": {"1607.4(D)"},
    "NYC-AEDT": {"impact ratio", "2% exclusion"},
    "CO-ADMT": {"developer documentation", "adverse-outcome notice", "human review", "records 3 years"},
    "HIPAA-164-316": {"164.316(b)(2)(i)"},
    "SR-26-2": {"vendor and third-party products", "ongoing monitoring", "scope: generative and agentic AI excluded"},
    "OSFI-E23": {"Principle 2.1"},
    "OMB-M-25-21": {"4(b)(i) pre-deployment testing", "4(b)(ii) impact assessment", "4(b)(iii) ongoing monitoring",
                    "4(b)(iv) human training", "4(b)(v) oversight and accountability", "4(b)(vi) remedies or appeals",
                    "4(b)(vii) end-user feedback"},
    "TBS-DADM": {"6.1 algorithmic impact assessment", "6.4 recourse"},
    "US-508": {"E205.4"},
    "ADA-T2": {"35.200(b)"},
    "EN-18286": {"QMS (Art 17)"},
    "NIST-AI-600-1": {"GAI risks"},
    "NIST-IR-8596": {"Cyber AI Profile"},
    "ISO-42001": set(), "SOC2-TSC": set(), "CFPB-CIRC-2022-03": {"adverse action and complex algorithms"},
    "EU-AIA-ORIG-10-5": {"Art 10(5)"}, "SR-11-7": {"SR 11-7"},
}


def days_between(a, b):
    import datetime as dt
    return (dt.date.fromisoformat(b) - dt.date.fromisoformat(a)).days
