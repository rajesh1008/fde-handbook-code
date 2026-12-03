"""What one pin cannot cover: shareable versions across the published estates and catalog."""
import _paths  # noqa: F401
from fieldkit.estatepolicy import ESTATES, shareable_versions, sovereignty_ledger, pin_sites

print("--- can one dated pin cover every published estate? (catalog at day 75) ---")
print(f"{'version':<18} shareable  refused")
for row in shareable_versions(ESTATES):
    refused = ", ".join(row["estates_refused"]) if row["estates_refused"] else "-"
    print(f"{row['version']:<18} {str(row['shareable']).lower():<10} {refused}")

print("--- Pennant US and Pennant EU as a split residency rule ---")
both = {k: ESTATES[k] for k in ("Pennant US", "Pennant EU")}
for row in shareable_versions(both):
    print(f"  {row['version']}: shareable {str(row['shareable']).lower()}  "
          f"ok {', '.join(row['estates_ok']) or '-'}  "
          f"refused {', '.join(row['estates_refused']) or '-'}")

print("--- extract-2026-04, where it is offered for each estate ---")
for name in ("Caldwell", "Greystone", "Pennant US", "Pennant EU"):
    sites = pin_sites(ESTATES[name], "extract-2026-04")
    inside = ", ".join(sites["inside"]) or "none"
    outside = ", ".join(sites["outside"]) or "none"
    print(f"  {name}: inside {inside}  outside residency {outside}")

print("--- recorded pins, as the sovereignty ledger reads them ---")
for name in ("Caldwell", "Greystone", "Pennant US", "Pennant EU"):
    row = sovereignty_ledger(name)
    print(f"  {name}: pin {row['pin']}  latest in region {row['latest_in_region']}"
          f"  resolves {str(row['resolves']).lower()}")
