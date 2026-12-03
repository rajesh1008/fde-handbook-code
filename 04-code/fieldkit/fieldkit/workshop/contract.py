"""The output contract of an extraction step: a versioned schema, a strict validator, a repair policy, and a
compatibility check between versions (Definitive Edition, Chapter 19).

The schema is written in the vocabulary of JSON Schema draft 2020-12 (type, enum, pattern, minLength,
maxLength, format, required, properties, additionalProperties, if/then) and exported as a 2020-12 document.
The validator implements that subset itself, so the package keeps no dependencies. One rule needs care: in
2020-12 the "format" keyword is an annotation unless the validator is told to assert it, so a contract that
relies on "format": "date" must say that it is asserted, and this validator asserts it by default.
"""
from __future__ import annotations
import copy
import json
import re
from dataclasses import dataclass

DRAFT = "https://json-schema.org/draft/2020-12/schema"
_DATE = re.compile(r"^(\d{4})-(\d{2})-(\d{2})$")
_DAYS = (31, 29, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31)


def _full_date(s: str) -> bool:
    m = _DATE.match(s)
    if not m:
        return False
    y, mo, d = (int(g) for g in m.groups())
    if not 1 <= mo <= 12:
        return False
    leap = y % 4 == 0 and (y % 100 != 0 or y % 400 == 0)
    return 1 <= d <= (29 if mo == 2 and leap else _DAYS[mo - 1] if mo != 2 else 28)


_TYPES = {"string": str, "object": dict, "array": list, "boolean": bool, "null": type(None)}


def _is(v, t):
    if t == "integer":
        return isinstance(v, int) and not isinstance(v, bool)
    if t == "number":
        return isinstance(v, (int, float)) and not isinstance(v, bool)
    return isinstance(v, _TYPES[t])


def validate(instance, schema: dict, path: str = "", assert_format: bool = True) -> list[tuple[str, str, str]]:
    """Errors as (JSON Pointer, keyword, message) for the supported 2020-12 subset."""
    errs = []
    e = lambda kw, msg: errs.append((path or "/", kw, msg))
    t = schema.get("type")
    if t is not None:
        ts = t if isinstance(t, list) else [t]
        if not any(_is(instance, x) for x in ts):
            e("type", f"expected {' or '.join(ts)}, got {type(instance).__name__}")
            return errs
    if "enum" in schema and instance not in schema["enum"]:
        e("enum", f"{instance!r} is not one of {schema['enum']}")
    if isinstance(instance, str):
        if "minLength" in schema and len(instance) < schema["minLength"]:
            e("minLength", f"length {len(instance)} < {schema['minLength']}")
        if "maxLength" in schema and len(instance) > schema["maxLength"]:
            e("maxLength", f"length {len(instance)} > {schema['maxLength']}")
        if "pattern" in schema and not re.search(schema["pattern"], instance):
            e("pattern", f"{instance!r} does not match {schema['pattern']}")
        if assert_format and schema.get("format") == "date" and not _full_date(instance):
            e("format", f"{instance!r} is not an RFC 3339 full-date")
    if isinstance(instance, dict):
        props = schema.get("properties", {})
        for r in schema.get("required", []):
            if r not in instance:
                e("required", f"missing property {r!r}")
        for k, v in instance.items():
            if k in props:
                errs += validate(v, props[k], f"{path}/{k}", assert_format)
            elif schema.get("additionalProperties") is False:
                errs.append((f"{path}/{k}", "additionalProperties", f"property {k!r} is not in the contract"))
        if "if" in schema:
            if not validate(instance, schema["if"], path, assert_format):
                errs += validate(instance, schema.get("then", {}), path, assert_format)
    return errs


# --------------------------------------------------------------------------------------------------- contract
@dataclass
class Field:
    name: str
    schema: dict
    required: bool = True
    cite: bool = True            # the value must carry a citation to a page of this claim's documents


LOSS_TYPES = ["water", "fire", "theft", "wind", "collision", "liability", "other"]
CHANNELS = ["email", "fax", "mail scan", "agency portal"]


def c11_v1() -> dict:
    """The C11 output contract as the workshop's stand-in defines it (version 1.0.0)."""
    fields = [
        Field("policy_number", {"type": "string", "pattern": r"^[A-Z]{2}-\d{7}-\d$"}),
        Field("claimant_name", {"type": "string", "minLength": 1, "maxLength": 30}),
        Field("loss_date", {"type": "string", "format": "date"}),
        Field("date_received", {"type": "string", "format": "date"}),
        Field("loss_type", {"type": "string", "enum": LOSS_TYPES}),
        Field("loss_location", {"type": "string", "minLength": 1, "maxLength": 120}),
        Field("injury_reported", {"type": "string", "enum": ["yes", "no", "unknown"]}),
        Field("police_report_ref", {"type": ["string", "null"], "maxLength": 40}, required=True, cite=False),
        Field("other_party", {"type": ["string", "null"], "maxLength": 80}, required=True, cite=False),
        Field("intake_channel", {"type": "string", "enum": CHANNELS}, cite=False),
        Field("cause_code", {"type": "string", "pattern": r"^[A-Z]{2}-\d{2}$"}, required=False),
        Field("summary", {"type": "string", "minLength": 1, "maxLength": 1200}, cite=False),
    ]
    return dict(name="c11-intake-extract", version="1.0.0", fields=fields,
                rules=[("water loss carries a cause code (V-118)", "loss_type", "water", "cause_code")],
                consumers={"claims-core intake draft": dict(strict=True, reads="all"),
                           "router v1.1": dict(strict=False, reads="scores"),
                           "adjuster review screen": dict(strict=False, reads="all")})


def to_json_schema(c: dict) -> dict:
    props = {f.name: copy.deepcopy(f.schema) for f in c["fields"]}
    cited = [f.name for f in c["fields"] if f.cite and f.required]
    props["citations"] = {"type": "object", "required": cited,
                          "additionalProperties": {"type": "string", "pattern": r"^\S+ p\d+$"}}
    doc = {"$schema": DRAFT, "$id": f"urn:contract:{c['name']}:{c['version']}", "title": c["name"],
           "type": "object", "properties": props,
           "required": [f.name for f in c["fields"] if f.required] + ["citations"],
           "additionalProperties": False}
    for _, field_, value, needs in c["rules"]:
        doc["if"] = {"properties": {field_: {"const": value}}, "required": [field_]}
        doc["then"] = {"required": [needs]}
    return doc


def check(record: dict, c: dict) -> list[tuple[str, str, str]]:
    """Validate a parsed record against the contract: the exported schema, plus the citation rules.

    Every cited field that has a value needs a citation, and every citation must point at a page
    ("<document> p<n>"); the export expresses the first rule for required fields only.
    """
    sch = to_json_schema(c)
    errs = validate(record, _no_const(sch))
    cites = record.get("citations") if isinstance(record, dict) else None
    if isinstance(cites, dict):
        pat = re.compile(r"^\S+ p\d+$")
        for k, v in cites.items():
            if k not in sch["properties"]:
                errs.append((f"/citations/{k}", "additionalProperties", f"citation for unknown field {k!r}"))
            elif not isinstance(v, str) or not pat.match(v):
                errs.append((f"/citations/{k}", "pattern", f"citation {v!r} does not name a page"))
        for f in c["fields"]:
            if f.cite and not f.required and record.get(f.name) not in (None, "") and f.name not in cites:
                errs.append((f"/citations/{f.name}", "required", f"value of {f.name!r} has no citation"))
    return errs


def _no_const(sch: dict) -> dict:
    """The validator subset has no 'const'; rewrite if/then's const as a one-value enum, and leave citation
    items to check()."""
    s = copy.deepcopy(sch)
    if "if" in s:
        for p in s["if"]["properties"].values():
            if "const" in p:
                p["enum"] = [p.pop("const")]
    s["properties"]["citations"].pop("additionalProperties")
    return s


def parse_strict(text: str):
    """Exactly one JSON object and nothing else; anything else is an error, never a guess."""
    try:
        v = json.loads(text)
    except json.JSONDecodeError as ex:
        return None, [("/", "parse", f"not JSON: {ex.msg} at position {ex.pos}")]
    if not isinstance(v, dict):
        return None, [("/", "type", "expected one object")]
    return v, []


# ---------------------------------------------------------------------------------------------- compatibility
BUMP = {"breaking": "major", "additive": "minor", "none": "patch"}


def diff(old: dict, new: dict) -> list[tuple[str, str, str]]:
    """Changes from old to new as (field, change, class), class judged from a consumer's side of the output."""
    of, nf = {f.name: f for f in old["fields"]}, {f.name: f for f in new["fields"]}
    out = []
    for n in of:
        if n not in nf:
            out.append((n, "removed", "breaking"))
    for n in nf:
        if n not in of:
            out.append((n, "added, required" if nf[n].required else "added, optional",
                        "additive" if not nf[n].required else "additive"))
            continue
        a, b = of[n].schema, nf[n].schema
        if a.get("type") != b.get("type"):
            out.append((n, f"type {a.get('type')} -> {b.get('type')}", "breaking"))
        if "enum" in a or "enum" in b:
            ea, eb = set(a.get("enum", [])), set(b.get("enum", []))
            if eb - ea:
                out.append((n, f"enum widened by {sorted(eb - ea)}", "breaking"))
            if ea - eb:
                out.append((n, f"enum narrowed by {sorted(ea - eb)}", "additive"))
        if b.get("maxLength", 10 ** 9) > a.get("maxLength", 10 ** 9):
            out.append((n, f"maxLength {a.get('maxLength')} -> {b.get('maxLength')}", "breaking"))
        if a.get("pattern") != b.get("pattern"):
            out.append((n, "pattern changed", "breaking"))
        if a.get("format") != b.get("format"):
            out.append((n, f"format {a.get('format')} -> {b.get('format')}", "breaking"))
        if of[n].required and not nf[n].required:
            out.append((n, "required -> optional", "breaking"))
    return out


def required_bump(changes) -> str:
    cls = {c for _, _, c in changes}
    return "major" if "breaking" in cls else "minor" if "additive" in cls else "patch"


def declared_bump(old_v: str, new_v: str) -> str:
    a, b = [int(x) for x in old_v.split(".")], [int(x) for x in new_v.split(".")]
    return "major" if b[0] > a[0] else "minor" if b[1] > a[1] else "patch"


def consumer_impact(changes, c: dict) -> dict:
    """Which consumers a change set breaks: strict consumers reject unknown fields, so 'additive' breaks them."""
    hit = {}
    for name, spec in c["consumers"].items():
        bad = [(f, ch) for f, ch, cl in changes
               if spec["reads"] != "scores" and (cl == "breaking" or (cl == "additive" and spec["strict"] and ch.startswith("added")))]
        hit[name] = bad
    return hit


def c11_v1_1() -> dict:
    """Proposed 1.1.0: an optional 'photos_attached' flag for the adjuster screen."""
    c = c11_v1()
    c["version"] = "1.1.0"
    c["fields"] = c["fields"] + [Field("photos_attached", {"type": "boolean"}, required=False, cite=False)]
    return c


def c11_v1_2_proposed() -> dict:
    """Proposed as 1.2.0: rename loss_location, add 'hail', allow 60-character names."""
    c = c11_v1()
    c["version"] = "1.2.0"
    fs = []
    for f in c["fields"]:
        f = copy.deepcopy(f)
        if f.name == "loss_location":
            f.name = "loss_address"
        if f.name == "loss_type":
            f.schema["enum"] = LOSS_TYPES[:-1] + ["hail", "other"]
        if f.name == "claimant_name":
            f.schema["maxLength"] = 60
        fs.append(f)
    c["fields"] = fs
    return c
