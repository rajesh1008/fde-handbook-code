"""Voice surfaces: what to measure and what to design for.

- Word error rate (WER) = (substitutions + deletions + insertions) / reference words, from a word-level edit
  distance. WER weighs every word alike; a voice intake fails on the few words that are slots (a policy
  number, a date, a phone number), so the lab reports critical-slot error next to WER.
- Read-back confirmation: the agent says each critical slot back and the caller confirms or corrects. After two
  failed attempts on a digit slot, the agent offers keypad entry (DTMF).
- Turn latency: endpoint wait + speech recognition finalization + the brain's call + time to first synthesized
  audio. People in conversation avoid long silences between turns (Stivers et al., 2009), so the budget is a
  design target the team sets and measures, and a short acknowledgement covers a slow brain call.
- Barge-in: when the caller starts speaking during synthesized speech, playback stops."""
from __future__ import annotations
import math
import random
from dataclasses import dataclass

SEED = 21
DIGITS = "zero one two three four five six seven eight nine".split()


def edit_ops(ref: list[str], hyp: list[str]) -> tuple[int, int, int]:
    """(substitutions, deletions, insertions) of a minimum word-level alignment."""
    n, m = len(ref), len(hyp)
    d = [[(0, 0, 0, 0)] * (m + 1) for _ in range(n + 1)]   # (cost, S, D, I)
    for i in range(1, n + 1):
        d[i][0] = (i, 0, i, 0)
    for j in range(1, m + 1):
        d[0][j] = (j, 0, 0, j)
    for i in range(1, n + 1):
        for j in range(1, m + 1):
            if ref[i - 1] == hyp[j - 1]:
                d[i][j] = d[i - 1][j - 1]
                continue
            c, s, de, ins = d[i - 1][j - 1]; sub = (c + 1, s + 1, de, ins)
            c, s, de, ins = d[i - 1][j]; dele = (c + 1, s, de + 1, ins)
            c, s, de, ins = d[i][j - 1]; inse = (c + 1, s, de, ins + 1)
            d[i][j] = min(sub, dele, inse)
    _, s, de, ins = d[n][m]
    return s, de, ins


def wer(ref: str, hyp: str) -> float:
    r, h = ref.split(), hyp.split()
    s, de, ins = edit_ops(r, h)
    return (s + de + ins) / len(r)


@dataclass
class Call:
    cid: str
    ref: str
    slots: dict          # slot -> reference words (tuple)
    hyp: dict            # config -> (hypothesis text, slot -> hypothesis words)


PROSE = ("my basement flooded last night after the storm and the water is about a foot deep near the stairs "
         "the furnace is in that room and I have photos of the wall and the boxes").split()


def _digits(rng, k):
    return tuple(rng.choice(DIGITS) for _ in range(k))


def _corrupt(words, rng, p_sub, p_del, vocab):
    out = []
    for w in words:
        u = rng.random()
        if u < p_del:
            continue
        out.append(rng.choice(vocab) if u < p_del + p_sub else w)
    return out


CONFIGS = {   # stand-in error rates: prose substitution/deletion, per-digit substitution, digit deletion
    "general model": dict(p_sub=0.035, p_del=0.010, d_sub=0.022, d_del=0.006),
    "digit grammar on slots": dict(p_sub=0.035, p_del=0.010, d_sub=0.006, d_del=0.002),
}


def make_calls(n: int = 400, seed: int = SEED) -> list[Call]:
    rng = random.Random(seed)
    calls = []
    for k in range(1, n + 1):
        slots = {"policy": _digits(rng, 10), "phone": _digits(rng, 10), "loss_day": (rng.choice(DIGITS), rng.choice(DIGITS))}
        prose = PROSE[: rng.randint(14, len(PROSE))]
        ref_words = ["policy"] + list(slots["policy"]) + prose + ["call", "me", "on"] + list(slots["phone"]) + ["day"] + list(slots["loss_day"])
        hyp = {}
        for name, c in CONFIGS.items():
            hp = _corrupt(prose, rng, c["p_sub"], c["p_del"], PROSE)
            hs = {s: tuple(_corrupt(list(v), rng, c["d_sub"], c["d_del"], DIGITS)) for s, v in slots.items()}
            words = ["policy"] + list(hs["policy"]) + hp + ["call", "me", "on"] + list(hs["phone"]) + ["day"] + list(hs["loss_day"])
            hyp[name] = (" ".join(words), hs)
        calls.append(Call(f"VX-{k:04d}", " ".join(ref_words), slots, hyp))
    return calls


def score_asr(calls: list[Call]) -> dict:
    out = {}
    for name in CONFIGS:
        errs = words = 0
        slot_wrong = {s: 0 for s in ("policy", "phone", "loss_day")}
        any_wrong = 0
        for c in calls:
            text, hs = c.hyp[name]
            s, d, i = edit_ops(c.ref.split(), text.split())
            errs += s + d + i; words += len(c.ref.split())
            bad = [s_ for s_ in slot_wrong if hs[s_] != c.slots[s_]]
            for s_ in bad:
                slot_wrong[s_] += 1
            any_wrong += bool(bad)
        out[name] = dict(wer=errs / words, slot_wrong=slot_wrong, calls_with_wrong_slot=any_wrong, n=len(calls))
    return out


def confirm(calls: list[Call], config: str, p_catch: float = 0.85, p_keypad_ok: float = 0.995,
            seed: int = SEED) -> dict:
    """Read back each critical slot; the caller catches a wrong read-back with p_catch. A caught slot is
    re-spoken (same recognizer); after two failed attempts the agent offers keypad entry."""
    rng = random.Random(seed + 1)
    c_cfg = CONFIGS[config]
    wrong_after = 0; extra_turns = 0; keypad = 0; slots = 0
    for c in calls:
        _, hs = c.hyp[config]
        for s_, ref in c.slots.items():
            slots += 1
            hyp = hs[s_]; attempts = 1
            while hyp != ref and rng.random() < p_catch:
                extra_turns += 1
                if attempts >= 2:
                    keypad += 1
                    hyp = ref if rng.random() < p_keypad_ok else hyp
                    break
                hyp = tuple(_corrupt(list(ref), rng, c_cfg["d_sub"], c_cfg["d_del"], DIGITS)); attempts += 1
            extra_turns += 1        # the read-back itself
            wrong_after += hyp != ref
    return dict(slots=slots, wrong_after=wrong_after, read_back_turns=extra_turns, keypad=keypad)


def latency(n: int = 10000, endpoint_ms: int = 700, ack: bool = False, seed: int = SEED) -> dict:
    """Simulated response gap after the caller stops speaking (stand-in distributions, milliseconds)."""
    rng = random.Random(seed + 2)
    gaps, first_sound = [], []
    for _ in range(n):
        asr = rng.lognormvariate(math.log(180), 0.35)
        brain = rng.lognormvariate(math.log(1200), 0.45)        # one call per turn to the governed brain
        tts = rng.lognormvariate(math.log(220), 0.30)
        gap = endpoint_ms + asr + brain + tts
        gaps.append(gap)
        first_sound.append(endpoint_ms + asr + 250 if ack else gap)   # pre-synthesized acknowledgement
    gaps.sort(); first_sound.sort()
    q = lambda xs, p: xs[min(len(xs) - 1, int(p * len(xs)))]
    return dict(endpoint_ms=endpoint_ms, ack=ack, answer_p50=q(gaps, .5), answer_p95=q(gaps, .95),
                first_sound_p50=q(first_sound, .5), first_sound_p95=q(first_sound, .95))


def cut_off_rate(endpoint_ms: int, n: int = 10000, seed: int = SEED) -> float:
    """Share of turns where a caller's mid-sentence pause (stand-in lognormal, median 350 ms) exceeds the
    endpoint wait, so the agent answers before the caller has finished."""
    rng = random.Random(seed + 3)
    return sum(rng.lognormvariate(math.log(350), 0.55) > endpoint_ms for _ in range(n)) / n


def barge_in_stop_ms(vad_frame_ms: int = 30, frames_to_trigger: int = 3, playback_buffer_ms: int = 120) -> int:
    """Worst-case time from the caller's first sound to silence of the agent's speech."""
    return vad_frame_ms * frames_to_trigger + playback_buffer_ms
