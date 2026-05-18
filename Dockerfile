# Base: NVIDIA CUDA 12.2 runtime on Ubuntu 22.04
# Enables GPU-accelerated execution with CuPy inside containers.
# The same image is used for both CPU and GPU pods — the mode is
# controlled by the command-line argument passed in the Kubernetes YAML.

FROM nvidia/cuda:12.2.0-runtime-ubuntu22.04

WORKDIR /app

# Install Python and pip
RUN apt-get update && apt-get install -y --no-install-recommends \
        python3 \
        python3-pip \
    && rm -rf /var/lib/apt/lists/*

# Install Python dependencies
# cupy-cuda12x matches the CUDA 12.x runtime in the base image
RUN pip3 install --no-cache-dir \
        numpy \
        cupy-cuda12x

# Copy computation scripts
COPY kmeans.py .
COPY matrix_multiply.py .

# Default command: run K-Means on CPU with 100,000 points, 10 clusters
# Override this with the `command` + `args` fields in the Kubernetes YAML.
CMD ["python3", "kmeans.py", "cpu", "100000", "10"]
