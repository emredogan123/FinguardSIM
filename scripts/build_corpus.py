"""Guidance corpus: fetch, pin, check and build passages from data/corpus/sources.json.

    python scripts/build_corpus.py check            # what is present, pinned and verified
    python scripts/build_corpus.py fetch            # download missing source files
    python scripts/build_corpus.py pin --source ID  # record SHA-256 of a newly downloaded file
    python scripts/build_corpus.py build            # verified files -> data/corpus/build/

Raw files (data/corpus/raw/) and built passages (data/corpus/build/) are gitignored.
"""
from __future__ import annotations

import argparse
import json
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))

from finguardsim.corpus import CorpusError, build, fetch, load_manifest, raw_path, sha256_file, verify  # noqa: E402

MANIFEST = ROOT / "data" / "corpus" / "sources.json"
RAW = ROOT / "data" / "corpus" / "raw"
OUT = ROOT / "data" / "corpus" / "build"


def _selected(manifest, ids):
    known = {s.source_id for s in manifest.sources}
    unknown = set(ids or []) - known
    if unknown:
        raise SystemExit(f"Unknown source id(s): {', '.join(sorted(unknown))}")
    return [s for s in manifest.sources if not ids or s.source_id in ids]


def cmd_check(args) -> int:
    manifest = load_manifest(MANIFEST)
    problems = 0
    for spec in _selected(manifest, args.source):
        path = raw_path(RAW, spec)
        if not path.exists():
            state = "missing"
        elif spec.sha256 is None:
            state = f"present, not pinned (sha256 {sha256_file(path)})"
        else:
            try:
                verify(spec, path)
                state = "verified"
            except CorpusError as exc:
                state, problems = f"MISMATCH: {exc}", problems + 1
        print(f"{spec.source_id:<22} {spec.status:<8} {state}")
    return 1 if problems else 0


def cmd_fetch(args) -> int:
    manifest = load_manifest(MANIFEST)
    failed = 0
    for spec in _selected(manifest, args.source):
        try:
            path = fetch(spec, RAW)
            if spec.sha256:
                verify(spec, path)
                print(f"{spec.source_id}: verified")
            else:
                print(f"{spec.source_id}: downloaded, not pinned; sha256 {sha256_file(path)}")
        except CorpusError as exc:
            failed += 1
            print(f"{spec.source_id}: {exc}")
    return 1 if failed else 0


def cmd_pin(args) -> int:
    if not args.source:
        raise SystemExit("pin needs --source ID (pinning is a deliberate, per-source step)")
    data = json.loads(MANIFEST.read_text(encoding="utf-8"))
    by_id = {s["source_id"]: s for s in data["sources"]}
    for source_id in args.source:
        entry = by_id.get(source_id)
        if entry is None:
            raise SystemExit(f"Unknown source id: {source_id}")
        path = RAW / f"{source_id}.pdf"
        if not path.exists():
            raise SystemExit(f"{source_id}: no raw file at {path}; run fetch first")
        digest = sha256_file(path)
        if entry["sha256"] and entry["sha256"] != digest:
            raise SystemExit(f"{source_id}: already pinned to a different hash; review the source "
                             "and edit the manifest by hand if the change is intended")
        entry["sha256"], entry["retrieved_on"] = digest, date.today().isoformat()
        print(f"{source_id}: pinned {digest}")
    MANIFEST.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    load_manifest(MANIFEST)  # still valid after the edit
    print("Set available_at and status=active by hand once the date basis is checked.")
    return 0


def cmd_build(args) -> int:
    try:
        report = build(MANIFEST, RAW, OUT, set(args.source) if args.source else None)
    except CorpusError as exc:
        print(f"Build stopped: {exc}")
        return 1
    for source_id, info in report["sources"].items():
        print(f"{source_id:<22} {info['passages']:>4} passages" +
              (f"  ({len(info['warnings'])} warnings)" if info["warnings"] else ""))
    for source_id, reason in report["skipped"].items():
        print(f"{source_id:<22} skipped: {reason}")
    print(f"{report['passages']} passages, complete={report['complete']}, "
          f"passages_sha256={report['passages_sha256'][:16]}… -> {OUT}")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("command", choices=["check", "fetch", "pin", "build"])
    parser.add_argument("--source", action="append", help="limit to a source id (repeatable)")
    args = parser.parse_args()
    return {"check": cmd_check, "fetch": cmd_fetch, "pin": cmd_pin, "build": cmd_build}[args.command](args)


if __name__ == "__main__":
    raise SystemExit(main())
