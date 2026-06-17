import unittest

from StrategyBT.micro.operators import Operator, compare


class TestOperators(unittest.TestCase):
    def test_greater(self):
        self.assertTrue(compare(5, Operator.GREATER, 3))
        self.assertFalse(compare(3, Operator.GREATER, 5))

    def test_lower(self):
        self.assertTrue(compare(2, Operator.LOWER, 5))

    def test_equal(self):
        self.assertTrue(compare(1.0, Operator.EQUAL, 1.001, tolerance=0.01))

    def test_range(self):
        self.assertTrue(compare(10.0, Operator.RANGE, 10.05, tolerance=0.1))


if __name__ == "__main__":
    unittest.main()
