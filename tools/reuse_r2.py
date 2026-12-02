"""Recover R2 translations locally, with exact source matching.
Outputs private review candidates, not a public release or edited v1.0.8 ROM.
"""
import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path
import re
import struct
import tempfile
import unicodedata
import zlib
try:
    from .extract import extract
except ImportError:
    from extract import extract

TOKEN = re.compile(r"\\x[0-9A-Fa-f]{4}")
def tokens(s):
    return [x.upper() for x in TOKEN.findall(s)]

def apply_bps(source, patch):
    if len(patch) < 19 or patch[:4] != b"BPS1":
        raise ValueError("Not a BPS patch")
    src_crc, dst_crc, patch_crc = struct.unpack_from("<III", patch, len(patch)-12)
    if zlib.crc32(patch[:-4]) != patch_crc:
        raise ValueError("BPS checksum mismatch")
    if zlib.crc32(source) != src_crc:
        raise ValueError(f"Wrong source ROM: need CRC32 {src_crc:08X}; got {zlib.crc32(source):08X}")
    p = 4
    end = len(patch)-12
    def var():
        nonlocal p
        value, shift = 0, 1
        while p < end:
            x = patch[p]
            p += 1
            value += (x & 127)*shift
            if x & 128:
                return value
            shift <<= 7
            value += shift
        raise ValueError("Truncated BPS number")
    def signed():
        n = var()
        return -(n >> 1) if n & 1 else n >> 1
    src_size, dst_size, meta = var(), var(), var()
    if src_size != len(source) or not 0 < dst_size <= 1024**3 or p+meta > end:
        raise ValueError("Invalid BPS sizes")
    p += meta
    target = bytearray()
    sp = tp = 0
    while p < end:
        cmd = var()
        mode, count = cmd & 3, (cmd >> 2)+1
        if len(target)+count > dst_size:
            raise ValueError("Target overflow")
        if mode == 0:
            start = len(target)
            if start+count > len(source):
                raise ValueError("SourceRead overflow")
            target.extend(source[start:start+count])
        elif mode == 1:
            if p+count > end:
                raise ValueError("TargetRead overflow")
            target.extend(patch[p:p+count])
            p += count
        elif mode == 2:
            sp += signed()
            if sp < 0 or sp+count > len(source):
                raise ValueError("SourceCopy overflow")
            target.extend(source[sp:sp+count])
            sp += count
        else:
            tp += signed()
            if tp < 0 or tp >= len(target):
                raise ValueError("Invalid TargetCopy")
            # Copy overlapping sequences in blocks; newly written bytes are readable.
            distance = len(target)-tp
            if count <= distance:
                target.extend(target[tp:tp+count])
            else:
                pattern = target[tp:]
                repeats, remainder = divmod(count, distance)
                target.extend(pattern * repeats + pattern[:remainder])
            tp += count
    if len(target) != dst_size or zlib.crc32(target) != dst_crc:
        raise ValueError("Target size or checksum mismatch")
    return target

def load(folder, name):
    rows = {}
    with (folder / (name+".jsonl")).open(encoding="utf-8") as f:
        for line in f:
            row = json.loads(line)
            if "error" in row or row["id"] in rows:
                raise ValueError("Invalid inventory: "+str(row.get("id")))
            rows[row["id"]] = row
    return rows

def verified_inventory(folder):
    manifest = json.loads((folder / "manifest.json").read_text(encoding="utf-8"))
    for name in ("story","system"):
        a = manifest["archives"][name]
        if a.get("archive_error") or a["errors"] or a["bank_errors"]:
            raise ValueError("Incomplete inventory: "+name)
        if len(load(folder,name)) != a["entries"]:
            raise ValueError("Entry count mismatch: "+name)
    return manifest

# Presence of Vietnamese-specific characters is a candidate filter only.
VI = re.compile(r"[ăâđêôơưĂÂĐÊÔƠƯàáảãạằắẳẵặầấẩẫậèéẻẽẹềếểễệìíỉĩịòóỏõọồốổỗộờớởỡợùúủũụừứửữựỳýỷỹỵ]", re.I)
def vietnamese(s):
    return bool(VI.search(TOKEN.sub("",s)))

def compare(old, translated, new, output, batches):
    verified_inventory(old)
    verified_inventory(translated)
    manifest = verified_inventory(new)
    if manifest["rom_sha256"] != "dccaf33cf2cc2585b2a0d097adc0a919725f3e3d8682f2622fe48d2c2b7ab711":
        raise ValueError("Wrong v1.0.8 inventory SHA-256")
    if output.exists():
        raise ValueError("Output exists; rename it first")
    existing = set()
    for path in batches.glob("batch-*.jsonl"):
        with path.open(encoding="utf-8") as f:
            for line in f:
                if line.strip():
                    existing.add(json.loads(line)["id"])
    output.mkdir(parents=True)
    report = {}
    for name in ("story","system"):
        src, dst, target = load(old,name), load(translated,name), load(new,name)
        counts = Counter()
        # Do not pair banks of different sizes: IDs could have shifted.
        old_shapes = Counter(k.rsplit(":",1)[0] for k in src)
        dst_shapes = Counter(k.rsplit(":",1)[0] for k in dst)
        index = defaultdict(set)
        source_counts = Counter(x["source"] for x in src.values())
        target_counts = Counter(x["source"] for x in target.values())
        candidates = {}
        for id_, row in src.items():
            if old_shapes[id_.rsplit(":",1)[0]] != dst_shapes[id_.rsplit(":",1)[0]]:
                continue
            d = dst.get(id_)
            if not d:
                continue
            s, v = row["source"], unicodedata.normalize("NFC",d["source"])
            if s == v or not vietnamese(v):
                continue
            if tokens(s) != tokens(v):
                counts["r2_control_mismatch"] += 1
                continue
            candidates[id_] = (s,v)
            index[s].add(v)
        with (output/(name+"-review.jsonl")).open("w",encoding="utf-8") as out:
            for id_, row in target.items():
                counts["total"] += 1
                s = row["source"]
                if id_ in existing:
                    counts["existing_batch"] += 1
                    continue
                if not TOKEN.sub("",s).strip():
                    counts["blank"] += 1
                    continue
                match = candidates.get(id_)
                if match and match[0] == s:
                    v, method = match[1], "same_id_exact_source"
                elif source_counts[s] == 1 and target_counts[s] == 1 and len(index[s]) == 1:
                    v, method = next(iter(index[s])), "unique_exact_source"
                else:
                    counts["unmatched"] += 1
                    continue
                if tokens(s) != tokens(v):
                    counts["unmatched"] += 1
                    continue
                counts[method] += 1
                out.write(json.dumps({"id":id_,"source_sha256":row["source_sha256"],
                    "source":s,"vi":v,"status":"draft","match":method},ensure_ascii=False)+"\n")
        report[name] = dict(counts)
    (output/"report.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
    print(json.dumps(report,ensure_ascii=False,indent=2))

if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("clean_v106",type=Path)
    p.add_argument("r2_bps",type=Path)
    p.add_argument("--new",type=Path,default=Path("work/v108"))
    p.add_argument("--out",type=Path,default=Path("work/r2-review"))
    p.add_argument("--batches",type=Path,default=Path("translations/v108"))
    a = p.parse_args()
    with tempfile.TemporaryDirectory(prefix="pokemon-r2-") as t:
        tmp = Path(t)
        print("Checking and applying BPS locally...")
        patched = tmp/"r2.nds"
        patched.write_bytes(apply_bps(a.clean_v106.read_bytes(),a.r2_bps.read_bytes()))
        print("Extracting original v1.0.6...")
        extract(a.clean_v106,tmp/"old")
        print("Extracting R2...")
        extract(patched,tmp/"translated")
        compare(tmp/"old",tmp/"translated",a.new,a.out,a.batches)
