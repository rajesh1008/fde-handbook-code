"""Artifact and dependency checks that run without loading anything.

* `pickle_imports` walks a pickle stream with `pickletools.genops`, which parses opcodes and never executes them,
  and returns every callable the stream would import when unpickled (GLOBAL, STACK_GLOBAL, INST). The Python
  documentation warns that unpickling untrusted data can execute arbitrary code; a model file in pickle format is
  such data until its imports are known.
* `safetensors_check` parses the safetensors layout (an 8-byte little-endian header length, a JSON header of
  dtype, shape and data offsets, then raw bytes) and checks that every tensor's byte range is consistent.
* `typosquat` compares a requested package name with an allow-list: PEP 503 normalization, edit distance,
  separator and digit confusions, and added prefixes or suffixes."""
from __future__ import annotations
import json
import pickletools
import re
import struct

SAFE_GLOBALS = {("collections", "OrderedDict"), ("torch._utils", "_rebuild_tensor_v2"), ("torch", "FloatStorage"),
                ("numpy.core.multiarray", "_reconstruct"), ("numpy", "ndarray"), ("numpy", "dtype")}


def pickle_imports(data: bytes) -> list[tuple[str, str]]:
    out, strings = [], []
    for op, arg, _pos in pickletools.genops(data):
        if op.name in ("SHORT_BINUNICODE", "BINUNICODE", "UNICODE", "BINUNICODE8"):
            strings.append(arg)
        elif op.name in ("GLOBAL", "INST"):
            mod, name = arg.split(" ", 1) if " " in arg else arg.split("\n", 1)
            out.append((mod, name))
        elif op.name == "STACK_GLOBAL":
            out.append((strings[-2], strings[-1]) if len(strings) >= 2 else ("?", "?"))
    return out


def pickle_verdict(data: bytes) -> tuple[str, list]:
    imps = pickle_imports(data)
    bad = [i for i in imps if i not in SAFE_GLOBALS]
    return ("reject: imports outside the allow-list" if bad else "pass: no imports outside the allow-list"), bad


DTYPE_BYTES = {"F64": 8, "F32": 4, "F16": 2, "BF16": 2, "I64": 8, "I32": 4, "I16": 2, "I8": 1, "U8": 1, "BOOL": 1}


def safetensors_bytes(tensors: dict, metadata: dict | None = None) -> bytes:
    """Write a minimal safetensors file: tensors = {name: (dtype, shape, raw bytes)}."""
    header, off, blobs = {}, 0, []
    for name, (dt, shape, raw) in tensors.items():
        header[name] = {"dtype": dt, "shape": list(shape), "data_offsets": [off, off + len(raw)]}
        off += len(raw); blobs.append(raw)
    if metadata:
        header["__metadata__"] = metadata
    h = json.dumps(header, separators=(",", ":")).encode()
    h += b" " * (-len(h) % 8)
    return struct.pack("<Q", len(h)) + h + b"".join(blobs)


def safetensors_check(data: bytes) -> list[str]:
    errs = []
    if len(data) < 8:
        return ["shorter than the 8-byte header length"]
    n = struct.unpack("<Q", data[:8])[0]
    if 8 + n > len(data):
        return ["header length runs past the end of the file"]
    try:
        header = json.loads(data[8:8 + n])
    except ValueError:
        return ["header is not JSON"]
    body = len(data) - 8 - n
    spans = []
    for name, t in header.items():
        if name == "__metadata__":
            if not all(isinstance(v, str) for v in t.values()):
                errs.append("metadata values must be strings")
            continue
        dt, shape, (a, b) = t.get("dtype"), t.get("shape", []), t.get("data_offsets", [0, 0])
        if dt not in DTYPE_BYTES:
            errs.append(f"{name}: unknown dtype {dt}"); continue
        want = DTYPE_BYTES[dt]
        for s in shape:
            want *= s
        if b - a != want:
            errs.append(f"{name}: {b - a} bytes for shape {shape} {dt} (expected {want})")
        if b > body:
            errs.append(f"{name}: data runs past the end of the file")
        spans.append((a, b, name))
    spans.sort()
    for (a1, b1, n1), (a2, b2, n2) in zip(spans, spans[1:]):
        if a2 < b1:
            errs.append(f"{n1} and {n2} overlap")
    return errs


# ------------------------------------------------------------------------------------------ dependencies
def normalize(name: str) -> str:
    return re.sub(r"[-_.]+", "-", name).lower()


def _dl(a: str, b: str) -> int:
    """Damerau-Levenshtein (optimal string alignment) distance."""
    d = [[0] * (len(b) + 1) for _ in range(len(a) + 1)]
    for i in range(len(a) + 1):
        d[i][0] = i
    for j in range(len(b) + 1):
        d[0][j] = j
    for i in range(1, len(a) + 1):
        for j in range(1, len(b) + 1):
            cost = 0 if a[i - 1] == b[j - 1] else 1
            d[i][j] = min(d[i - 1][j] + 1, d[i][j - 1] + 1, d[i - 1][j - 1] + cost)
            if i > 1 and j > 1 and a[i - 1] == b[j - 2] and a[i - 2] == b[j - 1]:
                d[i][j] = min(d[i][j], d[i - 2][j - 2] + 1)
    return d[len(a)][len(b)]


CONFUSE = str.maketrans({"0": "o", "1": "l", "3": "e", "5": "s"})
AFFIXES = ("python-", "py-", "-python", "-py", "-dev", "-lib", "2", "3")


def typosquat(name: str, allowed) -> tuple[str, str]:
    n = normalize(name)
    allow = {normalize(a): a for a in allowed}
    if n in allow:
        return "allow", allow[n]
    flat = n.replace("-", "").translate(CONFUSE)
    for a_n, a in allow.items():
        if flat == a_n.replace("-", "").translate(CONFUSE):
            return "block: separator or digit confusion", a
    for a_n, a in allow.items():
        for af in AFFIXES:
            if n in (af + a_n, a_n + af) or n.replace("-", "") in ((af + a_n).replace("-", ""), (a_n + af).replace("-", "")):
                return "block: allowed name with an added affix", a
    for a_n, a in allow.items():
        if len(a_n) >= 5 and _dl(n, a_n) <= (1 if len(a_n) < 8 else 2):
            return "block: within edit distance of an allowed name", a
    return "review: not on the allow-list", ""
