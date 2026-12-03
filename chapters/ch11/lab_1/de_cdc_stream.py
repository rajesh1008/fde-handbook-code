"""Listing: what a nightly file still cannot prove, on the published EDI day,
file drop and mailbox. No new engagement events."""
import sys
from pathlib import Path
import _paths  # noqa: F401
from fieldkit.cdcstream import (
    EDI_EXPORT, FILE_DROP, MAIL_QUEUE, analyze_events, each_leg_appears_once,
    interchange_order_is_event_order, nightly_file_is_a_change_log, stream_equals_export,
)
from fieldkit.connectors import EDIError, edi_status, parse_x12
from sim import edi_day


def published_edi_events():
    text, _ = edi_day()
    sets, env_err = parse_x12(text)
    events = []
    sem_err = []
    for i, s in enumerate(sets):
        try:
            ship, leg, st, stamp = edi_status(s)
            events.append({"i": i, "ship": ship, "leg": leg, "status": st, "stamp": stamp})
        except EDIError as e:
            sem_err.append(str(e))
    return events, env_err, sem_err


events, env_err, sem_err = published_edi_events()
a = analyze_events(events)
equals, n_exc = stream_equals_export()
print("published Pennant EDI day (same stream as Listing 19.8)")
print(f"  interchange: {EDI_EXPORT['transaction_sets']} labeled sets; envelope errors {len(env_err)}; unknown codes {len(sem_err)}")
print(f"  parsed events {a['events']}; unique legs {a['unique_legs']}")
print(f"  legs with two intra-day statuses {a['multi_status_legs']} (extra events {a['extra_events']})")
for k, vs in a["multi"].items():
    shown = " then ".join(f"{st} at {stamp[8:10]}:{stamp[10:12]}" for st, stamp in vs)
    print(f"    {k}: {shown}")
print(f"  events earlier than the previous event's stamp: {a['out_of_order']} of {a['events']}")
print(f"  last-write-wins in interchange order agrees with timestamp order: "
      f"{'yes' if a['lww_agrees_with_timestamp_order'] else 'no'}")
print(f"  vs 02:00 export (published): {EDI_EXPORT['matched']} matched, "
      f"{EDI_EXPORT['mismatched']} mismatched, {EDI_EXPORT['missing']} missing")
print(f"  claim 'interchange order is event order': "
      f"{'HOLDS' if interchange_order_is_event_order(a) else 'REFUSED'}")
print(f"  claim 'each leg appears once': "
      f"{'HOLDS' if each_leg_appears_once(a) else 'REFUSED'}")
print(f"  claim 'the EDI stream equals the 02:00 export': "
      f"{'HOLDS' if equals else 'REFUSED'} ({n_exc} exceptions)")
print()
print("published nightly drop (same totals as Listing 19.3)")
print(f"  accepted {FILE_DROP['accepted_nights']} nights, refused or flagged {FILE_DROP['refused_or_flagged']}")
print(f"  night {FILE_DROP['duplicate_night']} is a byte-identical snapshot ({FILE_DROP['duplicate_rows']:,} rows)")
print(f"  night {FILE_DROP['missing_night']} is a missing snapshot")
print(f"  naive loader: double_loaded_rows {FILE_DROP['naive_double_loaded_rows']:,}, "
      f"silent_misses {FILE_DROP['naive_silent_misses']}, "
      f"rows loaded from a bad night {FILE_DROP['rows_loaded_from_bad_nights']}")
print(f"  claim 'a nightly file is already a change log': "
      f"{'HOLDS' if nightly_file_is_a_change_log() else 'REFUSED'}")
print()
print("published mailbox (same totals as Listing 19.2)")
print(f"  messages {MAIL_QUEUE['messages']}; sample documents {MAIL_QUEUE['sample_documents']}; "
      f"duplicates {MAIL_QUEUE['duplicates']}")
print(f"  Message-ID + attachment hash catches {MAIL_QUEUE['caught_by_id_and_hash']} of "
      f"{MAIL_QUEUE['duplicates']}; passed on {MAIL_QUEUE['passed_with_id_and_hash']}")
