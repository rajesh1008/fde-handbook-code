"""What a policy pack must rescan: the five resource rules against the four written day-89 findings."""
import _paths  # noqa: F401
from fieldkit.estatepolicy import GREYSTONE_DAY89, GREYSTONE_REMEDIATED, compare_packs

print("--- Greystone day 89, written review findings as an environment document ---")
print("  credential: app registration secret, key material held by the vendor")
print("  egress: wildcard destination *.openai.azure.com")
print("  private DNS: zone created by the template in the customer's subscription")
print("  release: draft letters under the app identity, no rights recheck")

day89 = compare_packs(GREYSTONE_DAY89)
print("--- five-rule IaC pack (the stand-in scanner from iac_check.py) ---")
print(f"  findings: {len(day89['base_findings'])}  {', '.join(day89['base_findings']) or 'clean'}")
c = day89["base_coverage"]
print(f"  of the four written findings: caught {c['caught']}  missed {c['missed']}")
print(f"  missed: {', '.join(c['missed_names'])}")

print("--- four-rule review pack (identity, named endpoint, DNS, on-behalf-of recheck) ---")
print(f"  findings: {len(day89['review_findings'])}")
for name in day89["review_findings"]:
    print(f"    {name}")
c = day89["review_coverage"]
print(f"  of the four written findings: caught {c['caught']}  missed {c['missed']}")

print("--- the same packs after the four recorded changes ---")
done = compare_packs(GREYSTONE_REMEDIATED)
print(f"  five-rule pack: {len(done['base_findings'])} finding(s)  {', '.join(done['base_findings']) or 'clean'}")
print(f"  review pack:    {len(done['review_findings'])} finding(s)  {', '.join(done['review_findings']) or 'clean'}")
print("a pack that misses three of four written findings has not encoded the review, "
      "even when it correctly flags a vendor-held secret; the review pack has to be in "
      "the scanner, and a repair has to rescan every rule")
