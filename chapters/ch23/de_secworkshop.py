"""Chapter 23 Definitive Edition lab (DE-024): Gap B supply-chain workshop, 41-question Q2E audit, and defeater/fallback drill.

All fixtures belong to the labeled synthetic Horizon Clinic Security Drill (case WS-2338, seed 23).
Deterministic, offline, zero new Greystone engagement days.
"""
from __future__ import annotations

import sys
import _paths  # noqa: F401
from fieldkit import secworkshop as sw


def cmd_q2e():
    print(f"=== Workshop Lab 1: 41-Question Questionnaire-to-Evidence Audit ({sw.CASE_ID}, synthetic) ===")
    for stage in ("pass1", "pass2", "pass3"):
        qs, evs, day = sw.synthetic_q2e_fixture(stage)
        rep = sw.map_and_audit_q2e(qs, evs, day)
        print(f"\n[{stage}] total={rep['total_questions']} clean={rep['clean_questions']} blocked={rep['blocked_questions']} findings={rep['finding_count']} pass={rep['pass']}")
        for dom, cnt in rep["domain_counts"].items():
            print(f"  {dom:30s} | clean={cnt['clean']}/{cnt['total']} | blocked={cnt['blocked']}")
        if rep["findings"]:
            by_code = {}
            for c, _, _ in rep["findings"]:
                by_code[c] = by_code.get(c, 0) + 1
            print("  Finding summary:", ", ".join(f"{k}={v}" for k, v in sorted(by_code.items())))


def cmd_supplychain():
    print(f"=== Workshop Lab 2: Gap B AI Supply-Chain Security Drill ({sw.CASE_ID}, synthetic) ===")
    for p in ("pass2", "pass3"):
        r = sw.run_supplychain_drill(p)
        print(f"\n[{p}] pass={r['pass']} failed_controls={len(r['failed_controls'])}/5")
        for ctrl, ok in r["checks"].items():
            print(f"  {ctrl:28s}: {'PASS' if ok else 'BLOCK'}")
        if not r["pass"]:
            print(f"  typosquat={r['typosquat_blocks']} | pickle={r['pickle_verdict']} ({r['pickle_imports']})")
            print(f"  mcp_gate={r['mcp_gate']} (changes={r['mcp_change_count']}) | licenses={r['license_issues']} | manifest_mismatches={r['file_mismatches']}")


def cmd_defeaters():
    print(f"=== Workshop Lab 3: Defeaters & Post-Withdrawal AI-Debris Fallback ({sw.CASE_ID}, synthetic) ===")
    for p in ("pass2", "pass3"):
        defs, drs = sw.synthetic_defeaters_fixture(p)
        r = sw.audit_defeaters_and_fallback(defs, drs)
        print(f"\n[{p}] defeaters={r['defeater_count']} drills={r['drill_count']} findings={r['finding_count']} pass={r['pass']}")
        for code, item, detail in r["findings"]:
            print(f"  - {code} [{item}]: {detail}")


COMMANDS = {"q2e": cmd_q2e, "supplychain": cmd_supplychain, "defeaters": cmd_defeaters}

if __name__ == "__main__":
    if len(sys.argv) < 2 or sys.argv[1] not in COMMANDS:
        print("Usage: python3 de_secworkshop.py <q2e|supplychain|defeaters>")
        sys.exit(2)
    COMMANDS[sys.argv[1]]()
