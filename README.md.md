# HPC Cluster using Kubernetes with GPU Acceleration

A distributed High Performance Computing (HPC) cluster built with Kubernetes, Docker, Ansible, and NVIDIA CUDA — submitted as a B.Tech (CSE) project at **Motilal Nehru National Institute of Technology Allahabad**, May 2026.

**Team:** Kundan Kumar · Nishan Raj Regmi · Mathi Hema Santoshi  
**Supervisor:** Dr. Vishal Srivastava

---

## Results

| Workload | Single node | Cluster | Speedup |
|---|---|---|---|
| Matrix multiplication | 3.45 s | 0.51 s | **6.76×** |
| K-Means clustering | 14.00 s | 6.02 s | **2.32×** |

---

## Architecture

![Cluster architecture](docs/images/architecture.svg)

The cluster follows a master-worker model. The Kubernetes control plane schedules workloads across a CPU worker and a GPU worker, which execute in parallel. Results are aggregated after both pods complete.

| Node | IP | Role | Hardware |
|---|---|---|---|
| Master | 192.168.1.100 | Control plane | Multi-core CPU, 8 GB RAM |
| worker1 | 192.168.1.101 | GPU worker | Multi-core CPU, 16 GB RAM, NVIDIA RTX 3050 |
| worker2 | 192.168.1.102 | CPU worker | Multi-core CPU, 8–16 GB RAM |

---

## Repository structure

```
hpc-kubernetes-gpu/
├── ansible/
│   ├── inventory.ini       # Cluster node definitions
│   └── setup.yml           # Playbook: prepares all nodes for Kubernetes
├── kubernetes/
│   ├── cpu-job.yaml        # Kubernetes Job for the CPU worker
│   └── gpu-job.yaml        # Kubernetes Job for the GPU worker
├── scripts/
│   ├── matrix_multiply.py  # Distributed matrix multiplication (NumPy / CuPy)
│   └── kmeans.py           # Distributed K-Means clustering (NumPy / CuPy)
├── docker/
│   └── Dockerfile          # CUDA runtime image with Python + NumPy + CuPy
└── docs/
    ├── images/
    │   └── architecture.svg
    └── setup-guide.md      # Full step-by-step setup walkthrough
```

---

## Tech stack

- **Orchestration:** Kubernetes 1.29 (kubeadm / kubelet / kubectl)
- **Networking:** Calico CNI plugin
- **Containerisation:** Docker + containerd
- **Automation:** Ansible
- **GPU computing:** NVIDIA CUDA 12.2 + CuPy
- **CPU computing:** NumPy
- **OS:** Ubuntu 22.04 LTS

---

## Quick start

### 1. Clone the repo

```bash
git clone https://github.com/Nishan02/hpc-kubernetes-gpu.git
cd hpc-kubernetes-gpu
```

### 2. Edit the Ansible inventory

Open `ansible/inventory.ini` and replace the IP addresses and usernames with your own.

### 3. Prepare all nodes with Ansible

```bash
cd ansible
ansible-playbook -i inventory.ini setup.yml
```

This disables swap, loads kernel modules, and installs Docker on every node.

### 4. Initialise the Kubernetes cluster (master node only)

```bash
sudo kubeadm init \
  --apiserver-advertise-address=192.168.1.100 \
  --pod-network-cidr=192.168.0.0/16

mkdir -p $HOME/.kube
sudo cp -i /etc/kubernetes/admin.conf $HOME/.kube/config
sudo chown $(id -u):$(id -g) $HOME/.kube/config

kubectl apply -f https://docs.projectcalico.org/manifests/calico.yaml
```

### 5. Join worker nodes

Run the `kubeadm join` command printed by `kubeadm init` on each worker node.

```bash
kubectl label node worker1 gpu=true
```

### 6. Set up GPU support on worker1

```bash
sudo apt install nvidia-driver-535 -y && sudo reboot
sudo apt install nvidia-cuda-toolkit -y
sudo apt install nvidia-container-toolkit -y
sudo systemctl restart containerd

kubectl apply -f https://raw.githubusercontent.com/NVIDIA/k8s-device-plugin/v0.14.5/nvidia-device-plugin.yml
```

### 7. Build and push the Docker image

```bash
cd docker
docker build -t <your-dockerhub-username>/kmeans:latest .
docker push <your-dockerhub-username>/kmeans:latest
```

Update the `image:` field in both YAML files to match your image name.

### 8. Deploy workloads

```bash
kubectl apply -f kubernetes/cpu-job.yaml
kubectl apply -f kubernetes/gpu-job.yaml
```

### 9. Monitor and collect results

```bash
kubectl get pods -w
kubectl logs job/cpu-job
kubectl logs job/gpu-job
```

---

## Running scripts locally

### Matrix multiplication

```bash
# CPU mode
python3 scripts/matrix_multiply.py cpu 1500

# GPU mode (requires CUDA)
python3 scripts/matrix_multiply.py gpu 3500
```

### K-Means clustering

```bash
# CPU mode — 300,000 points, 10 clusters
python3 scripts/kmeans.py cpu 300000 10

# GPU mode — 700,000 points, 10 clusters
python3 scripts/kmeans.py gpu 700000 10
```

---

## Workload distribution

The total dataset is split 70/30 between the GPU and CPU nodes, matching their relative processing capability.

```
Input data
    ├── 70% → GPU worker (CuPy + CUDA)  → gpu-job pod
    └── 30% → CPU worker (NumPy)         → cpu-job pod
                    ↓                           ↓
              Parallel execution ──────────────┘
                    ↓
             Result aggregation
```

---

## Challenges solved

| Problem | Solution |
|---|---|
| Network connectivity between nodes | Static IPs, same subnet, verified with `ping` |
| SSH auth for Ansible | Passwordless SSH via `ssh-copy-id` |
| Kubernetes preflight errors | Enabled `br_netfilter` and `ip_forward` |
| Worker nodes not joining | Regenerated join token with `kubeadm token create` |
| GPU not detected in containers | Installed NVIDIA container toolkit, restarted containerd |
| Docker image pull failures | Verified image tags, ensured DockerHub repo is public |
| Cluster slower than single node | Increased dataset sizes; cluster overhead only matters for small workloads |

---

## Future scope

- Deep learning workloads (TensorFlow / PyTorch distributed training)
- Kubernetes Horizontal Pod Autoscaler for dynamic scaling
- Prometheus + Grafana monitoring dashboards
- Multi-GPU and multi-node execution
- Distributed storage (HDFS or object storage)
- Cloud deployment (AWS EKS / GCP GKE / Azure AKS)

---

## Screenshots

> Add screenshots to `docs/images/` — suggested captures:
> - `kubectl get nodes` output showing all three nodes `Ready`
> - `nvidia-smi` output on the GPU worker
> - Pod logs showing execution time for both jobs
> - `kubectl get pods` showing both jobs `Completed`

---

## License

Developed for academic purposes at MNNIT Allahabad.
