import struct
import unittest
from tools.extract import decrypt, unpack9, display, decode_bank

def encrypt(words, key=0x73a1):
    result = []
    for word in words:
        result.append(word ^ key)
        key = ((key << 3) | (key >> 13)) & 0xffff
    return struct.pack("<"+"H"*len(result), *result)

def bank(words):
    payload = encrypt(words)
    size = 12 + len(payload)
    return struct.pack("<HHIIII IHH", 1, 1, size, 0, 16, size,
                       12, len(words), 3) + payload

class CodecTests(unittest.TestCase):
    def test_reverse_rotation(self):
        words = [65, 0x1ec7, 0xf000, 0x0100, 1, 0, 0xffff]
        encrypted = encrypt(words)
        self.assertEqual(decrypt(struct.unpack("<7H", encrypted)), words)

    def test_bank(self):
        words = [ord(c) for c in "Xin chào!"] + [0xffff]
        section, entry, row = next(decode_bank(bank(words)))
        self.assertEqual((section, entry), (0, 0))
        self.assertEqual(row["source"], "Xin chào!\\xFFFF")
        self.assertEqual(row["words"], words)
        self.assertEqual(row["flags"], 3)

    def test_compressed(self):
        packed = sum(x << (9*i) for i, x in enumerate([65, 66, 67, 511]))
        self.assertEqual(unpack9([(packed >> (16*i)) & 65535 for i in range(3)]),
                         [65, 66, 67])

    def test_controls(self):
        self.assertEqual(display([0xf000, 0x100, 1, 65, 0xffff]),
                         "\\xF000\\x0100\\x0001\\x0041\\xFFFF")
        with self.assertRaises(ValueError):
            display([0xf000])
        with self.assertRaises(ValueError):
            display([0xf000, 0x100, 5, 0xffff])

    def test_bad_bank(self):
        with self.assertRaises((ValueError, struct.error)):
            list(decode_bank(b"\0"*12))

if __name__ == "__main__":
    unittest.main()
