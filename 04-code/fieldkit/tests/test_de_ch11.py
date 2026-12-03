"""Definitive Edition Chapter 11: CDC / event-log measurements on published records."""
import sys
from pathlib import Path

import pytest

from fieldkit.cdcstream import (
    EDI_EXPORT, FILE_DROP, MAIL_QUEUE, analyze_events, each_leg_appears_once,
    interchange_order_is_event_order, nightly_file_is_a_change_log, stream_equals_export,
)

CH19 = Path(__file__).resolve().parents[2] / "ch19"


@pytest.fixture(scope="module")
def edi_analysis():
    sys.path.insert(0, str(CH19))
    import _paths  # noqa: F401
    from fieldkit.connectors import EDIError, edi_status, parse_x12
    from sim import edi_day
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
    return analyze_events(events), events, env_err, sem_err


def test_published_edi_has_305_parsed_events_and_304_legs(edi_analysis):
    a, events, env_err, sem_err = edi_analysis
    assert len(env_err) == EDI_EXPORT["envelope_errors"]
    assert len(sem_err) == EDI_EXPORT["unknown_codes"]
    assert a["events"] == 305 == EDI_EXPORT["parsed_events"]
    assert a["unique_legs"] == 304 == EDI_EXPORT["unique_legs"]
    assert a["events"] == len(events)


def test_one_leg_has_two_intraday_statuses(edi_analysis):
    a, _, _, _ = edi_analysis
    assert a["multi_status_legs"] == 1
    assert a["extra_events"] == 1
    assert a["multi"]["PL30033325/3"] == [
        ("picked_up", "202609300935"),
        ("arrived", "202609301650"),
    ]
    assert each_leg_appears_once(a) is False


def test_twenty_two_events_are_earlier_than_the_previous_stamp(edi_analysis):
    a, _, _, _ = edi_analysis
    assert a["out_of_order"] == 22
    assert interchange_order_is_event_order(a) is False


def test_last_write_wins_still_agrees_with_timestamp_order(edi_analysis):
    a, _, _, _ = edi_analysis
    # The only two-status leg appears in chronological order in the interchange.
    assert a["lww_agrees_with_timestamp_order"] is True


def test_stream_equals_export_is_refused_for_eleven_exceptions():
    holds, n = stream_equals_export()
    assert holds is False
    assert n == 11
    assert EDI_EXPORT["matched"] == 293
    assert EDI_EXPORT["mismatched"] == 9
    assert EDI_EXPORT["missing"] == 2
    assert EDI_EXPORT["extra"] == 0
    assert EDI_EXPORT["mismatched"] + EDI_EXPORT["missing"] + EDI_EXPORT["extra"] == 11


def test_file_drop_is_not_a_change_log():
    assert FILE_DROP["accepted_nights"] == 26
    assert FILE_DROP["refused_or_flagged"] == 4
    assert FILE_DROP["duplicate_night"] == 9
    assert FILE_DROP["duplicate_rows"] == 38729
    assert FILE_DROP["missing_night"] == 26
    assert FILE_DROP["naive_double_loaded_rows"] == 38729
    assert FILE_DROP["naive_silent_misses"] == 1
    assert FILE_DROP["rows_loaded_from_bad_nights"] == 0
    assert nightly_file_is_a_change_log() is False


def test_mailbox_id_and_hash_catches_all_fifteen_duplicates():
    assert MAIL_QUEUE["messages"] == 103
    assert MAIL_QUEUE["sample_documents"] == 88
    assert MAIL_QUEUE["duplicates"] == 15
    assert MAIL_QUEUE["caught_by_id_and_hash"] == 15
    assert MAIL_QUEUE["passed_with_id_and_hash"] == 0


def test_empty_event_list_is_clean():
    a = analyze_events([])
    assert a["events"] == 0
    assert a["unique_legs"] == 0
    assert a["multi_status_legs"] == 0
    assert a["out_of_order"] == 0
    assert a["lww_agrees_with_timestamp_order"] is True
    assert each_leg_appears_once(a) is True
    assert interchange_order_is_event_order(a) is True
