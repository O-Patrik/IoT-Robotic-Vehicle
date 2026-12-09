import unittest
from calibration import calculate
class CalibrationTests(unittest.TestCase):
    def test_linear(self): self.assertAlmostEqual(calculate([('linear',7.5,100)])["linear"][0],7.5)
    def test_angular(self): self.assertAlmostEqual(calculate([('angular',1,85)])["angular"][0],90/85)
    def test_invalid(self):
        with self.assertRaises(ValueError):calculate([('linear',0,100)])
