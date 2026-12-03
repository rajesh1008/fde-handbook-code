"""Version pins, approval tokens, supervision budgets, livelock watch."""
from __future__ import annotations

import hashlib
import hmac
import json
from dataclasses import dataclass

from fieldkit.durable.faults import ApprovalDenied, BudgetExceeded, LivelockDetected, PinMismatch


def _canon(obj) -> bytes:
    return json.dumps(obj, sort_keys=True, default=str, separators=(",", ":")).encode()


def payload_hash(payload: dict) -> str:
    return hashlib.sha256(_canon(payload)).hexdigest()


@dataclass(frozen=True)
class PinManifest:
    pins: dict[str, str]

    def require(self, name: str, version: str) -> None:
        expected = self.pins.get(name)
        if expected is None or expected != version:
            raise PinMismatch(f"pin mismatch for {name}: got {version!r}, expected {expected!r}")


@dataclass(frozen=True)
class ApprovalToken:
    principal: str
    action: str
    resource: str
    payload_digest: str
    expires: int
    signature: str

    @staticmethod
    def issue(secret: str, principal: str, action: str, resource: str, payload: dict, expires: int) -> "ApprovalToken":
        digest = payload_hash(payload)
        msg = _canon(dict(principal=principal, action=action, resource=resource, payload_digest=digest, expires=expires))
        sig = hmac.new(secret.encode(), msg, hashlib.sha256).hexdigest()
        return ApprovalToken(principal, action, resource, digest, expires, sig)

    def verify(self, secret: str, principal: str, action: str, resource: str, payload: dict, now: int) -> None:
        if now > self.expires:
            raise ApprovalDenied("approval expired")
        expected = ApprovalToken.issue(secret, principal, action, resource, payload, self.expires)
        if (
            self.signature != expected.signature
            or self.principal != principal
            or self.action != action
            or self.resource != resource
            or self.payload_digest != payload_hash(payload)
        ):
            raise ApprovalDenied("approval token does not bind this action")


@dataclass
class Budget:
    max_steps: int
    max_children: int
    used_steps: int = 0
    used_children: int = 0

    def charge_step(self) -> None:
        if self.used_steps >= self.max_steps:
            raise BudgetExceeded(f"step budget {self.max_steps} exhausted")
        self.used_steps += 1

    def charge_child(self) -> None:
        if self.used_children >= self.max_children:
            raise BudgetExceeded(f"child budget {self.max_children} exhausted")
        self.used_children += 1


@dataclass
class LivelockWatch:
    """Trip if `limit` steps pass with no new committed side effect."""
    limit: int = 6
    idle: int = 0
    last_committed: int = 0

    def observe(self, state_hash: str, committed_count: int) -> None:
        if committed_count > self.last_committed:
            self.last_committed = committed_count
            self.idle = 0
            return
        self.idle += 1
        if self.idle >= self.limit:
            raise LivelockDetected(
                f"{self.idle} steps with no committed effect (last state {state_hash})"
            )
