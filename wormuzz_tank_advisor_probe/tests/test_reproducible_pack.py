# -*- coding: utf-8 -*-
"""ADVISOR-REPRODUCIBLE-PACK-1 — byte-identical wotmod on repeated pack."""
from __future__ import print_function

import hashlib
import os
import subprocess
import sys
import unittest
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
PACK = os.path.join(ROOT, '_pack.py')
OUT = os.path.join(ROOT, 'diag_output', 'wormuzz.tank_advisor.wotmod')


def _sha256(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        while True:
            chunk = f.read(65536)
            if not chunk:
                break
            h.update(chunk)
    return h.hexdigest().upper()


def _run_pack():
    subprocess.check_call([sys.executable, PACK], cwd=ROOT)


class TestReproduciblePack1(unittest.TestCase):
    def test_double_pack_byte_identical(self):
        _run_pack()
        with open(OUT, 'rb') as f:
            blob1 = f.read()
        sha1 = _sha256(OUT)

        _run_pack()
        with open(OUT, 'rb') as f:
            blob2 = f.read()
        sha2 = _sha256(OUT)

        self.assertEqual(len(blob1), len(blob2))
        self.assertEqual(blob1, blob2)
        self.assertEqual(sha1, sha2)
        self.assertTrue(len(sha1) == 64)

    def test_zip_inventory_clean(self):
        if not os.path.isfile(OUT):
            _run_pack()
        with zipfile.ZipFile(OUT, 'r') as z:
            self.assertIsNone(z.testzip())
            names = z.namelist()
        self.assertEqual(len(names), 34)
        for n in names:
            low = n.lower()
            self.assertNotIn('probe', low, n)
            self.assertFalse(low.endswith('.py'), n)
            self.assertNotIn('/tests/', low, n)
            self.assertNotIn('diag_output', low, n)
            self.assertNotIn('/backups/', low, n)
        with open(os.path.join(ROOT, 'src', 'meta.xml'), 'rb') as f:
            self.assertIn(b'0.2.40', f.read())


if __name__ == '__main__':
    unittest.main(verbosity=2)
