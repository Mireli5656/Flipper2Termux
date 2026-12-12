import unittest

from flipper2termux import ir, usb

SAMPLE = """Filetype: IR signals file
Version: 1
#
name: Power
type: parsed
protocol: NEC
address: 04 00 00 00
command: 08 00 00 00
#
name: Raw
type: raw
frequency: 38000
data: 9000 4500 560
"""


class Tests(unittest.TestCase):
    def test_parse(self):
        self.assertEqual([s["name"] for s in ir.parse(SAMPLE)], ["Power", "Raw"])

    def test_nec(self):
        frequency, pattern = ir.encode(ir.parse(SAMPLE)[0])
        self.assertEqual((frequency, len(pattern)), (38000, 67))
        self.assertEqual(pattern[:8], [9000, 4500, 560, 560, 560, 560, 560, 1690])

    def test_raw(self):
        self.assertEqual(ir.encode(ir.parse(SAMPLE)[1]),
                         (38000, [9000, 4500, 560]))

    def test_find_cdc(self):
        desc = bytes([9, 4, 0, 0, 1, 2, 2, 0, 0,
                      9, 4, 1, 0, 2, 10, 0, 0, 0,
                      7, 5, 0x01, 2, 64, 0, 0,
                      7, 5, 0x82, 2, 64, 0, 0])
        self.assertEqual(usb.find_cdc(desc), (0, 1, 0x82, 0x01))
