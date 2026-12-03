"""What a residency rule can still refuse: recorded pins, the naive EU 2026-04 pin, Greystone failover."""
import _paths  # noqa: F401
from fieldkit.estatepolicy import ESTATES, failover_ledger, sovereignty_ledger

def show(row):
    print(f"--- {row['estate']} ---")
    print(f"  region {row['region']}  allowed {', '.join(row['allowed_regions'])}")
    print(f"  pin {row['pin']}  latest in region {row['latest_in_region']}  "
          f"pin is latest {str(row['pin_equals_latest']).lower()}")
    print(f"  logs {row['log_sink']}")
    inside = ", ".join(row["pin_offered_inside"]) or "none"
    outside = ", ".join(row["pin_offered_outside"]) or "none"
    print(f"  pin offered inside the rule: {inside}")
    print(f"  pin offered outside the rule: {outside}")
    if row["resolves"]:
        print("  result: accepted")
    else:
        print("  result: REFUSED")
        for r in row["refusals"]:
            print(f"    {r}")

print("recorded pins")
for name in ("Caldwell", "Greystone", "Pennant US", "Pennant EU"):
    show(sovereignty_ledger(name))

print("naive pin, Pennant EU on extract-2026-04 (the pin the US project uses)")
show(sovereignty_ledger("Pennant EU", pin="extract-2026-04"))

print("Greystone failover region only, same pin as the primary")
show(failover_ledger("Greystone", "centralus"))

print("the rule refuses a pin it cannot serve in-region even when the same version is "
      "the latest elsewhere (us-central1 for P-02; centralus for Greystone's failover). "
      "Logs stay in the customer's sink on every recorded estate.")
