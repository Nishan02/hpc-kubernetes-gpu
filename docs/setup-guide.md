# Setup guide

This walkthrough covers every step to reproduce the cluster from scratch.

---

## Prerequisites

- Three machines (physical or VMs) running Ubuntu 22.04 LTS
- All machines on the same local network
- Internet access on each machine
- SSH access from the master node to all worker nodes

---

## Step 1 — Network configuration

Assign static IPs so nodes always reach each other at the same address.

On each machine, edit `/etc/netplan/01-netcfg.yaml` (adjust the interface name — usually `enp3s0` or `eth0`):

```yaml
network:
  version: 2
  ethernets:
    enp3s0:
      dhcp4: no
      addresses: [192.168.1.100/24]   # change per node
      gateway4: 192.168.1.1
      nameservers:
        addresses: [8.8.8.8, 8.8.4.4]
```

Apply and verify:

```bash
sudo netplan apply
ping 192.168.1.101   # from master to worker1
ping 192.168.1.102   # from master to worker2
```

---

## Step 2 — Passwordless SSH (master → workers)

```bash
# On master node
ssh-keygen                          # press Enter for all prompts
ssh-copy-id kundan@192.168.1.101    # GPU worker
ssh-copy-id gaurav@192.168.1.102    # CPU worker

# Verify
ssh kundan@192.168.1.101 hostname   # should print without password prompt
```

---

## Step 3 — Ansible: prepare all nodes

Install Ansible on the master only:

```bash
sudo apt update && sudo apt install ansible -y
ansible --version
```

Edit `ansible/inventory.ini` with your actual usernames and IPs, then run:

```bash
cd ansible
ansible all -m ping                  # confirm connectivity
ansible-playbook -i inventory.ini setup.yml
```

The playbook:
- Disables swap (required by Kubernetes)
- Loads `br_netfilter` kernel module
- Enables `net.bridge.bridge-nf-call-iptables` and `net.ipv4.ip_forward`
- Installs Docker on every node

---

## Step 4 — Install Kubernetes components (all nodes)

Run on **every node** (master and both workers):

```bash
sudo apt update
sudo apt install -y apt-transport-https ca-certificates curl

curl -fsSL https://packages.cloud.google.com/apt/doc/apt-key.gpg | sudo apt-key add -
sudo apt-add-repository "deb http://apt.kubernetes.io/ kubernetes-xenial main"

sudo apt update
sudo apt install -y kubelet kubeadm kubectl
sudo apt-mark hold kubelet kubeadm kubectl
```

---

## Step 5 — Initialise the cluster (master only)

```bash
sudo swapoff -a

sudo kubeadm init \
  --apiserver-advertise-address=192.168.1.100 \
  --pod-network-cidr=192.168.0.0/16

# Configure kubectl for the current user
mkdir -p $HOME/.kube
sudo cp -i /etc/kubernetes/admin.conf $HOME/.kube/config
sudo chown $(id -u):$(id -g) $HOME/.kube/config

# Install Calico networking plugin
kubectl apply -f https://docs.projectcalico.org/manifests/calico.yaml
```

Save the `kubeadm join` command printed at the end — you will need it for the workers.

---

## Step 6 — Join worker nodes

Run the join command from step 5 on **each worker node**:

```bash
sudo kubeadm join 192.168.1.100:6443 \
  --token <token> \
  --discovery-token-ca-cert-hash sha256:<hash>
```

Back on the master, verify:

```bash
kubectl get nodes
# NAME      STATUS   ROLES           AGE   VERSION
# master    Ready    control-plane   5m    v1.29.x
# worker1   Ready    <none>          2m    v1.29.x
# worker2   Ready    <none>          2m    v1.29.x
```

Label the GPU node:

```bash
kubectl label node worker1 gpu=true
```

---

## Step 7 — GPU setup (worker1 only)

```bash
# Install NVIDIA drivers
sudo apt install nvidia-driver-535 -y
sudo reboot

# Verify after reboot
nvidia-smi

# Install CUDA toolkit
sudo apt install nvidia-cuda-toolkit -y
nvcc --version

# Install NVIDIA container toolkit
distribution=$(. /etc/os-release; echo $ID$VERSION_ID)
curl -s -L https://nvidia.github.io/libnvidia-container/gpgkey | sudo apt-key add -
curl -s -L https://nvidia.github.io/libnvidia-container/$distribution/libnvidia-container.list \
  | sudo tee /etc/apt/sources.list.d/nvidia-container-toolkit.list
sudo apt update && sudo apt install -y nvidia-container-toolkit

sudo systemctl restart containerd

# Test GPU inside a container
sudo ctr images pull docker.io/nvidia/cuda:12.2.0-base-ubuntu22.04
sudo ctr run --rm --gpus 0 docker.io/nvidia/cuda:12.2.0-base-ubuntu22.04 test nvidia-smi
```

Back on the master, deploy the NVIDIA device plugin:

```bash
kubectl apply -f https://raw.githubusercontent.com/NVIDIA/k8s-device-plugin/v0.14.5/nvidia-device-plugin.yml

# Confirm GPU is visible to Kubernetes
kubectl describe node worker1 | grep -i gpu
# nvidia.com/gpu: 1
```

---

## Step 8 — Build and push the Docker image

```bash
cd docker
docker build -t <your-dockerhub-username>/kmeans:latest .
docker push <your-dockerhub-username>/kmeans:latest
```

Update the `image:` field in `kubernetes/cpu-job.yaml` and `kubernetes/gpu-job.yaml`.

---

## Step 9 — Run the workloads

```bash
kubectl apply -f kubernetes/cpu-job.yaml
kubectl apply -f kubernetes/gpu-job.yaml

# Watch pods
kubectl get pods -w

# Fetch logs
kubectl logs job/cpu-job
kubectl logs job/gpu-job
```

---

## Troubleshooting

**`kubeadm init` fails with preflight errors**

```bash
sudo modprobe br_netfilter
echo 1 | sudo tee /proc/sys/net/ipv4/ip_forward
echo 1 | sudo tee /proc/sys/net/bridge/bridge-nf-call-iptables
sudo swapoff -a
```

**Worker node cannot join**

```bash
# Regenerate join token on master
kubeadm token create --print-join-command
```

**API server connection refused**

```bash
sudo systemctl restart containerd
sudo systemctl restart kubelet
kubectl get nodes
```

**GPU not detected in pod**

```bash
sudo systemctl restart containerd
kubectl delete -f https://raw.githubusercontent.com/NVIDIA/k8s-device-plugin/v0.14.5/nvidia-device-plugin.yml
kubectl apply  -f https://raw.githubusercontent.com/NVIDIA/k8s-device-plugin/v0.14.5/nvidia-device-plugin.yml
```

**Pod stuck in `ErrImagePull`**

- Check image name and tag exactly match what was pushed to DockerHub
- Ensure the DockerHub repository is public
- Run `docker pull <image>` on the worker node manually to test
