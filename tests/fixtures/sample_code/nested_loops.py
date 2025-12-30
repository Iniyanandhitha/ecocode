"""Sample code with nested loops that could be vectorized."""
import numpy as np

def inefficient_matrix_multiply(a, b):
    """Inefficient nested loop matrix multiplication."""
    result = np.zeros((len(a), len(b[0])))
    for i in range(len(a)):
        for j in range(len(b[0])):
            for k in range(len(b)):
                result[i][j] += a[i][k] * b[k][j]
    return result
