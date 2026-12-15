#!/usr/bin/env python3
"""Validate the public Ignite scope independently of the private research files.

The reviewed ID fingerprint prevents an entry and its inventory row from being
removed together unnoticed. To change scope, reconcile the public source list,
review the additions/removals, then update this fingerprint in the same change.
This validates curriculum mappings, not notebook execution or service readiness.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import re
import sys
from urllib.parse import urlsplit

EXPECTED_INVENTORY_COUNT = 395
EXPECTED_INVENTORY_SHA256 = "aee05b3439c8038ee916fd48be7640d1616d9103c2fc2417e149aafbb38d9391"
ID_PATTERN = re.compile(r"(?:A[0-9]+|(?:S-)?(?:BRK|THR)(?:SP)?[0-9]+[-/A-Za-z0-9]*|(?:S-)?LIVE[0-9]+[-/A-Za-z0-9]*|LAB(?:-[A-Za-z0-9-]+|[0-9]+)|SDK-[A-Za-z0-9-]+|LEARN-CP)\Z")


def validate_coverage(data: object, modules: dict[str, dict]) -> list[str]:
    errors: list[str] = []
    if not isinstance(data, dict):
        return ["Coverage must be a JSON object."]
    if data.get("schemaVersion") != 1:
        errors.append("schemaVersion must be 1.")
    if not isinstance(data.get("reviewedAt"), str) or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", data["reviewedAt"]):
        errors.append("reviewedAt must be an ISO date.")
    source_rows, entries = data.get("sourceInventory"), data.get("entries")
    if not isinstance(source_rows, list) or not isinstance(entries, list):
        return errors + ["sourceInventory and entries must be arrays."]
    inventory: dict[str, dict] = {}
    for position, row in enumerate(source_rows):
        label = f"sourceInventory[{position}]"
        if not isinstance(row, dict):
            errors.append(f"{label}: expected an object.")
            continue
        item_id = row.get("id")
        if not isinstance(item_id, str) or not ID_PATTERN.fullmatch(item_id):
            errors.append(f"{label}: invalid public ID {item_id!r}.")
            continue
        if item_id in inventory:
            errors.append(f"Duplicate inventory ID: {item_id}.")
        inventory[item_id] = row
        if row.get("public") is not True or row.get("classification") not in {"CODE", "PARTIAL"}:
            errors.append(f"{item_id}: only public CODE/PARTIAL records are permitted.")
        for key in ("title", "status"):
            if not isinstance(row.get(key), str) or not row[key].strip():
                errors.append(f"{item_id}: {key} is required.")
        serialized = json.dumps(row, ensure_ascii=False)
        if "INTERNAL-ONLY" in serialized.upper() or re.search(r"(?:[A-Z]:\\|M\\|INT-[0-9])", serialized):
            errors.append(f"{item_id}: internal-only labels or local source paths are forbidden.")
        appendices = row.get("appendices")
        if not isinstance(appendices, list) or not appendices or any(a not in {"A1", "A2", "A3", "A4"} for a in appendices):
            errors.append(f"{item_id}: expected public appendix provenance.")
        sources = row.get("sources")
        if not isinstance(sources, list) or not sources:
            errors.append(f"{item_id}: a public reference is required.")
            continue
        for source in sources:
            if not isinstance(source, dict) or not isinstance(source.get("label"), str) or not source["label"].strip() or not isinstance(source.get("url"), str):
                errors.append(f"{item_id}: invalid reference.")
                continue
            parsed = urlsplit(source["url"])
            if parsed.scheme != "https" or not parsed.hostname or parsed.username or parsed.password or parsed.hostname in {"localhost", "127.0.0.1", "::1"}:
                errors.append(f"{item_id}: references must be public HTTPS URLs.")
    fingerprint = hashlib.sha256(("\n".join(sorted(inventory)) + "\n").encode()).hexdigest()
    if len(source_rows) != EXPECTED_INVENTORY_COUNT or fingerprint != EXPECTED_INVENTORY_SHA256:
        errors.append("Public source inventory differs from the reviewed 395-ID baseline; reconcile and review the source list before changing its fingerprint.")
    seen: set[str] = set()
    for position, entry in enumerate(entries):
        if not isinstance(entry, dict):
            errors.append(f"entries[{position}]: expected an object.")
            continue
        item_id = entry.get("id")
        if not isinstance(item_id, str):
            errors.append(f"entries[{position}]: string ID required.")
            continue
        if item_id in seen:
            errors.append(f"Duplicate coverage ID: {item_id}.")
        seen.add(item_id)
        if item_id not in inventory:
            errors.append(f"Unknown or non-public coverage ID: {item_id}.")
        targets, reason = entry.get("moduleIds"), entry.get("exclusionReason")
        if not isinstance(targets, list) or any(not isinstance(m, str) for m in targets):
            errors.append(f"{item_id}: moduleIds must be an array of strings.")
            continue
        if len(targets) != len(set(targets)):
            errors.append(f"{item_id}: duplicate module mapping.")
        if reason is not None and (not isinstance(reason, str) or not reason.strip()):
            errors.append(f"{item_id}: exclusionReason must be null or a nonempty string.")
        if bool(targets) == bool(reason):
            errors.append(f"{item_id}: provide module IDs OR an exclusion reason, exclusively.")
        for module_id in targets:
            if module_id not in modules:
                errors.append(f"{item_id}: unknown module {module_id}.")
    for item_id in sorted(set(inventory) - seen):
        errors.append(f"Unmapped public ID: {item_id}.")
    return errors


def load_modules(directory: Path) -> dict[str, dict]:
    modules: dict[str, dict] = {}
    for path in sorted(directory.glob("*.json")):
        module = json.loads(path.read_text(encoding="utf-8-sig"))
        module_id = module.get("id")
        if not isinstance(module_id, str) or module_id != path.stem or module_id in modules:
            raise ValueError(f"Invalid or duplicate module ID in {path.name}")
        modules[module_id] = module
    if not modules:
        raise ValueError("Module catalog is empty or missing.")
    return modules


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--coverage", type=Path, help="Alternate coverage JSON, e.g. for a validation fixture.")
    parser.add_argument("--json", action="store_true", help="Emit a machine-readable result.")
    args = parser.parse_args()
    try:
        data = json.loads((args.coverage or args.root / "website/data/ignite-coverage.json").read_text(encoding="utf-8-sig"))
        modules = load_modules(args.root / "website/data/modules")
        errors = validate_coverage(data, modules)
    except (OSError, ValueError, TypeError) as exc:
        errors = [f"Cannot validate coverage: {exc}"]
        data, modules = {}, {}
    entries = data.get("entries", []) if isinstance(data, dict) else []
    result = {"status": "FAIL" if errors else "PASS", "inventoryCount": len(data.get("sourceInventory", [])) if isinstance(data, dict) else 0,
              "mappedCount": sum(bool(e.get("moduleIds")) for e in entries if isinstance(e, dict)),
              "excludedCount": sum(bool(e.get("exclusionReason")) for e in entries if isinstance(e, dict)), "moduleCount": len(modules), "errors": errors}
    if args.json:
        print(json.dumps(result, indent=2))
    else:
        print(f"Coverage {result['status']}: {result['inventoryCount']} public IDs; {result['mappedCount']} mapped; {result['excludedCount']} excluded; {result['moduleCount']} modules.")
        for error in errors:
            print(f"ERROR: {error}", file=sys.stderr)
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
