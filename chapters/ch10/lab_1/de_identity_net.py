"""Identity and network as a claim: published OBO counts and the I*/N* share of first-deploy parity failures."""
import _paths  # noqa: F401
from fieldkit.estatepolicy import IDENTITY, NETWORK, OBO, PARITY_DAYS, first_deploy_share, family_share

print("--- design A vs design B, published OBO recheck (04-code/ch17/output/obo_recheck.txt) ---")
print(f"results examined {OBO['results']}  (from {OBO['searches']} searches)")
print(f"design A, service account's rights decide: wrongly visible {OBO['design_a_wrong']}"
      f"  (other unit {OBO['other_unit']}, flagged after the 02:00 view {OBO['temporal']})")
print(f"design B, on-behalf-of with a rights recheck: wrongly visible {OBO['design_b_wrong']}"
      f"  withheld {OBO['design_b_withheld']}, each in the customer's log")
print("acceptance standard: every consequential release is traceable to a person, bounded by that person's "
      "delegation, and open to challenge in the customer's log")
print(f"design A meets it: no")
print(f"design B meets it: yes")

print("--- first recorded parity day, identity and network share of the failing checks ---")
print(f"{'estate':<12} {'day':>4}  failing  I/N  share  codes")
for name in ("Caldwell", "Pennant EU", "Greystone"):
    s = first_deploy_share(name)
    codes = ",".join(s["codes"]) if s["codes"] else "-"
    print(f"{name:<12} {s['day']:>4}  {s['failing']:>7}  {s['in_family']:>3}  {s['share']:>4.0%}   {codes}")

print("--- Greystone day 113, the seven failing checks by family ---")
failing = PARITY_DAYS[("Greystone", 113)]
for family, label in ((IDENTITY, "identity I1-I3"), (NETWORK, "network N1-N3"),
                      (("M1", "M2", "M3"), "model M1-M3"),
                      (("L1", "L2", "E1", "C1", "C2"), "logs, eval, IaC")):
    s = family_share(failing, family)
    print(f"  {label:<22} {s['in_family']} of {s['failing']}  {','.join(s['codes']) or '-'}")
