"""Labeled synthetic Meridian Disbursement tools (seed 14). Not a Caldwell system."""
from __future__ import annotations


# Designed stand-in records. Amounts are part of the seed-14 fixture.
ACCOUNTS = {
    "MD-1407": {"account": "ACC-14-07", "holder": "Meridian Disbursement", "open": True},
    "MD-1408": {"account": "ACC-14-08", "holder": "Meridian Disbursement", "open": True},
}
QUOTES = {"MD-1407": 1800, "MD-1408": 750}


class Desk:
    versions = {
        "lookup_account": "1.2.0",
        "quote_payout": "1.2.0",
        "post_payout": "1.2.0",
        "notify_ledger": "1.2.0",
        "void_payout": "1.2.0",
        "close_case": "1.2.0",
    }

    def __init__(self) -> None:
        self.payouts: dict[str, dict] = {}       # case_id -> record
        self.notices: dict[str, dict] = {}
        self.closed: set[str] = set()
        self.started_intents: dict[str, dict] = {}
        self.apply_calls: list[tuple] = []

    def lookup_account(self, case_id: str) -> dict:
        if case_id not in ACCOUNTS:
            raise KeyError(case_id)
        return dict(ACCOUNTS[case_id])

    def quote_payout(self, case_id: str) -> dict:
        return dict(case_id=case_id, amount=QUOTES[case_id])

    def mark_started(self, intent_key: str, action: str, payload: dict) -> None:
        self.started_intents[intent_key] = dict(action=action, payload=payload)

    def started(self, intent_key: str) -> bool:
        return intent_key in self.started_intents

    def apply(self, action: str, payload: dict, intent_key: str) -> dict:
        self.apply_calls.append((action, intent_key))
        if action == "post_payout":
            case_id, amount = payload["case_id"], payload["amount"]
            existing = self.payouts.get(case_id)
            if existing and existing.get("status") == "posted" and existing.get("intent_key") == intent_key:
                return existing
            if existing and existing.get("status") == "posted" and existing.get("intent_key") != intent_key:
                raise ValueError("case already posted under a different intent")
            rec = dict(case_id=case_id, amount=amount, status="posted", intent_key=intent_key)
            self.payouts[case_id] = rec
            return rec
        if action == "notify_ledger":
            case_id = payload["case_id"]
            existing = self.notices.get(case_id)
            if existing and existing.get("intent_key") == intent_key:
                return existing
            rec = dict(case_id=case_id, amount=payload["amount"], status="notified", intent_key=intent_key)
            self.notices[case_id] = rec
            return rec
        if action == "void_payout":
            case_id = payload["case_id"]
            rec = self.payouts.get(case_id)
            if rec and rec.get("status") == "voided":
                return rec
            voided = dict(case_id=case_id, amount=(rec or {}).get("amount"), status="voided",
                          reason=payload.get("reason"), intent_key=intent_key)
            self.payouts[case_id] = voided
            return voided
        raise ValueError(action)

    def close_case(self, case_id: str) -> None:
        self.closed.add(case_id)
