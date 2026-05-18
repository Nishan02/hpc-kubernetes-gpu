"""
Distributed matrix multiplication for the HPC cluster.

Usage:
    python3 matrix_multiply.py <cpu|gpu> <rows>

Examples:
    python3 matrix_multiply.py cpu 1500    # CPU worker handles 1500 rows
    python3 matrix_multiply.py gpu 3500    # GPU worker handles 3500 rows

The matrix size is fixed at TOTAL_SIZE x TOTAL_SIZE (5000 x 5000 by default).
Each worker receives a slice of rows, computes its portion of C = A x B,
then prints the execution time. The master script aggregates the results.
"""

import sys
import time


def multiply_cpu(rows: int, total_size: int):
    import numpy as np
    A = np.random.rand(rows, total_size).astype("float32")
    B = np.random.rand(total_size, total_size).astype("float32")
    C = np.dot(A, B)
    return C


def multiply_gpu(rows: int, total_size: int):
    import cupy as cp
    A = cp.random.rand(rows, total_size, dtype=cp.float32)
    B = cp.random.rand(total_size, total_size, dtype=cp.float32)
    C = cp.dot(A, B)
    cp.cuda.Stream.null.synchronize()   # wait for GPU to finish
    return cp.asnumpy(C)


def main():
    if len(sys.argv) < 3:
        print("Usage: python3 matrix_multiply.py <cpu|gpu> <rows>")
        sys.exit(1)

    mode = sys.argv[1].lower()
    rows = int(sys.argv[2])
    total_size = 5000

    print(f"[matrix_multiply] mode={mode.upper()}  rows={rows}  matrix_size={total_size}x{total_size}")
    start = time.perf_counter()

    if mode == "cpu":
        C = multiply_cpu(rows, total_size)
    elif mode == "gpu":
        C = multiply_gpu(rows, total_size)
    else:
        print(f"Unknown mode '{mode}'. Use 'cpu' or 'gpu'.")
        sys.exit(1)

    elapsed = time.perf_counter() - start
    print(f"[matrix_multiply] {mode.upper()} processed {rows} rows")
    print(f"[matrix_multiply] Output shape: {C.shape}")
    print(f"[matrix_multiply] Time taken: {elapsed:.4f} s")


if __name__ == "__main__":
    main()
