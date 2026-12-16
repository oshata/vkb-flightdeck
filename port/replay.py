"""Replay a recorded session as a stand-in device, so a capture becomes a fixture.

A recording of a real device is the only honest fixture this port can hold until
hardware reaches the bench: `MockLink` proves the port speaks the framing the spec
proves, and `ReplayLink` proves it survives the framing a real device actually
uses. It implements the same link interface as `HidLink`/`MockLink`
(`send_feature`, `get_feature`, `poll_feature`, `wait_feature`, `drain`), so
`block_read`, `block_write`, `send_partial_mask` and `short_cmd` all run against
it unchanged.

The capture is replayed as an ordered **tape** of tx/rx steps rather than as
"request + the replies that follow it", because that grouping is not safe: the
read engine's chunk ladder can post two SetFeature calls before the first answer
comes back (§3 step 4), which is exactly what a tap of our own `read` shows. So
`get_feature` answers only when the next step on the tape is an rx step — if the
next step is a request, nothing has arrived yet, which is also what the real
device would do. Empty rx steps stay on the tape, so a recorded "polled ten times
before the answer" sequence still burns the caller's poll budget.

Matching is positional: the port's request must be the byte-for-byte request that
was recorded. A mismatch is never papered over — in strict mode the replay refuses
to answer, because inventing a reply for a request the device never saw is exactly
the fiction this module exists to prevent. `strict=False` skips ahead to a matching
request instead (useful when only part of a session is being reproduced), and still
records every divergence in `.mismatches`.
"""
from __future__ import annotations

from dataclasses import dataclass, field

from .capture import Capture, load_capture


class ReplayError(RuntimeError):
    pass


@dataclass
class Step:
    direction: str          # "tx" = SetFeature, "rx" = GetFeature
    data: bytes             # empty for a poll that answered nothing
    rc: int | None = None   # for tx: what the device answered SetFeature (§9)


def tape(capture: Capture) -> list[Step]:
    return [Step(r.direction, r.data, r.rc) for r in capture.records
            if r.direction in ("tx", "rx")]


@dataclass
class ReplayLink:
    steps: list[Step]
    strict: bool = True
    pos: int = 0
    mismatches: list[tuple[int, bytes, bytes]] = field(default_factory=list)
    sent: int = 0
    answered: int = 0
    exhausted: int = 0

    @classmethod
    def from_capture(cls, capture_or_path, strict: bool = True) -> "ReplayLink":
        cap = (capture_or_path if isinstance(capture_or_path, Capture)
               else load_capture(capture_or_path))
        steps = tape(cap)
        if not any(s.direction == "tx" for s in steps):
            raise ReplayError("capture has no requests to replay")
        return cls(steps, strict=strict)

    # -- host -> device ----------------------------------------------------
    def send_feature(self, buf: bytes) -> int:
        self.sent += 1
        idx = self.pos
        while idx < len(self.steps) and self.steps[idx].direction != "tx":
            idx += 1
        if idx >= len(self.steps):
            self.exhausted += 1
            return 0
        step = self.steps[idx]
        blob = bytes(buf)
        if step.data != blob:
            self.mismatches.append((idx, step.data, blob))
            if self.strict:
                return 0                  # nothing like this was recorded here
            found = next(
                (j for j in range(idx + 1, len(self.steps))
                 if self.steps[j].direction == "tx" and self.steps[j].data == blob),
                None)
            if found is None:
                return 0
            idx, step = found, self.steps[found]
        self.pos = idx + 1
        return step.rc if step.rc is not None else 1

    # -- device -> host ----------------------------------------------------
    def get_feature(self, length=None, timeout_ms=None):
        if self.pos >= len(self.steps) or self.steps[self.pos].direction != "rx":
            return None
        step = self.steps[self.pos]
        self.pos += 1
        self.answered += 1
        if not step.data:
            return None
        if length and len(step.data) > length:
            return step.data[:length]
        return step.data

    def poll_feature(self, length, polls, poll_ms):
        for _ in range(polls):
            data = self.get_feature(length)
            if data:
                return data
        return None

    def wait_feature(self, length, timeout_ms, poll_ms):
        return self.poll_feature(length, 1 << 20, poll_ms)

    def drain(self) -> None:
        while self.pos < len(self.steps) and self.steps[self.pos].direction == "rx":
            self.pos += 1

    def close(self) -> None:
        pass

    # -- reporting ---------------------------------------------------------
    @property
    def clean(self) -> bool:
        return not self.mismatches

    def progress(self) -> str:
        return (f"{min(self.pos, len(self.steps))}/{len(self.steps)} step(s) "
                f"consumed, {self.answered} poll(s) answered, "
                f"{len(self.mismatches)} mismatch(es), {self.exhausted} "
                "unrecorded request(s)")

