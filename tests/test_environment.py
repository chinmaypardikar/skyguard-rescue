"""First automated test: checks that NumPy does basic maths correctly."""

import numpy as np


def test_numpy_sum():
    numbers = np.array([1, 2, 3])
    assert numbers.sum() == 6
