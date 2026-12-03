"""Pins the Chapter 1 need-diagnostic verdicts printed in the book."""
import need_diagnostic as nd
from fieldkit.need import diagnose

EXPECTED = {"Caldwell Mutual": "FDE ENGAGEMENT", "Greystone Health": "FDE ENGAGEMENT",
            "Pennant Logistics": "FDE ENGAGEMENT", "Harbourline Bank": "FDE ENGAGEMENT",
            "Ashby Dental Group": "SELF-SERVE", "Meridian Retail": "NOT READY",
            "Tidewater Couriers": "TIME-BOXED PROBE", "Kestrel Manufacturing": "INTEGRATION PROJECT"}


def test_verdicts():
    assert {c.name: diagnose(c).verdict for c in nd.load_cases()} == EXPECTED


def test_tidewater_vendor_customer_split():
    c = next(x for x in nd.load_cases() if x.name == "Tidewater Couriers")
    d = diagnose(c)
    assert d.p_positive < 0.7 <= d.vendor_p_positive


def test_every_case_labels_provenance():
    for c in nd.load_cases():
        assert "illustrative" in c.provenance or "synthetic" in c.provenance
