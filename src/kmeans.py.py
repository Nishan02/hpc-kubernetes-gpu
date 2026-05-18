"""
Distributed K-Means clustering for the HPC cluster.

Usage:
    python3 kmeans.py <cpu|gpu> <size> <k>

Examples:
    python3 kmeans.py cpu 300000 10    # CPU worker: 300k points, 10 clusters
    python3 kmeans.py gpu 700000 10    # GPU worker: 700k points, 10 clusters

Workload split:
    - GPU worker handles 70% of the dataset (larger share, faster hardware)
    - CPU worker handles 30% of the dataset

Each worker runs 10 iterations of Lloyd's algorithm and prints execution time.
"""

import sys
import time


def kmeans_cpu(size: int, k: int, iterations: int = 10):
    import numpy as np

    X = np.random.rand(size, 2).astype("float32")
    centroids = X[:k].copy()

    for _ in range(iterations):
        # Distance from every point to every centroid: (size, k)
        diff = X[:, None, :] - centroids[None, :, :]          # (size, k, 2)
        distances = np.sqrt((diff ** 2).sum(axis=2))           # (size, k)
        labels = np.argmin(distances, axis=1)                  # (size,)

        new_centroids = np.zeros_like(centroids)
        for i in range(k):
            mask = labels == i
            new_centroids[i] = X[mask].mean(axis=0) if mask.any() else centroids[i]
        centroids = new_centroids

    return labels, centroids


def kmeans_gpu(size: int, k: int, iterations: int = 10):
    import cupy as cp

    X = cp.random.rand(size, 2, dtype=cp.float32)
    centroids = X[:k].copy()

    for _ in range(iterations):
        diff = X[:, None, :] - centroids[None, :, :]
        distances = cp.sqrt((diff ** 2).sum(axis=2))
        labels = cp.argmin(distances, axis=1)

        new_centroids = cp.zeros_like(centroids)
        for i in range(k):
            mask = labels == i
            new_centroids[i] = X[mask].mean(axis=0) if mask.any() else centroids[i]
        centroids = new_centroids

    cp.cuda.Stream.null.synchronize()
    return cp.asnumpy(labels), cp.asnumpy(centroids)


def main():
    if len(sys.argv) < 4:
        print("Usage: python3 kmeans.py <cpu|gpu> <size> <k>")
        sys.exit(1)

    mode = sys.argv[1].lower()
    size = int(sys.argv[2])
    k = int(sys.argv[3])

    print(f"[kmeans] mode={mode.upper()}  points={size}  clusters={k}")
    start = time.perf_counter()

    if mode == "cpu":
        labels, centroids = kmeans_cpu(size, k)
    elif mode == "gpu":
        labels, centroids = kmeans_gpu(size, k)
    else:
        print(f"Unknown mode '{mode}'. Use 'cpu' or 'gpu'.")
        sys.exit(1)

    elapsed = time.perf_counter() - start
    print(f"[kmeans] {mode.upper()} K-Means complete")
    print(f"[kmeans] Points: {size}  Clusters: {k}")
    print(f"[kmeans] Time taken: {elapsed:.4f} s")


if __name__ == "__main__":
    main()
