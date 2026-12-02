"""Read-only Gen V message inventory. No ROM or source dump is uploaded."""
import argparse
import hashlib
import json
import struct
from pathlib import Path
import unicodedata

ARCHIVES = {"system": "a/0/0/2", "story": "a/0/0/3"}

def u16(b, p):
    return struct.unpack_from("<H", b, p)[0]

def u32(b, p):
    return struct.unpack_from("<I", b, p)[0]

def decrypt(words):
    if not words:
        return []
    key = words[-1] ^ 0xffff
    result = [0] * len(words)
    for i in range(len(words)-1, -1, -1):
        result[i] = words[i] ^ key
        key = ((key >> 3) | (key << 13)) & 0xffff
    return result

def unpack9(words):
    acc = bits = 0
    out = []
    for word in words:
        acc |= word << bits
        bits += 16
        while bits >= 9:
            c = acc & 511
            acc >>= 9
            bits -= 9
            if c & 255 == 255:
                return out
            if c not in (0, 1):
                out.append(c)
    raise ValueError("missing compressed terminator")

def display(words):
    out = []
    i = 0
    while i < len(words):
        c = words[i]
        if c == 0xf000:
            if i + 2 >= len(words):
                raise ValueError("truncated control header")
            end = i + 3 + words[i+2]
            if end > len(words):
                raise ValueError("truncated control sequence")
            out.append("".join(f"\\x{x:04X}" for x in words[i:end]))
            i = end
            continue
        ch = chr(c)
        if c == 92 or c >= 0xe000 or unicodedata.category(ch)[0] == "C":
            out.append(f"\\x{c:04X}")
        else:
            out.append(ch)
        i += 1
    return "".join(out)

def decode_bank(b):
    sections, count = u16(b, 0), u16(b, 2)
    if not 1 <= sections <= 32 or 12 + sections * 4 > len(b):
        raise ValueError("invalid section table")
    for s in range(sections):
        start = u32(b, 12+4*s)
        size = u32(b, start)
        if start < 12+4*sections or size < 4+8*count or start+size > len(b):
            raise ValueError(f"invalid section {s}")
        for i in range(count):
            p = start+4+8*i
            offset, n, flags = struct.unpack_from("<IHH", b, p)
            if not n or offset < 4+8*count or offset+2*n > size:
                yield s, i, {"error": "invalid entry bounds"}
                continue
            try:
                raw = decrypt(struct.unpack_from(f"<{n}H", b, start+offset))
                compressed = bool(raw and raw[0] == 0xf100)
                words = unpack9(raw[1:]) if compressed else raw
                # Preserve every original unit separately for later validation.
                rendered = display(words)
                yield s, i, {"source": rendered, "words": words,
                             "compressed": compressed, "flags": flags,
                             "source_sha256": hashlib.sha256(
                                 struct.pack(f"<{len(words)}H", *words)).hexdigest(),
                             "vi": None, "status": "pending"}
            except (ValueError, struct.error) as exc:
                yield s, i, {"error": str(exc)}

def extract(rom_path, output):
    import ndspy.rom
    import ndspy.narc
    if output.exists():
        raise SystemExit("Output exists; choose a new folder to avoid overwriting translations.")
    rom = ndspy.rom.NintendoDSRom.fromFile(str(rom_path))
    h = hashlib.sha256()
    with rom_path.open("rb") as f:
        for block in iter(lambda: f.read(1024*1024), b""):
            h.update(block)
    output.mkdir(parents=True)
    report = {"rom_sha256": h.hexdigest(), "archives": {}}
    for name, path in ARCHIVES.items():
        stat = {"banks": 0, "entries": 0, "decoded": 0, "errors": 0, "bank_errors": 0}
        report["archives"][name] = stat
        with (output / (name+".jsonl")).open("w", encoding="utf-8") as out:
            try:
                files = ndspy.narc.NARC(rom.getFileByName(path)).files
                stat["banks"] = len(files)
            except Exception as exc:
                stat["archive_error"] = str(exc)
                continue
            for bank, data in enumerate(files):
                try:
                    for section, entry, row in decode_bank(data):
                        stat["entries"] += 1
                        stat["errors" if "error" in row else "decoded"] += 1
                        row.update(id=f"{name}:{bank}:{section}:{entry}")
                        out.write(json.dumps(row, ensure_ascii=False)+"\n")
                except (ValueError, struct.error) as exc:
                    stat["bank_errors"] += 1
                    out.write(json.dumps({"id": f"{name}:{bank}", "error": str(exc)})+"\n")
    (output / "manifest.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))
    return report

if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("rom", type=Path)
    p.add_argument("--out", type=Path, default=Path("work/v108"))
    a = p.parse_args()
    r = extract(a.rom, a.out)
    if any(v["errors"] or v["bank_errors"] or "archive_error" in v
           for v in r["archives"].values()):
        raise SystemExit(2)
