"""Small CPU tests, no data or weights required."""
import unittest, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import numpy as np
from classify import thresholds, fit, prob
from evaluate import measure


class TestCore(unittest.TestCase):
    def test_per_label_calibration(self):
        y = np.array([[0, 1], [1, 0], [1, 0]])
        scores = np.array([[0.4, 0.32], [0.8, 0.1], [0.6, 0.2]])
        np.testing.assert_allclose(thresholds(y, scores), [0.6, 0.32])

    def test_counts(self):
        y = np.array([[1, 1, 0], [1, 0, 0]])
        pred = np.array([[1, 0, 1], [1, 0, 0]])
        m = measure(y, pred)
        self.assertEqual(m[4], 0.5)
        self.assertEqual(m[5], 0.5)
        self.assertEqual(m[-5:], [1, 1, 1, 1, 0.0])

    def test_chains(self):
        rng = np.random.default_rng(42)
        x = rng.normal(size=(60, 4))
        y = (x[:, :3] > 0).astype(int)
        models = fit("CC", x, y)
        self.assertEqual(len(models), 3)
        scores = prob(models, x)
        self.assertEqual(scores.shape, y.shape)
        self.assertTrue(np.all((scores >= 0) & (scores <= 1)))

    def test_folds(self):
        g = np.repeat(np.arange(5), 3)
        visits = np.zeros((3, len(g)), int)
        for i in range(5):
            test = g == i
            val = g == (i + 1) % 5
            visits += np.stack([~(test | val), val, test])
        np.testing.assert_equal(visits, np.repeat([[3], [1], [1]], len(g), axis=1))
