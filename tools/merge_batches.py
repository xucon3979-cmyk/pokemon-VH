"""Merge published translation batches into a new local inventory; never edits ROM."""
import argparse
import hashlib
import json
import re
import shutil
import struct
import unicodedata
from pathlib import Path

EXPECTED = "dccaf33cf2cc2585b2a0d097adc0a919725f3e3d8682f2622fe48d2c2b7ab711"
TOKEN = re.compile(r"\\x[0-9a-fA-F]{4}")

def read_rows(path):
    with path.open(encoding="utf-8") as f:
        for line in f:
            if line.strip():
                yield json.loads(line)

def tokens(s):
    return [t.upper() for t in TOKEN.findall(s)]

def merge(inventory, batches, output):
    manifest = json.loads((inventory / "manifest.json").read_text(encoding="utf-8"))
    if manifest["rom_sha256"] != EXPECTED:
        raise ValueError("Wrong source ROM SHA-256")
    if output.exists():
        raise ValueError("Output exists; choose a new directory")
    updates = {}
    for path in sorted(batches.glob("batch-*.jsonl")):
        for row in read_rows(path):
            if row["id"] in updates:
                raise ValueError("Duplicate translation ID: " + row["id"])
            updates[row["id"]] = row
    if not updates:
        raise ValueError("No translation batches found")
    seen = set()
    counts = {"draft": 0, "reviewed": 0, "keep": 0}
    all_rows = {}
    for name in ("story", "system"):
        rows = list(read_rows(inventory / (name + ".jsonl")))
        expected = manifest["archives"][name]
        if expected.get("archive_error") or expected["errors"] or expected["bank_errors"] or len(rows) != expected["entries"]:
            raise ValueError("Incomplete source inventory: " + name)
        for row in rows:
            id_ = row["id"]
            if id_ in seen or "error" in row:
                raise ValueError("Invalid source row: " + id_)
            seen.add(id_)
            if id_ not in updates:
                continue
            update = updates[id_]
            words = row["words"]
            digest = hashlib.sha256(struct.pack("<" + "H"*len(words), *words)).hexdigest()
            if digest != row["source_sha256"] or digest != update["source_sha256"]:
                raise ValueError("Source hash mismatch: " + id_)
            status = update["status"]
            if status not in counts:
                raise ValueError("Invalid status: " + id_)
            vi = update.get("vi")
            if status == "keep":
                if vi is not None and vi != row["source"]:
                    raise ValueError("Changed keep row: " + id_)
            else:
                if not isinstance(vi, str) or not vi.strip() or tokens(vi) != tokens(row["source"]):
                    raise ValueError("Invalid translation or control sequence: " + id_)
                if vi != unicodedata.normalize("NFC", vi):
                    raise ValueError("Non-NFC translation: " + id_)
            row.update(vi=vi, status=status)
            counts[status] += 1
        all_rows[name] = rows
    if updates.keys() - seen:
        raise ValueError("Unknown translation IDs")
    output.mkdir(parents=True)
    shutil.copyfile(inventory / "manifest.json", output / "manifest.json")
    for name, rows in all_rows.items():
        with (output / (name+".jsonl")).open("w", encoding="utf-8") as f:
            for row in rows:
                f.write(json.dumps(row, ensure_ascii=False)+"\n")
    print(json.dumps(counts, indent=2))

if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("inventory", type=Path)
    p.add_argument("--batches", type=Path, default=Path("translations/v108"))
    p.add_argument("--out", type=Path, default=Path("work/v108-merged"))
    a = p.parse_args()
    merge(a.inventory, a.batches, a.out)
