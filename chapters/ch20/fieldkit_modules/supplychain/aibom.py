"""The AI bill of materials, the hash-pinned manifest, a signing stand-in, provenance and license policy.

`bom` writes a CycloneDX-shaped JSON document (specVersion 1.7, the version ECMA-424 2nd edition standardizes):
libraries with package URLs, SHA-256 hashes and SPDX license ids, a `machine-learning-model` component with a
model card that names its datasets, and `data` components for those datasets, joined by a dependency graph.
The lab validates the output against the published CycloneDX 1.7 JSON schema when `jsonschema` is installed.

`sign_manifest` / `verify_manifest` use HMAC-SHA256 with a shared key. That is a stand-in that runs offline,
not a substitute for public-key signing with a transparency log (Sigstore), which the chapter describes and the
lab does not exercise. `check_provenance` reads an in-toto/SLSA-shaped statement and checks the subject digest,
the builder against an allow-list and the source revision against the reviewed one."""
from __future__ import annotations
import hashlib
import hmac
import json
import uuid
from dataclasses import dataclass, field
from .mcptrust import canonical


def sha256(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


@dataclass
class Component:
    type: str                  # library | machine-learning-model | data | application
    name: str
    version: str
    sha256: str
    license: str               # SPDX id, a LicenseRef-..., or "" when unknown
    purl: str = ""
    supplier: str = ""
    depends: tuple = ()
    model: dict = field(default_factory=dict)     # for machine-learning-model: task, family, datasets (names)
    data: dict = field(default_factory=dict)      # for data: classification, description

    @property
    def ref(self) -> str:
        return f"{self.type}:{self.name}@{self.version}"


def _lic(c: Component):
    if not c.license:
        return []
    if c.license.startswith("LicenseRef-"):
        return [{"license": {"name": c.license}}]
    return [{"license": {"id": c.license}}]


def bom(app: Component, comps, timestamp="2026-12-02T00:00:00Z") -> dict:
    refs = {c.name: c.ref for c in comps}
    out = []
    for c in comps:
        d = {"type": c.type, "bom-ref": c.ref, "name": c.name, "version": c.version,
             "hashes": [{"alg": "SHA-256", "content": c.sha256}]}
        if c.supplier:
            d["supplier"] = {"name": c.supplier}
        lic = _lic(c)
        if lic:
            d["licenses"] = lic
        if c.purl:
            d["purl"] = c.purl
        if c.type == "machine-learning-model":
            d["modelCard"] = {"modelParameters": {
                "task": c.model.get("task", ""), "architectureFamily": c.model.get("family", ""),
                "datasets": [{"ref": refs[n]} for n in c.model.get("datasets", ())]},
                "considerations": {"useCases": [c.model.get("use", "")]}}
        if c.type == "data":
            d["data"] = [{"type": "dataset", "name": c.name, "classification": c.data.get("classification", ""),
                          "description": c.data.get("description", "")}]
        out.append(d)
    serial = uuid.uuid5(uuid.NAMESPACE_URL, "fieldkit-aibom:" + app.ref + ":" + ",".join(sorted(c.sha256 for c in comps)))
    return {"bomFormat": "CycloneDX", "specVersion": "1.7", "serialNumber": f"urn:uuid:{serial}", "version": 1,
            "metadata": {"timestamp": timestamp,
                         "component": {"type": app.type, "bom-ref": app.ref, "name": app.name, "version": app.version}},
            "components": out,
            "dependencies": [{"ref": app.ref, "dependsOn": sorted({refs[n] for n in app.depends})}] +
                            [{"ref": c.ref, "dependsOn": sorted({refs[n] for n in c.depends})} for c in comps]}


def bom_lint(doc: dict) -> list[str]:
    """Checks the schema cannot express: every component hashed and licensed, every model names its datasets,
    every dataset a model names is itself in the BOM, every bom-ref unique."""
    errs, seen = [], set()
    comps = doc.get("components", [])
    refs = {c["bom-ref"] for c in comps}
    for c in comps:
        r = c["bom-ref"]
        if r in seen:
            errs.append(f"{r}: duplicate bom-ref")
        seen.add(r)
        if not any(h.get("alg") == "SHA-256" for h in c.get("hashes", [])):
            errs.append(f"{r}: no SHA-256")
        if not c.get("licenses"):
            errs.append(f"{r}: no license")
        if c["type"] == "machine-learning-model":
            ds = c.get("modelCard", {}).get("modelParameters", {}).get("datasets", [])
            if not ds:
                errs.append(f"{r}: model names no dataset")
            for d in ds:
                if d.get("ref") not in refs:
                    errs.append(f"{r}: dataset {d.get('ref')} not in BOM")
    return errs


# ------------------------------------------------------------------------------------------ manifest and signing
def manifest(files: dict) -> dict:
    return {path: sha256(b) for path, b in sorted(files.items())}


def verify_files(pinned: dict, files: dict) -> list[tuple[str, str]]:
    out = []
    for path, want in pinned.items():
        if path not in files:
            out.append((path, "missing"))
        elif sha256(files[path]) != want:
            out.append((path, "hash mismatch"))
    for path in files:
        if path not in pinned:
            out.append((path, "not in manifest"))
    return sorted(out)


def sign_manifest(m: dict, key: bytes) -> str:
    return hmac.new(key, canonical(m), hashlib.sha256).hexdigest()


def verify_manifest(m: dict, mac: str, key: bytes) -> bool:
    return hmac.compare_digest(sign_manifest(m, key), mac)


def check_provenance(stmt: dict, artifact_sha: str, builders: set, reviewed_revision: str) -> list[str]:
    errs = []
    if stmt.get("predicateType") != "https://slsa.dev/provenance/v1":
        errs.append("predicateType is not SLSA provenance v1")
    if not any(s.get("digest", {}).get("sha256") == artifact_sha for s in stmt.get("subject", [])):
        errs.append("artifact digest is not a subject of the statement")
    pred = stmt.get("predicate", {})
    b = pred.get("runDetails", {}).get("builder", {}).get("id")
    if b not in builders:
        errs.append(f"builder {b} not on the allow-list")
    deps = pred.get("buildDefinition", {}).get("resolvedDependencies", [])
    if not any(d.get("digest", {}).get("gitCommit") == reviewed_revision for d in deps):
        errs.append("source revision differs from the reviewed one")
    return errs


# ------------------------------------------------------------------------------------------ license policy
ALLOW = {"Apache-2.0", "MIT", "BSD-2-Clause", "BSD-3-Clause", "PSF-2.0", "ISC", "CC-BY-4.0", "CC0-1.0"}
REVIEW = {"CC-BY-SA-4.0", "MPL-2.0", "LGPL-3.0-only", "LGPL-3.0-or-later"}
DENY_COMMERCIAL = {"CC-BY-NC-4.0", "CC-BY-NC-SA-4.0", "CC-BY-NC-ND-4.0"}


def license_verdict(c: Component, commercial: bool = True) -> str:
    lic = c.license
    if not lic:
        return "review: no license declared"
    if lic.startswith("LicenseRef-"):
        return "review: custom terms (counsel reads the text)"
    if lic in DENY_COMMERCIAL and commercial:
        return "deny: non-commercial terms in a commercial deployment"
    if lic in ALLOW:
        return "allow"
    if lic in REVIEW:
        return "review: copyleft or share-alike obligations"
    return "review: not on the policy list"
