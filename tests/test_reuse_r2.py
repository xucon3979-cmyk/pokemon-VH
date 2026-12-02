import struct
import unittest
import zlib
from tools.reuse_r2 import apply_bps

def var(n):
    out = bytearray()
    while True:
        x = n & 127
        n >>= 7
        if n == 0:
            out.append(x | 128)
            return bytes(out)
        out.append(x)
        n -= 1

def patch(src, dst, commands):
    body = b"BPS1" + var(len(src)) + var(len(dst)) + var(0) + commands
    body += struct.pack("<II",zlib.crc32(src),zlib.crc32(dst))
    return body + struct.pack("<I",zlib.crc32(body))

class TestBPS(unittest.TestCase):
    def test_four_modes(self):
        src = b"abcd"
        dst = b"abZcdZZZZZ"
        commands = var(4) + var(1) + b"Z" + var(6) + var(4) + var(3) + var(4) + var(15) + var(4)
        # SourceRead ab; TargetRead Z; SourceCopy cd; TargetCopy Z at offset 2;
        # TargetCopy 4 bytes from offset 5 (overlap).
        commands = var(4)+var(1)+b"Z"+var(6)+var(4)+var(3)+var(4)+var(15)+var(4)
        self.assertEqual(apply_bps(src, patch(src,dst,commands)),dst)
    def test_wrong_source(self):
        p = patch(b"a",b"a",var(0))
        with self.assertRaises(ValueError):
            apply_bps(b"b",p)
    def test_corrupt_patch(self):
        p = bytearray(patch(b"a",b"a",var(0)))
        p[-1] ^= 1
        with self.assertRaises(ValueError):
            apply_bps(b"a",p)
