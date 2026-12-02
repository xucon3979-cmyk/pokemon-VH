"""Audit local translation inventories; never writes a ROM."""
import argparse
import hashlib
import json
import re
import struct
from collections import Counter
from pathlib import Path
import unicodedata

TOKEN = re.compile(r"\\x[0-9A-Fa-f]{4}")
def tokens(s):
    return [x.upper() for x in TOKEN.findall(s)]

def audit(folder):
    totals = {}
    issues = []
    manifest = json.loads((folder / "manifest.json").read_text(encoding="utf-8"))
    for name in ("system", "story"):
        counts = Counter()
        totals[name] = counts
        seen = set()
        with (folder / (name+".jsonl")).open(encoding="utf-8") as f:
            for lineno, line in enumerate(f, 1):
                counts["rows"] += 1
                row = json.loads(line)
                id_ = row.get("id", f"{name}:line{lineno}")
                if id_ in seen:
                    issues.append((id_, "duplicate ID"))
                seen.add(id_)
                if "error" in row:
                    counts["decode_error"] += 1
                    issues.append((id_, row["error"]))
                    continue
                source = row["source"]
                vi = row.get("vi")
                status = row.get("status", "pending")
                words = row["words"]
                digest = hashlib.sha256(struct.pack(f"<{len(words)}H", *words)).hexdigest()
                if digest != row["source_sha256"]:
                    issues.append((id_, "source digest mismatch"))
                counts[status] += 1
                if status not in ("pending", "draft", "reviewed", "keep"):
                    issues.append((id_, "unknown status"))
                if status in ("draft", "reviewed"):
                    if not isinstance(vi, str) or not vi.strip():
                        issues.append((id_, "missing translation"))
                        continue
                    if tokens(source) != tokens(vi):
                        issues.append((id_, "control words changed"))
                    if vi != unicodedata.normalize("NFC", vi):
                        issues.append((id_, "not NFC"))
                    if vi == source:
                        issues.append((id_, "unchanged; review or mark keep"))
                    if "\ufffd" in vi or any(ord(c) > 0xffff for c in vi):
                        issues.append((id_, "unsupported character candidate"))
                if status == "keep" and vi not in (None, source):
                    issues.append((id_, "keep has modified text"))
        counts["unreviewed"] = counts["pending"] + counts["draft"]
        expected = manifest["archives"][name]
        if expected.get("archive_error") or expected["bank_errors"] or expected["errors"]:
            issues.append((name, "extraction incomplete"))
        if counts["rows"] != expected["entries"] + expected["bank_errors"] or not counts["rows"]:
            issues.append((name, "inventory count mismatch or empty archive"))
    return {"counts": totals, "issues": issues,
            "complete": not issues and all(v["unreviewed"] == 0 for v in totals.values())}

if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("folder", type=Path)
    p.add_argument("--report", type=Path)
    a = p.parse_args()
    r = audit(a.folder)
    output = json.dumps(r, ensure_ascii=False, indent=2)
    if a.report:
        a.report.write_text(output, encoding="utf-8")
    print(output)
    raise SystemExit(0 if r["complete"] else 1)
