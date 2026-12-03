"""Event-log measurements on published nightly-drop, mailbox and EDI records.

The functions measure records that earlier listings already printed: the Pennant
EDI day (Listing 19.8 / edi_day seed 214), the thirty-night file drop, and the
mailbox dedupe counts. They do not invent new engagement events.
"""
from __future__ import annotations

# Published file-drop totals from 04-code/ch19/output/file_drop.txt.
FILE_DROP = {
    "accepted_nights": 26,
    "refused_or_flagged": 4,
    "duplicate_night": 9,
    "duplicate_rows": 38729,
    "missing_night": 26,
    "naive_double_loaded_rows": 38729,
    "naive_silent_misses": 1,
    "rows_loaded_from_bad_nights": 0,
}

# Published mailbox totals from 04-code/ch19/output/mail_queue.txt.
MAIL_QUEUE = {
    "messages": 103,
    "sample_documents": 88,
    "duplicates": 15,
    "caught_by_id_and_hash": 15,
    "passed_with_id_and_hash": 0,
}

# Published EDI-vs-export totals from 04-code/ch19/output/pennant_edi.txt
# (the 9 clerk-keyed mismatches and 2 unknown legs are the listing's own
# recorded sample, Random(30), not a new engagement event).
EDI_EXPORT = {
    "transaction_sets": 312,
    "envelope_errors": 4,
    "unknown_codes": 3,
    "parsed_events": 305,
    "unique_legs": 304,
    "matched": 293,
    "mismatched": 9,
    "missing": 2,
    "extra": 0,
    "held": 0,
}


def analyze_events(events):
    """events: iterable of dicts with keys ship, leg, status, stamp, and optional i.

    Returns counts only. last-write-wins in interchange order uses the published
    pennant_edi rule (a later event replaces when stamp >= the stored stamp).
    """
    ev = list(events)
    keys = [(e["ship"], e["leg"]) for e in ev]
    unique = set(keys)
    by = {}
    for e in ev:
        by.setdefault((e["ship"], e["leg"]), []).append(e)
    multi = {k: v for k, v in by.items() if len(v) > 1}
    ooo = sum(1 for i in range(1, len(ev)) if ev[i]["stamp"] < ev[i - 1]["stamp"])

    def fold(seq, sort_first=False):
        items = list(seq)
        if sort_first:
            items = sorted(items, key=lambda e: (e["stamp"], e.get("i", 0)))
        status = {}
        for e in items:
            k = f"{e['ship']}/{e['leg']}"
            if k not in status or e["stamp"] >= status[k]["stamp"]:
                status[k] = e
        return {k: (v["status"], v["stamp"]) for k, v in status.items()}

    interchange = fold(ev, sort_first=False)
    stamped = fold(ev, sort_first=True)
    lww_agree = interchange == stamped
    return {
        "events": len(ev),
        "unique_legs": len(unique),
        "multi_status_legs": len(multi),
        "extra_events": sum(len(v) - 1 for v in multi.values()),
        "multi": {
            f"{ship}/{leg}": [(e["status"], e["stamp"]) for e in vs]
            for (ship, leg), vs in multi.items()
        },
        "out_of_order": ooo,
        "lww_agrees_with_timestamp_order": lww_agree,
    }


def interchange_order_is_event_order(analysis):
    """A claim that interchange order can be treated as event time."""
    return analysis["out_of_order"] == 0


def each_leg_appears_once(analysis):
    """A claim that each shipment leg has one event in the day."""
    return analysis["multi_status_legs"] == 0


def stream_equals_export(export=None):
    """A claim that the intra-day EDI stream matches the 02:00 TMS export."""
    rec = export or EDI_EXPORT
    exceptions = rec["mismatched"] + rec["missing"] + rec["extra"]
    return exceptions == 0, exceptions


def nightly_file_is_a_change_log(drop=None):
    """A claim that a full nightly extract is already a change log.

    Refused when the published drop includes a byte-identical snapshot or a
    missing night, which a change log would record as no-change or a gap, not
    as another full load or a silent miss.
    """
    rec = drop or FILE_DROP
    return rec["duplicate_night"] is None and rec["missing_night"] is None
