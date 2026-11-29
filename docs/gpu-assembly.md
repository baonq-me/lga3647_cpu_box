# Stiffness-matrix assembly on the GPU

| | |
|---|---|
| Source | [`src/gpu_assembly.py`](../src/gpu_assembly.py), CuPy |
| Builds | the linear-elasticity stiffness matrix and the self-weight load vectors for quadratic tetrahedra |
| Numbering | same degree-of-freedom numbering as scikit-fem's `asm(linear_elasticity(lam, mu), Basis(mesh, ElementVector(ElementTetP2())))` |
| Unchanged | the rest of the scikit-fem workflow: boundary conditions, surface loads, stress recovery |

## Why

| Assembly with scikit-fem on 40 CPU cores | |
|---|---|
| One matrix | 324–351 s |
| Memory traffic | stopped rising beyond 20 processes ([memory-bandwidth.md](memory-bandwidth.md)) |

## Method

```mermaid
flowchart TD
    A["batch of 40,000 elements"] --> B["Step 1: Jacobian, inverse, determinant"]
    B --> C["Step 2: shape-function gradients G"]
    C --> D["Step 3: S, one matrix product"]
    D --> E["Step 4: element matrices K"]
    E --> F["Step 5: coordinate triplets to CSR"]
    F --> G["Step 6: pairwise merge of batches"]
```

For each batch of 40,000 elements, on the GPU:

| Step | What | Detail |
|---|---|---|
| 1 | Jacobian `J`, its inverse and determinant per element | the elements have straight edges, so `J` is constant per element |
| 2 | Gradients of the 10 scalar shape functions | at the 4 points of a quadrature rule that is exact for degree 2: `G[e, q, a, c] = Σ_k dφ_a/dξ_k · J⁻¹[k, c]` |
| 3 | `S[a,c,b,d] = Σ_q w \|det J\| ∂φ_a/∂x_c · ∂φ_b/∂x_d` | one matrix product per batch |
| 4 | Element matrix for basis function (a, c) = scalar function a in direction c | `K[(a,c),(b,d)] = λ S[a,c,b,d] + μ S[a,d,b,c] + μ δ_cd Σ_k S[a,k,b,k]` |
| 5 | The 30 × 30 entries per element are written as coordinate triplets | converted to CSR by CuPy, which sums duplicates |
| 6 | Batch matrices are added pairwise, similar sizes first | to keep peak memory down |

- The mapping from (scalar function, direction) to scikit-fem's local index is probed from the element at start-up (`local_layout`).
- It is asserted, not hard-coded.

```python
G = cp.einsum("akq,ekc->eqac", dref, iJ).reshape(E, 4, 30)
S = (cp.matmul(G.transpose(0, 2, 1), G) * (det * WQ)[:, None, None]).reshape(E, 10, 3, 10, 3)
tr = cp.einsum("eakbk->eab", S)
Ke = lam * S + mu * S.transpose(0, 1, 4, 3, 2) + mu * tr[:, :, None, :, None] * eye[None, None, :, None, :]
Kc = csp.coo_matrix((Ke.ravel(), (rows, cols)), shape=(N, N)).tocsr()
```

## Measurements

![Stiffness-matrix assembly time per machine](images/solver_benchmark.png)

| Matrix assembly | Lid, 3.4 million unknowns | Base, 2.7 million unknowns | Peak GPU memory (lid / base) |
|---|---|---|---|
| 40 CPU cores (2 × Xeon Gold 6230) | 351 s | 324 s | – |
| 24 CPU cores (Threadripper PRO 5965WX) | 243 s | 161 s | – |
| 56 CPU cores (Arm Neoverse-N1, 64-core machine) | 134 s | 99 s | – |
| Apple M4 (10-core GPU, MLX, float32) | 25.4–26.2 s | 16.0–16.5 s | 23.5 / 19.7 GiB |
| 1 × RTX A3000 (12 GB laptop GPU) | 9.4 s | 6.4 s | 10.2 / 7.3 GiB |
| 1 × Tesla T4 | 8.8 s | 6.1 s | 13.8 / 6.9 GiB |
| GB10 (Arm, 128 GB unified memory) | 7.6–8.0 s | 5.7–5.9 s | n/a (unified); CuPy pool 6.8–7.2 / 5.7 GiB |
| RTX 3080 20 GB (memory-modified) | 5.1–5.3 s | 3.5–3.6 s | 11.0–11.6 / 6.9–7.5 GiB |
| A40 | 5.1–5.2 s | 3.7–4.2 s | 9.9–12.5 / 7.0–7.1 GiB |
| RTX 5060 Ti 16 GB | 3.8–3.9 s | 2.8 s | 9.8–13.5 / 7.0–7.4 GiB |
| RTX 3090 | 3.8 s | 2.6–2.7 s | 9.7–11.1 / 6.8–7.1 GiB |
| RTX 4070 Ti SUPER | 2.8–2.9 s | 2.0–2.1 s | 11.0–13.1 / 7.0–7.1 GiB |
| RTX PRO 4000 Blackwell | 2.8 s | 2.1 s | 9.7–13.9 / 7.1–8.1 GiB |
| RTX 4080 | 2.7 s | 2.0 s | 8.6–9.9 / 6.9–7.1 GiB |
| CMP 170HX (40 GB reported) | 2.5 s | 1.9–2.0 s | 8.1–9.9 / 6.9–7.9 GiB |
| RTX 4090 | 2.1–2.3 s | 1.6–1.7 s | 9.0–9.9 / 6.9–9.1 GiB |
| A100 PCIe 40 GB | 1.9 s | 1.5 s | 8.0–10.2 / 7.1–9.1 GiB |
| RTX 5090 | 1.5–2.2 s | 1.1–1.4 s | 7.7–14.1 / 6.4–7.1 GiB |
| RTX 5080 | 1.8–1.9 s | 1.3 s | 8.4–13.1 / 6.9–7.5 GiB |
| H100 PCIe 80 GB | 1.5 s | 1.1–1.3 s | 7.4–10.0 / 7.2–7.8 GiB |
| RTX PRO 6000 Blackwell Workstation | 1.2 s | 0.9 s | 7.7–8.8 / 7.4 GiB |
| GB300 (Arm) | 0.9 s | 0.7 s | 9.7–13.1 / 6.6–6.7 GiB |

**Speed-up of the RTX 4090 over the 5965WX**

| Mesh | 5965WX | RTX 4090 | Faster by |
|---|---|---|---|
| Final lid | 243 s | 2.2 s | about 110 times |
| Base | 161 s | 1.7 s | about 95 times |

**How the times were taken**

| Rows | How measured |
|---|---|
| CPU rows | [`src/cpu_assembly.py`](../src/cpu_assembly.py), one process per physical core; includes loading the mesh, which is single-threaded |
| 5965WX (24 cores, one socket) | final meshes: lid 712,564 elements, base 520,697 elements |
| Xeon | an earlier mesh of the same shapes; its lid had 713,281 elements |
| Neoverse-N1, RTX A3000, Tesla T4 | 2026-11-27, same two meshes as the 5965WX and RTX 4090 rows (lid 712,564 elements, base 520,697 elements) |
| Neoverse-N1 | used 56 of the machine's 64 cores; peaked at 44 GB of memory |
| RTX 4090 | rerun on 2026-11-27 |
| RTX 5090, RTX 3090 | 2026-11-28, as were 13 more GPUs ([section below](#gpus-added-on-2026-11-28-13-cards)) |
| RTX 5090 | combines two machines, three runs per mesh on each |
| GPU rows | the assembly itself; copying the matrix back to host memory is listed apart |

**Peak GPU memory column**

- What nvidia-smi reported for the process: CUDA context and CuPy's cached memory pool included.
- The pool alone peaked at 5.5–7.9 GiB.
- It varies by 1–2 GiB between runs (up to 6 GiB on the RTX 5090).

**First lid run** (on each card it included compiling the CuPy kernels; left out of the times, included in the memory columns)

| Card | First lid run (compile) |
|---|---|
| RTX 5090, first machine | 10.0 s |
| RTX 5090, second machine | 6.2 s |
| RTX 3090 | 10.2 s |

**Copy back to host memory** (not part of the GPU times)

| Card | Copy back |
|---|---|
| RTX 5090, first machine | 4.6–21 s |
| RTX 5090, second machine | 4.6–7.3 s |
| RTX 3090 | 0.4–0.6 s |
| RTX 4090 | 0.3–0.6 s |
| RTX A3000 | 0.3–0.6 s |
| Tesla T4 | 1.3–1.7 s |

- The CuPy memory pool peaked at 5.7–7.8 GiB.

| Full load cases with assembly on the GPU | |
|---|---|
| One load case, two at once on the card | 129–262 s |
| All 12 cases | 1081 s |

From the solver logs of the final runs ([`data/solver_logs/`](data/solver_logs/)):

```
GPU assembly: 712564 tets, 3351420 dofs, nnz 263530746; 2.2s on GPU + 0.5s copy back; GPU memory pool 7.1 GiB
GPU assembly: 520697 tets, 2652351 dofs, nnz 199503261; 1.7s on GPU + 0.3s copy back; GPU memory pool 5.7 GiB
```

<details><summary>Raw output: Neoverse-N1, RTX A3000, Tesla T4</summary>

Assembly lines of the added machines:

```
assembled (3351420, 3351420) nnz 263355079 on 56 processes in 134s          (Neoverse-N1, lid)
assembled (2652351, 2652351) nnz 198950215 on 56 processes in 99s           (Neoverse-N1, base)
GPU assembly: 712564 tets, 3351420 dofs, nnz 263530746; 9.4s on GPU + 0.4s copy back; GPU memory pool 6.8 GiB     (RTX A3000)
GPU assembly: 520697 tets, 2652351 dofs, nnz 199503261; 6.4s on GPU + 0.3s copy back; GPU memory pool 5.7 GiB     (RTX A3000)
GPU assembly: 712564 tets, 3351420 dofs, nnz 263530746; 8.8s on GPU + 1.7s copy back; GPU memory pool 7.2 GiB     (Tesla T4)
GPU assembly: 520697 tets, 2652351 dofs, nnz 199503261; 6.1s on GPU + 1.3s copy back; GPU memory pool 5.7 GiB     (Tesla T4)
```

</details>

**5965WX memory rerun, 2026-11-27**

- The base took 246 s in this run against 161 s before.
- The cause was not looked into; the table keeps the earlier times.

<details><summary>Raw output: 5965WX memory rerun, 2026-11-27</summary>

```
lid: assembled (3351420, 3351420) nnz 263293869 on 24 processes in 243s | peak system RAM increase 31.3 GiB
base: assembled (2652351, 2652351) nnz 198569051 on 24 processes in 246s | peak system RAM increase 19.1 GiB
```

</details>

<details><summary>Raw output: RTX 5090, first machine (2026-11-28)</summary>

Three runs per mesh; the first lid run includes compiling the CuPy kernels.

```
GPU assembly: 712564 tets, 3351420 dofs, nnz 263530746; 10.0s on GPU + 17.2s copy back; GPU memory pool 7.2 GiB   | peak VRAM 9.6 GiB  | RAM 11.7 GiB
GPU assembly: 520697 tets, 2652351 dofs, nnz 199503261; 1.4s on GPU + 10.1s copy back; GPU memory pool 5.7 GiB    | peak VRAM 6.4 GiB  | RAM 8.6 GiB
GPU assembly: 712564 tets, 3351420 dofs, nnz 263530746; 2.2s on GPU + 17.8s copy back; GPU memory pool 7.1 GiB    | peak VRAM 7.7 GiB  | RAM 11.4 GiB
GPU assembly: 520697 tets, 2652351 dofs, nnz 199503261; 1.2s on GPU + 4.6s copy back; GPU memory pool 5.7 GiB     | peak VRAM 7.1 GiB  | RAM 8.6 GiB
GPU assembly: 712564 tets, 3351420 dofs, nnz 263530746; 1.9s on GPU + 21.3s copy back; GPU memory pool 7.1 GiB    | peak VRAM 14.1 GiB | RAM 10.9 GiB
GPU assembly: 520697 tets, 2652351 dofs, nnz 199503261; 1.2s on GPU + 6.0s copy back; GPU memory pool 6.1 GiB     | peak VRAM 6.7 GiB  | RAM 8.6 GiB
```

</details>

<details><summary>Raw output: RTX 5090, second machine (2026-11-28)</summary>

Three runs per mesh; the first lid run includes compiling the CuPy kernels.

```
GPU assembly: 712564 tets, 3351420 dofs, nnz 263530746; 6.2s on GPU + 7.3s copy back; GPU memory pool 7.2 GiB
NVIDIA GeForce RTX 5090 | lid.msh | peak VRAM 11.5 GiB (card had 2 MiB in use before) | peak system RAM of the process 11.6 GiB
GPU assembly: 520697 tets, 2652351 dofs, nnz 199503261; 1.1s on GPU + 4.9s copy back; GPU memory pool 5.7 GiB
NVIDIA GeForce RTX 5090 | base.msh | peak VRAM 6.4 GiB (card had 2 MiB in use before) | peak system RAM of the process 8.5 GiB
GPU assembly: 712564 tets, 3351420 dofs, nnz 263530746; 1.5s on GPU + 7.2s copy back; GPU memory pool 7.2 GiB
NVIDIA GeForce RTX 5090 | lid.msh | peak VRAM 8.5 GiB (card had 2 MiB in use before) | peak system RAM of the process 11.3 GiB
GPU assembly: 520697 tets, 2652351 dofs, nnz 199503261; 1.1s on GPU + 4.6s copy back; GPU memory pool 5.7 GiB
NVIDIA GeForce RTX 5090 | base.msh | peak VRAM 6.4 GiB (card had 2 MiB in use before) | peak system RAM of the process 8.5 GiB
GPU assembly: 712564 tets, 3351420 dofs, nnz 263530746; 1.5s on GPU + 7.3s copy back; GPU memory pool 7.9 GiB
NVIDIA GeForce RTX 5090 | lid.msh | peak VRAM 10.2 GiB (card had 2 MiB in use before) | peak system RAM of the process 11.3 GiB
GPU assembly: 520697 tets, 2652351 dofs, nnz 199503261; 1.1s on GPU + 4.8s copy back; GPU memory pool 5.7 GiB
NVIDIA GeForce RTX 5090 | base.msh | peak VRAM 6.4 GiB (card had 2 MiB in use before) | peak system RAM of the process 8.5 GiB
```

</details>

<details><summary>Raw output: RTX 3090 (2026-11-28)</summary>

Three runs per mesh; the first lid run includes compiling the CuPy kernels.

```
GPU assembly: 712564 tets, 3351420 dofs, nnz 263530746; 10.2s on GPU + 0.6s copy back; GPU memory pool 7.4 GiB
NVIDIA GeForce RTX 3090 | lid.msh | peak VRAM 11.1 GiB (card had 9 MiB in use before) | peak system RAM of the process 11.6 GiB
GPU assembly: 520697 tets, 2652351 dofs, nnz 199503261; 2.7s on GPU + 0.4s copy back; GPU memory pool 5.7 GiB
NVIDIA GeForce RTX 3090 | base.msh | peak VRAM 6.8 GiB (card had 9 MiB in use before) | peak system RAM of the process 8.5 GiB
GPU assembly: 712564 tets, 3351420 dofs, nnz 263530746; 3.8s on GPU + 0.5s copy back; GPU memory pool 6.8 GiB
NVIDIA GeForce RTX 3090 | lid.msh | peak VRAM 9.8 GiB (card had 9 MiB in use before) | peak system RAM of the process 11.3 GiB
GPU assembly: 520697 tets, 2652351 dofs, nnz 199503261; 2.6s on GPU + 0.4s copy back; GPU memory pool 5.7 GiB
NVIDIA GeForce RTX 3090 | base.msh | peak VRAM 7.1 GiB (card had 9 MiB in use before) | peak system RAM of the process 8.5 GiB
GPU assembly: 712564 tets, 3351420 dofs, nnz 263530746; 3.8s on GPU + 0.5s copy back; GPU memory pool 7.0 GiB
NVIDIA GeForce RTX 3090 | lid.msh | peak VRAM 9.7 GiB (card had 9 MiB in use before) | peak system RAM of the process 11.3 GiB
GPU assembly: 520697 tets, 2652351 dofs, nnz 199503261; 2.7s on GPU + 0.4s copy back; GPU memory pool 5.7 GiB
NVIDIA GeForce RTX 3090 | base.msh | peak VRAM 6.8 GiB (card had 9 MiB in use before) | peak system RAM of the process 8.5 GiB
```

</details>

### GPUs added on 2026-11-28 (13 cards)

| Run conditions | |
|---|---|
| Date | 2026-11-28, one GPU each |
| Meshes | the same two meshes, MD5 checked on every machine |
| Software | same script and package versions as the RTX 3090 and RTX 5090 rows: CUDA 13.0.1 runtime image, Python 3.12, CuPy 14.2.0 |
| Runs | three per mesh |
| First lid run | compiles the CuPy kernels; left out of the times, included in the memory columns |

| Card | Reported by nvidia-smi | CPU architecture | PCIe link during the run | First lid run (compile) | Copy back (lid / base) |
|---|---|---|---|---|---|
| GB300 | NVIDIA GB300, 256703 MiB, driver 595.99.02 | aarch64 | gen 6 x16 | 10.3 s | 0.1 / 0.1 s |
| RTX PRO 6000 Blackwell Workstation | NVIDIA RTX PRO 6000 Blackwell Workstation Edition, 97887 MiB, driver 595.58.03 | x86_64 | gen 1 x8 | 5.6 s | 0.3 / 0.3 s |
| H100 PCIe 80 GB | NVIDIA H100 PCIe, 81559 MiB, driver 620.70.06 | x86_64 | gen 4 x16 | 9.0 s | 0.3–0.4 / 0.6 s |
| RTX 5080 | NVIDIA GeForce RTX 5080, 16303 MiB, driver 595.104.02 | x86_64 | gen 1 x8 | 6.1 s | 1.8–12.0 / 0.4–2.6 s |
| A100 PCIe 40 GB | NVIDIA A100-PCIE-40GB, 40960 MiB, driver 595.91.07 | x86_64 | gen 4 x16 | 9.2 s | 0.6–4.7 / 0.4 s |
| CMP 170HX | NVIDIA CMP 170HX, 40960 MiB, driver 610.57.04 | x86_64 | gen 2 x4 | 16.3 s | 1.9 / 1.5 s |
| RTX 4080 | NVIDIA GeForce RTX 4080, 16376 MiB, driver 580.178.04 | x86_64 | gen 1 x8 | 12.3 s | 0.7–0.8 / 0.6 s |
| RTX PRO 4000 Blackwell | NVIDIA RTX PRO 4000 Blackwell, 24467 MiB, driver 615.71.09 | x86_64 | gen 1 x16 | 16.0 s | 0.5 / 0.4 s |
| RTX 4070 Ti SUPER | NVIDIA GeForce RTX 4070 Ti SUPER, 16376 MiB, driver 580.178.04 | x86_64 | gen 1 x16 | 9.5 s | 0.6–0.7 / 0.5 s |
| RTX 5060 Ti 16 GB | NVIDIA GeForce RTX 5060 Ti, 16311 MiB, driver 595.112.07 | x86_64 | gen 4 x8 | 13.3 s | 0.6 / 0.5 s |
| A40 | NVIDIA A40, 46068 MiB, driver 595.91.07 | x86_64 | gen 3 x16 | 14.2 s | 1.3–1.6 / 1.0 s |
| RTX 3080 20 GB | NVIDIA GeForce RTX 3080, 20480 MiB, driver 620.70.06 | x86_64 | gen 1 x8 | 20.9 s | 19.0–24.3 / 2.1–3.0 s |
| GB10 | NVIDIA GB10, memory [N/A] (unified), driver 580.178.04 | aarch64 | gen 1 x1 (GPU on the same chip as the CPU) | 11.8 s | 0.2–0.8 / 0.2 s |

![Copy back to host memory per GPU, lid and base](images/copy_back_time.png)

| Card | Note |
|---|---|
| GB10, GB300 | Arm machines (aarch64); all pinned packages install there from wheels |
| GB10 | its GPU shares 128 GB with its CPU; nvidia-smi gives no per-GPU memory figure, so its memory column shows CuPy's pool instead |
| CMP 170HX | the card reported 40 GB; its PCIe link was 2.0 x4 |
| RTX 3080 20 GB | a memory-modified card; copy back took 19–24 s on the lid, the slowest of all machines |
| RTX 4070 Ti SUPER | "RTX 4070 16 GB" was asked for; the plain RTX 4070 has 12 GB, so the 16 GB card of the family was measured |
| A100, H100 | the PCIe versions were measured |

- Copy back varies between machines (RTX 5080: 0.4–12 s), as for the two RTX 5090 machines; it is reported apart from the assembly time.
- The PCIe link generation is what nvidia-smi showed when the run started; idle cards drop to a lower generation.

<details><summary>Raw output, three rounds per card (lid, base)</summary>

```
# GB300
GPU assembly: 712564 tets, 3351420 dofs, nnz 263530746; 10.3s on GPU + 0.1s copy back; GPU memory pool 7.1 GiB
NVIDIA GB300 | lid.msh | peak VRAM 9.7 GiB (card had 0 MiB in use before) | peak system RAM of the process 11.8 GiB
GPU assembly: 520697 tets, 2652351 dofs, nnz 199503261; 0.7s on GPU + 0.1s copy back; GPU memory pool 5.7 GiB
NVIDIA GB300 | base.msh | peak VRAM 6.6 GiB (card had 6 MiB in use before) | peak system RAM of the process 8.6 GiB
GPU assembly: 712564 tets, 3351420 dofs, nnz 263530746; 0.9s on GPU + 0.1s copy back; GPU memory pool 7.4 GiB
NVIDIA GB300 | lid.msh | peak VRAM 13.1 GiB (card had 20 MiB in use before) | peak system RAM of the process 11.4 GiB
GPU assembly: 520697 tets, 2652351 dofs, nnz 199503261; 0.7s on GPU + 0.1s copy back; GPU memory pool 5.7 GiB
NVIDIA GB300 | base.msh | peak VRAM 6.6 GiB (card had 38 MiB in use before) | peak system RAM of the process 8.6 GiB
GPU assembly: 712564 tets, 3351420 dofs, nnz 263530746; 0.9s on GPU + 0.1s copy back; GPU memory pool 7.1 GiB
NVIDIA GB300 | lid.msh | peak VRAM 9.7 GiB (card had 45 MiB in use before) | peak system RAM of the process 11.4 GiB
GPU assembly: 520697 tets, 2652351 dofs, nnz 199503261; 0.7s on GPU + 0.1s copy back; GPU memory pool 5.9 GiB
NVIDIA GB300 | base.msh | peak VRAM 6.7 GiB (card had 57 MiB in use before) | peak system RAM of the process 8.7 GiB
# RTX PRO 6000 Blackwell Workstation
GPU assembly: 712564 tets, 3351420 dofs, nnz 263530746; 5.6s on GPU + 0.3s copy back; GPU memory pool 6.8 GiB
NVIDIA RTX PRO 6000 Blackwell Workstation Edition | lid.msh | peak VRAM 8.8 GiB (card had 2 MiB in use before) | peak system RAM of the process 11.6 GiB
GPU assembly: 520697 tets, 2652351 dofs, nnz 199503261; 0.9s on GPU + 0.3s copy back; GPU memory pool 5.7 GiB
NVIDIA RTX PRO 6000 Blackwell Workstation Edition | base.msh | peak VRAM 7.4 GiB (card had 2 MiB in use before) | peak system RAM of the process 8.5 GiB
GPU assembly: 712564 tets, 3351420 dofs, nnz 263530746; 1.2s on GPU + 0.3s copy back; GPU memory pool 7.1 GiB
NVIDIA RTX PRO 6000 Blackwell Workstation Edition | lid.msh | peak VRAM 7.7 GiB (card had 2 MiB in use before) | peak system RAM of the process 11.3 GiB
GPU assembly: 520697 tets, 2652351 dofs, nnz 199503261; 0.9s on GPU + 0.3s copy back; GPU memory pool 5.7 GiB
NVIDIA RTX PRO 6000 Blackwell Workstation Edition | base.msh | peak VRAM 7.4 GiB (card had 2 MiB in use before) | peak system RAM of the process 8.5 GiB
GPU assembly: 712564 tets, 3351420 dofs, nnz 263530746; 1.2s on GPU + 0.3s copy back; GPU memory pool 7.1 GiB
NVIDIA RTX PRO 6000 Blackwell Workstation Edition | lid.msh | peak VRAM 7.7 GiB (card had 2 MiB in use before) | peak system RAM of the process 11.3 GiB
GPU assembly: 520697 tets, 2652351 dofs, nnz 199503261; 0.9s on GPU + 0.3s copy back; GPU memory pool 5.6 GiB
NVIDIA RTX PRO 6000 Blackwell Workstation Edition | base.msh | peak VRAM 7.4 GiB (card had 2 MiB in use before) | peak system RAM of the process 8.5 GiB
# H100 PCIe 80 GB
GPU assembly: 712564 tets, 3351420 dofs, nnz 263530746; 9.0s on GPU + 0.3s copy back; GPU memory pool 7.5 GiB
NVIDIA H100 PCIe | lid.msh | peak VRAM 9.6 GiB (card had 0 MiB in use before) | peak system RAM of the process 11.6 GiB
GPU assembly: 520697 tets, 2652351 dofs, nnz 199503261; 1.3s on GPU + 0.6s copy back; GPU memory pool 5.5 GiB
NVIDIA H100 PCIe | base.msh | peak VRAM 7.8 GiB (card had 0 MiB in use before) | peak system RAM of the process 8.5 GiB
GPU assembly: 712564 tets, 3351420 dofs, nnz 263530746; 1.5s on GPU + 0.3s copy back; GPU memory pool 6.8 GiB
NVIDIA H100 PCIe | lid.msh | peak VRAM 7.4 GiB (card had 0 MiB in use before) | peak system RAM of the process 11.3 GiB
GPU assembly: 520697 tets, 2652351 dofs, nnz 199503261; 1.2s on GPU + 0.6s copy back; GPU memory pool 5.7 GiB
NVIDIA H100 PCIe | base.msh | peak VRAM 7.2 GiB (card had 0 MiB in use before) | peak system RAM of the process 8.5 GiB
GPU assembly: 712564 tets, 3351420 dofs, nnz 263530746; 1.5s on GPU + 0.4s copy back; GPU memory pool 7.4 GiB
NVIDIA H100 PCIe | lid.msh | peak VRAM 10.0 GiB (card had 0 MiB in use before) | peak system RAM of the process 11.3 GiB
GPU assembly: 520697 tets, 2652351 dofs, nnz 199503261; 1.1s on GPU + 0.6s copy back; GPU memory pool 5.7 GiB
NVIDIA H100 PCIe | base.msh | peak VRAM 7.2 GiB (card had 0 MiB in use before) | peak system RAM of the process 8.6 GiB
# RTX 5080
GPU assembly: 712564 tets, 3351420 dofs, nnz 263530746; 6.1s on GPU + 1.8s copy back; GPU memory pool 7.8 GiB
NVIDIA GeForce RTX 5080 | lid.msh | peak VRAM 8.4 GiB (card had 2 MiB in use before) | peak system RAM of the process 11.7 GiB
GPU assembly: 520697 tets, 2652351 dofs, nnz 199503261; 1.3s on GPU + 2.6s copy back; GPU memory pool 5.6 GiB
NVIDIA GeForce RTX 5080 | base.msh | peak VRAM 7.0 GiB (card had 2 MiB in use before) | peak system RAM of the process 8.6 GiB
GPU assembly: 712564 tets, 3351420 dofs, nnz 263530746; 1.9s on GPU + 12.0s copy back; GPU memory pool 7.0 GiB
NVIDIA GeForce RTX 5080 | lid.msh | peak VRAM 13.1 GiB (card had 2 MiB in use before) | peak system RAM of the process 11.4 GiB
GPU assembly: 520697 tets, 2652351 dofs, nnz 199503261; 1.3s on GPU + 0.4s copy back; GPU memory pool 5.7 GiB
NVIDIA GeForce RTX 5080 | base.msh | peak VRAM 7.5 GiB (card had 2 MiB in use before) | peak system RAM of the process 8.6 GiB
GPU assembly: 712564 tets, 3351420 dofs, nnz 263530746; 1.8s on GPU + 6.0s copy back; GPU memory pool 7.7 GiB
NVIDIA GeForce RTX 5080 | lid.msh | peak VRAM 10.0 GiB (card had 2 MiB in use before) | peak system RAM of the process 11.4 GiB
GPU assembly: 520697 tets, 2652351 dofs, nnz 199503261; 1.3s on GPU + 0.4s copy back; GPU memory pool 5.7 GiB
NVIDIA GeForce RTX 5080 | base.msh | peak VRAM 6.9 GiB (card had 2 MiB in use before) | peak system RAM of the process 8.6 GiB
# A100 PCIe 40 GB
GPU assembly: 712564 tets, 3351420 dofs, nnz 263530746; 9.2s on GPU + 4.7s copy back; GPU memory pool 7.4 GiB
NVIDIA A100-PCIE-40GB | lid.msh | peak VRAM 8.0 GiB (card had 0 MiB in use before) | peak system RAM of the process 11.5 GiB
GPU assembly: 520697 tets, 2652351 dofs, nnz 199503261; 1.5s on GPU + 0.4s copy back; GPU memory pool 5.3 GiB
NVIDIA A100-PCIE-40GB | base.msh | peak VRAM 9.1 GiB (card had 0 MiB in use before) | peak system RAM of the process 8.4 GiB
GPU assembly: 712564 tets, 3351420 dofs, nnz 263530746; 1.9s on GPU + 0.6s copy back; GPU memory pool 7.9 GiB
NVIDIA A100-PCIE-40GB | lid.msh | peak VRAM 10.2 GiB (card had 0 MiB in use before) | peak system RAM of the process 11.2 GiB
GPU assembly: 520697 tets, 2652351 dofs, nnz 199503261; 1.5s on GPU + 0.4s copy back; GPU memory pool 5.6 GiB
NVIDIA A100-PCIE-40GB | base.msh | peak VRAM 7.5 GiB (card had 0 MiB in use before) | peak system RAM of the process 8.4 GiB
GPU assembly: 712564 tets, 3351420 dofs, nnz 263530746; 1.9s on GPU + 0.6s copy back; GPU memory pool 7.1 GiB
NVIDIA A100-PCIE-40GB | lid.msh | peak VRAM 10.0 GiB (card had 0 MiB in use before) | peak system RAM of the process 11.2 GiB
GPU assembly: 520697 tets, 2652351 dofs, nnz 199503261; 1.5s on GPU + 0.4s copy back; GPU memory pool 5.7 GiB
NVIDIA A100-PCIE-40GB | base.msh | peak VRAM 7.1 GiB (card had 0 MiB in use before) | peak system RAM of the process 8.4 GiB
# CMP 170HX
GPU assembly: 712564 tets, 3351420 dofs, nnz 263530746; 16.3s on GPU + 1.9s copy back; GPU memory pool 7.8 GiB
NVIDIA CMP 170HX | lid.msh | peak VRAM 8.1 GiB (card had 14 MiB in use before) | peak system RAM of the process 11.6 GiB
GPU assembly: 520697 tets, 2652351 dofs, nnz 199503261; 2.0s on GPU + 1.5s copy back; GPU memory pool 5.5 GiB
NVIDIA CMP 170HX | base.msh | peak VRAM 7.9 GiB (card had 14 MiB in use before) | peak system RAM of the process 8.5 GiB
GPU assembly: 712564 tets, 3351420 dofs, nnz 263530746; 2.5s on GPU + 1.9s copy back; GPU memory pool 7.2 GiB
NVIDIA CMP 170HX | lid.msh | peak VRAM 9.9 GiB (card had 14 MiB in use before) | peak system RAM of the process 11.3 GiB
GPU assembly: 520697 tets, 2652351 dofs, nnz 199503261; 1.9s on GPU + 1.5s copy back; GPU memory pool 5.3 GiB
NVIDIA CMP 170HX | base.msh | peak VRAM 6.9 GiB (card had 14 MiB in use before) | peak system RAM of the process 8.5 GiB
GPU assembly: 712564 tets, 3351420 dofs, nnz 263530746; 2.5s on GPU + 1.9s copy back; GPU memory pool 6.8 GiB
NVIDIA CMP 170HX | lid.msh | peak VRAM 9.8 GiB (card had 14 MiB in use before) | peak system RAM of the process 11.3 GiB
GPU assembly: 520697 tets, 2652351 dofs, nnz 199503261; 1.9s on GPU + 1.5s copy back; GPU memory pool 5.7 GiB
NVIDIA CMP 170HX | base.msh | peak VRAM 7.1 GiB (card had 14 MiB in use before) | peak system RAM of the process 8.5 GiB
# RTX 4080
GPU assembly: 712564 tets, 3351420 dofs, nnz 263530746; 12.3s on GPU + 0.7s copy back; GPU memory pool 6.8 GiB
NVIDIA GeForce RTX 4080 | lid.msh | peak VRAM 9.8 GiB (card had 1 MiB in use before) | peak system RAM of the process 11.5 GiB
GPU assembly: 520697 tets, 2652351 dofs, nnz 199503261; 2.0s on GPU + 0.6s copy back; GPU memory pool 5.9 GiB
NVIDIA GeForce RTX 4080 | base.msh | peak VRAM 7.1 GiB (card had 1 MiB in use before) | peak system RAM of the process 8.4 GiB
GPU assembly: 712564 tets, 3351420 dofs, nnz 263530746; 2.7s on GPU + 0.8s copy back; GPU memory pool 7.4 GiB
NVIDIA GeForce RTX 4080 | lid.msh | peak VRAM 9.9 GiB (card had 1 MiB in use before) | peak system RAM of the process 11.2 GiB
GPU assembly: 520697 tets, 2652351 dofs, nnz 199503261; 2.0s on GPU + 0.6s copy back; GPU memory pool 5.9 GiB
NVIDIA GeForce RTX 4080 | base.msh | peak VRAM 6.9 GiB (card had 1 MiB in use before) | peak system RAM of the process 8.4 GiB
GPU assembly: 712564 tets, 3351420 dofs, nnz 263530746; 2.7s on GPU + 0.7s copy back; GPU memory pool 7.2 GiB
NVIDIA GeForce RTX 4080 | lid.msh | peak VRAM 8.6 GiB (card had 1 MiB in use before) | peak system RAM of the process 11.2 GiB
GPU assembly: 520697 tets, 2652351 dofs, nnz 199503261; 2.0s on GPU + 0.6s copy back; GPU memory pool 5.6 GiB
NVIDIA GeForce RTX 4080 | base.msh | peak VRAM 6.9 GiB (card had 1 MiB in use before) | peak system RAM of the process 8.4 GiB
# RTX PRO 4000 Blackwell
GPU assembly: 712564 tets, 3351420 dofs, nnz 263530746; 16.0s on GPU + 0.5s copy back; GPU memory pool 7.2 GiB
NVIDIA RTX PRO 4000 Blackwell | lid.msh | peak VRAM 9.9 GiB (card had 1 MiB in use before) | peak system RAM of the process 11.7 GiB
GPU assembly: 520697 tets, 2652351 dofs, nnz 199503261; 2.1s on GPU + 0.4s copy back; GPU memory pool 5.7 GiB
NVIDIA RTX PRO 4000 Blackwell | base.msh | peak VRAM 8.1 GiB (card had 1 MiB in use before) | peak system RAM of the process 8.6 GiB
GPU assembly: 712564 tets, 3351420 dofs, nnz 263530746; 2.8s on GPU + 0.5s copy back; GPU memory pool 7.1 GiB
NVIDIA RTX PRO 4000 Blackwell | lid.msh | peak VRAM 9.7 GiB (card had 1 MiB in use before) | peak system RAM of the process 11.4 GiB
GPU assembly: 520697 tets, 2652351 dofs, nnz 199503261; 2.1s on GPU + 0.4s copy back; GPU memory pool 5.3 GiB
NVIDIA RTX PRO 4000 Blackwell | base.msh | peak VRAM 7.1 GiB (card had 1 MiB in use before) | peak system RAM of the process 8.6 GiB
GPU assembly: 712564 tets, 3351420 dofs, nnz 263530746; 2.8s on GPU + 0.5s copy back; GPU memory pool 7.1 GiB
NVIDIA RTX PRO 4000 Blackwell | lid.msh | peak VRAM 13.9 GiB (card had 1 MiB in use before) | peak system RAM of the process 11.4 GiB
GPU assembly: 520697 tets, 2652351 dofs, nnz 199503261; 2.1s on GPU + 0.4s copy back; GPU memory pool 5.6 GiB
NVIDIA RTX PRO 4000 Blackwell | base.msh | peak VRAM 7.1 GiB (card had 1 MiB in use before) | peak system RAM of the process 8.6 GiB
# RTX 4070 Ti SUPER
GPU assembly: 712564 tets, 3351420 dofs, nnz 263530746; 9.5s on GPU + 0.7s copy back; GPU memory pool 7.2 GiB
NVIDIA GeForce RTX 4070 Ti SUPER | lid.msh | peak VRAM 13.1 GiB (card had 667 MiB in use before) | peak system RAM of the process 11.5 GiB
GPU assembly: 520697 tets, 2652351 dofs, nnz 199503261; 2.0s on GPU + 0.5s copy back; GPU memory pool 5.8 GiB
NVIDIA GeForce RTX 4070 Ti SUPER | base.msh | peak VRAM 7.1 GiB (card had 667 MiB in use before) | peak system RAM of the process 8.4 GiB
GPU assembly: 712564 tets, 3351420 dofs, nnz 263530746; 2.9s on GPU + 0.6s copy back; GPU memory pool 7.1 GiB
NVIDIA GeForce RTX 4070 Ti SUPER | lid.msh | peak VRAM 11.0 GiB (card had 667 MiB in use before) | peak system RAM of the process 11.2 GiB
GPU assembly: 520697 tets, 2652351 dofs, nnz 199503261; 2.1s on GPU + 0.5s copy back; GPU memory pool 5.7 GiB
NVIDIA GeForce RTX 4070 Ti SUPER | base.msh | peak VRAM 7.0 GiB (card had 667 MiB in use before) | peak system RAM of the process 8.4 GiB
GPU assembly: 712564 tets, 3351420 dofs, nnz 263530746; 2.8s on GPU + 0.6s copy back; GPU memory pool 7.1 GiB
NVIDIA GeForce RTX 4070 Ti SUPER | lid.msh | peak VRAM 12.9 GiB (card had 667 MiB in use before) | peak system RAM of the process 11.2 GiB
GPU assembly: 520697 tets, 2652351 dofs, nnz 199503261; 2.1s on GPU + 0.5s copy back; GPU memory pool 5.7 GiB
NVIDIA GeForce RTX 4070 Ti SUPER | base.msh | peak VRAM 7.0 GiB (card had 667 MiB in use before) | peak system RAM of the process 8.4 GiB
# RTX 5060 Ti 16 GB
GPU assembly: 712564 tets, 3351420 dofs, nnz 263530746; 13.3s on GPU + 0.6s copy back; GPU memory pool 7.2 GiB
NVIDIA GeForce RTX 5060 Ti | lid.msh | peak VRAM 9.8 GiB (card had 2 MiB in use before) | peak system RAM of the process 11.7 GiB
GPU assembly: 520697 tets, 2652351 dofs, nnz 199503261; 2.8s on GPU + 0.5s copy back; GPU memory pool 5.7 GiB
NVIDIA GeForce RTX 5060 Ti | base.msh | peak VRAM 7.4 GiB (card had 2 MiB in use before) | peak system RAM of the process 8.6 GiB
GPU assembly: 712564 tets, 3351420 dofs, nnz 263530746; 3.9s on GPU + 0.6s copy back; GPU memory pool 7.1 GiB
NVIDIA GeForce RTX 5060 Ti | lid.msh | peak VRAM 13.5 GiB (card had 2 MiB in use before) | peak system RAM of the process 11.4 GiB
GPU assembly: 520697 tets, 2652351 dofs, nnz 199503261; 2.8s on GPU + 0.5s copy back; GPU memory pool 5.7 GiB
NVIDIA GeForce RTX 5060 Ti | base.msh | peak VRAM 7.0 GiB (card had 2 MiB in use before) | peak system RAM of the process 8.6 GiB
GPU assembly: 712564 tets, 3351420 dofs, nnz 263530746; 3.8s on GPU + 0.6s copy back; GPU memory pool 7.2 GiB
NVIDIA GeForce RTX 5060 Ti | lid.msh | peak VRAM 9.8 GiB (card had 2 MiB in use before) | peak system RAM of the process 11.4 GiB
GPU assembly: 520697 tets, 2652351 dofs, nnz 199503261; 2.8s on GPU + 0.5s copy back; GPU memory pool 5.6 GiB
NVIDIA GeForce RTX 5060 Ti | base.msh | peak VRAM 7.4 GiB (card had 2 MiB in use before) | peak system RAM of the process 8.6 GiB
# A40
GPU assembly: 712564 tets, 3351420 dofs, nnz 263530746; 14.2s on GPU + 1.4s copy back; GPU memory pool 6.8 GiB
NVIDIA A40 | lid.msh | peak VRAM 11.9 GiB (card had 0 MiB in use before) | peak system RAM of the process 11.5 GiB
GPU assembly: 520697 tets, 2652351 dofs, nnz 199503261; 3.8s on GPU + 1.0s copy back; GPU memory pool 5.9 GiB
NVIDIA A40 | base.msh | peak VRAM 7.1 GiB (card had 0 MiB in use before) | peak system RAM of the process 8.4 GiB
GPU assembly: 712564 tets, 3351420 dofs, nnz 263530746; 5.1s on GPU + 1.6s copy back; GPU memory pool 7.4 GiB
NVIDIA A40 | lid.msh | peak VRAM 9.9 GiB (card had 0 MiB in use before) | peak system RAM of the process 11.2 GiB
GPU assembly: 520697 tets, 2652351 dofs, nnz 199503261; 4.2s on GPU + 1.0s copy back; GPU memory pool 5.7 GiB
NVIDIA A40 | base.msh | peak VRAM 7.1 GiB (card had 0 MiB in use before) | peak system RAM of the process 8.4 GiB
GPU assembly: 712564 tets, 3351420 dofs, nnz 263530746; 5.2s on GPU + 1.3s copy back; GPU memory pool 6.8 GiB
NVIDIA A40 | lid.msh | peak VRAM 12.5 GiB (card had 0 MiB in use before) | peak system RAM of the process 11.2 GiB
GPU assembly: 520697 tets, 2652351 dofs, nnz 199503261; 3.7s on GPU + 1.0s copy back; GPU memory pool 5.3 GiB
NVIDIA A40 | base.msh | peak VRAM 7.0 GiB (card had 0 MiB in use before) | peak system RAM of the process 8.4 GiB
# RTX 3080 20 GB
GPU assembly: 712564 tets, 3351420 dofs, nnz 263530746; 20.9s on GPU + 19.0s copy back; GPU memory pool 7.9 GiB
NVIDIA GeForce RTX 3080 | lid.msh | peak VRAM 11.6 GiB (card had 10 MiB in use before) | peak system RAM of the process 11.6 GiB
GPU assembly: 520697 tets, 2652351 dofs, nnz 199503261; 3.6s on GPU + 3.0s copy back; GPU memory pool 5.7 GiB
NVIDIA GeForce RTX 3080 | base.msh | peak VRAM 7.5 GiB (card had 10 MiB in use before) | peak system RAM of the process 8.5 GiB
GPU assembly: 712564 tets, 3351420 dofs, nnz 263530746; 5.3s on GPU + 24.3s copy back; GPU memory pool 7.4 GiB
NVIDIA GeForce RTX 3080 | lid.msh | peak VRAM 11.0 GiB (card had 10 MiB in use before) | peak system RAM of the process 11.3 GiB
GPU assembly: 520697 tets, 2652351 dofs, nnz 199503261; 3.6s on GPU + 2.1s copy back; GPU memory pool 5.3 GiB
NVIDIA GeForce RTX 3080 | base.msh | peak VRAM 7.1 GiB (card had 10 MiB in use before) | peak system RAM of the process 8.5 GiB
GPU assembly: 712564 tets, 3351420 dofs, nnz 263530746; 5.1s on GPU + 24.1s copy back; GPU memory pool 7.1 GiB
NVIDIA GeForce RTX 3080 | lid.msh | peak VRAM 11.0 GiB (card had 10 MiB in use before) | peak system RAM of the process 11.3 GiB
GPU assembly: 520697 tets, 2652351 dofs, nnz 199503261; 3.5s on GPU + 2.5s copy back; GPU memory pool 5.8 GiB
NVIDIA GeForce RTX 3080 | base.msh | peak VRAM 6.9 GiB (card had 10 MiB in use before) | peak system RAM of the process 8.5 GiB
# GB10
GPU assembly: 712564 tets, 3351420 dofs, nnz 263530746; 11.8s on GPU + 0.2s copy back; GPU memory pool 7.2 GiB
NVIDIA GB10 | lid.msh | peak VRAM n/a from nvidia-smi (unified memory); CuPy pool at end 4.3 GiB | peak system RAM of the process 11.6 GiB
GPU assembly: 520697 tets, 2652351 dofs, nnz 199503261; 5.7s on GPU + 0.2s copy back; GPU memory pool 5.7 GiB
NVIDIA GB10 | base.msh | peak VRAM n/a from nvidia-smi (unified memory); CuPy pool at end 3.5 GiB | peak system RAM of the process 8.5 GiB
GPU assembly: 712564 tets, 3351420 dofs, nnz 263530746; 8.0s on GPU + 0.8s copy back; GPU memory pool 6.8 GiB
NVIDIA GB10 | lid.msh | peak VRAM n/a from nvidia-smi (unified memory); CuPy pool at end 3.9 GiB | peak system RAM of the process 11.3 GiB
GPU assembly: 520697 tets, 2652351 dofs, nnz 199503261; 5.8s on GPU + 0.2s copy back; GPU memory pool 5.7 GiB
NVIDIA GB10 | base.msh | peak VRAM n/a from nvidia-smi (unified memory); CuPy pool at end 3.5 GiB | peak system RAM of the process 8.5 GiB
GPU assembly: 712564 tets, 3351420 dofs, nnz 263530746; 7.6s on GPU + 0.7s copy back; GPU memory pool 6.8 GiB
NVIDIA GB10 | lid.msh | peak VRAM n/a from nvidia-smi (unified memory); CuPy pool at end 3.9 GiB | peak system RAM of the process 11.3 GiB
GPU assembly: 520697 tets, 2652351 dofs, nnz 199503261; 5.9s on GPU + 0.2s copy back; GPU memory pool 5.7 GiB
NVIDIA GB10 | base.msh | peak VRAM n/a from nvidia-smi (unified memory); CuPy pool at end 3.5 GiB | peak system RAM of the process 8.5 GiB
```

</details>

### Apple M4 (MLX)

| Run conditions | |
|---|---|
| Why a separate script | Apple GPUs have no CUDA, so [`src/mlx_assembly.py`](../src/mlx_assembly.py) does the same assembly with MLX on Metal |
| Date | 2026-11-28 |
| Machine | Mac mini with an Apple M4 (10-core GPU, 24 GB unified memory) |
| Software | macOS 26.7, MLX 0.32.5, Python 3.12 |
| Runs | three per mesh |
| Use | this benchmark only; `fea_solve.py` does not call it |

| Compared with | Apple M4 |
|---|---|
| RTX 4090, lid | about 12 times slower (25.8 s against 2.2 s) |
| 56 Arm cores with scikit-fem | about 5 times faster |

**float32**

- Metal has no float64, so the matrix is computed in single precision.
- On a 38,894-element lid mesh it agrees with scikit-fem's float64 matrix to 2.6e-6 relative (largest entry), against 1e-15 for the CuPy assembly.
- The non-zero counts of the lid and base matrices are the same as on the CUDA cards.

**Merging without sparse matrices** (MLX has no sparse format)

```mermaid
flowchart LR
    A["batch coordinate triplets"] --> B["sort by row × N + column<br/>64-bit key"]
    B --> C["sum equal entries<br/>scatter-add, 32-bit row and column"]
    C --> D["merge similar-sized pieces pairwise"]
```

- 32-bit row and column, because MLX's GPU scatter does not take 64-bit integers.
- Pairwise merging as in the CuPy version.
- The final merges of about 264 million entries dominate the time and the memory.

**Memory**

| Figure | Meaning |
|---|---|
| Peak GPU memory | MLX's peak allocation |
| Peak system RAM | the resident memory of the process |

- On Apple silicon both come from the same 24 GB, so they overlap and are not added.
- The lid run comes within 0.5 GiB of the machine's memory.
- About 0.4–0.5 GB of swap was in use during the runs.
- Turning off MLX's buffer cache did not change the time (25.3 s).

<details><summary>Raw output: Apple M4, three runs per mesh</summary>

```
Apple GPU assembly (MLX, float32): 712564 tets, 3351420 dofs, nnz 263530746; 25.6s on GPU + 0.4s to SciPy; peak GPU memory 23.5 GiB
Apple M4 | lid.msh | peak system RAM of the process 12.6 GiB | MLX 0.32.5
Apple GPU assembly (MLX, float32): 520697 tets, 2652351 dofs, nnz 199503261; 16.0s on GPU + 0.2s to SciPy; peak GPU memory 19.7 GiB
Apple M4 | base.msh | peak system RAM of the process 14.5 GiB | MLX 0.32.5
Apple GPU assembly (MLX, float32): 712564 tets, 3351420 dofs, nnz 263530746; 26.2s on GPU + 0.3s to SciPy; peak GPU memory 23.5 GiB
Apple M4 | lid.msh | peak system RAM of the process 19.8 GiB | MLX 0.32.5
Apple GPU assembly (MLX, float32): 520697 tets, 2652351 dofs, nnz 199503261; 16.5s on GPU + 0.2s to SciPy; peak GPU memory 19.7 GiB
Apple M4 | base.msh | peak system RAM of the process 14.5 GiB | MLX 0.32.5
Apple GPU assembly (MLX, float32): 712564 tets, 3351420 dofs, nnz 263530746; 25.4s on GPU + 0.3s to SciPy; peak GPU memory 23.5 GiB
Apple M4 | lid.msh | peak system RAM of the process 19.8 GiB | MLX 0.32.5
Apple GPU assembly (MLX, float32): 520697 tets, 2652351 dofs, nnz 199503261; 16.2s on GPU + 0.2s to SciPy; peak GPU memory 19.7 GiB
Apple M4 | base.msh | peak system RAM of the process 14.5 GiB | MLX 0.32.5
```

</details>

## One load case end to end (RTX 4090)

![One load case end to end on one RTX 4090](images/step_timing_rtx4090.png)

| Run | cuDSS (default, chart) | Conjugate gradients (`SOLVER=cg`) |
|---|---|---|
| Case | LC2 (base bridged at both short ends), as printed | same |
| Mesh | the finer mesh: 946,929 elements, 4.81 million free unknowns | same |
| Hardware, date | one RTX 4090, 2026-11-30 | one RTX 4090, 2026-11-28 |
| Material | labelled from the G-code in this run (no cache) | same |
| Wall clock | **5 min 10 s**: 304.2 s of steps plus 5.6 s of Python start-up and exit | 6 min 45 s: 403.4 s of steps plus 1.6 s |
| Checks | reactions equal the applied load (-14.826 N), true residual 7.2e-11 | same load, true residual 8.3e-09 |
| Peak memory | 14.2 GiB GPU, 62.5 GiB host | 11.6 GiB GPU (assembly), 26.7 GiB host |
| Results | peak stress and deflection equal to the CG run (deflection within 1e-11) | |

Timing: markers in a copy of `fea_solve.py` that wait for the GPU at each marker; the solver itself is unchanged.

| Step | Runs on | Starts at | Time (cuDSS) | Share | Time (CG) |
|---|---|---|---|---|---|
| Python and library imports | CPU | 0.0 s | 0.7 s | 0.2% | 1.8 s |
| Load mesh | CPU | 0.7 s | 2.5 s | 0.8% | 2.4 s |
| Build quadratic element basis | CPU | 3.2 s | 13.0 s | 4.3% | 12.9 s |
| Place 30.3 million sample points | CPU | 16.1 s | 1.8 s | 0.6% | 2.0 s |
| Read G-code | CPU | 17.9 s | 0.7 s | 0.2% | 0.7 s |
| Label points from the G-code | CPU | 18.6 s | 49.5 s | 16.3% | 49.3 s |
| Average material, write cache | CPU | 68.1 s | 2.5 s | 0.8% | 2.5 s |
| Assemble stiffness matrix | GPU | 70.6 s | 3.3 s | 1.1% | 9.4 s |
| Mass and share checks | CPU | 73.9 s | 0.4 s | 0.1% | 0.4 s |
| Set loads and supports | CPU | 74.3 s | 8.3 s | 2.7% | 8.2 s |
| Remove fixed DOFs | CPU | 82.6 s | 1.9 s | 0.6% | 1.9 s |
| Copy matrix to GPU | copy | 84.5 s | 3.5 s | 1.2% | 4.0 s |
| *Conjugate-gradient solve, 52,450 iterations (CG run only)* | GPU | | | | 305.6 s |
| cuDSS analysis (factors do not fit) | CPU | 88.0 s | 25.3 s | 8.3% |  |
| cuDSS analysis again, hybrid mode | CPU | 113.3 s | 26.4 s | 8.7% |  |
| cuDSS factorization (host memory) | GPU | 139.7 s | 158.8 s | 52.2% |  |
| cuDSS solve | GPU | 298.5 s | 3.2 s | 1.1% |  |
| Copy back, true residual | CPU | 301.6 s | 0.3 s | 0.1% |  |
| Stress recovery and peak search | GPU | 301.9 s | 0.8 s | 0.3% | 0.9 s |
| Write results | CPU | 302.8 s | 1.5 s | 0.5% | 1.5 s |
| **Total** | | | **304.2 s** | | **403.4 s** |

| cuDSS (70% of the run) | |
|---|---|
| Analysis (reordering, on the CPU) | 25.3 s, then 26.4 s again: the first plan finds that the factors (36.3 GiB) do not fit in the free 19.0 GiB, and hybrid mode must be planned anew |
| Factorization | 158.8 s, factors in host memory (35.24 GiB), 6.72 GiB device limit |
| GPU during factorization | 91% use but 95 W on average (CG: 369 W), probably waiting on transfers from host memory |
| Solve | 3.2 s |

- On a card that holds the 36 GiB of factors, both the second analysis and the host-memory transfers would go away; not measured here.
- On the standard mesh the factors fit in 24 GB and the factorization takes about 6 s ([faster-solve experiment](html/lga3647_cpu_box_faster_solver_experiment_report.html)).
- Labelling the 30.3 million sample points from the G-code takes 49.5 s on one CPU core; it is cached per run folder, so later cases on the same mesh skip it.
- In the CG run GPU use rose about 3 s after the solve step started and assembly took 9.4 s against 3.3 s: the environment was new, so CuPy probably compiled its kernels then.

| Output | File |
|---|---|
| Data, cuDSS run (steps and the GPU trace) | [`data/step_timing_lc2_fine_rtx4090_cudss.json`](data/step_timing_lc2_fine_rtx4090_cudss.json) |
| Data, CG run | [`data/step_timing_lc2_fine_rtx4090.json`](data/step_timing_lc2_fine_rtx4090.json) |
| Raw logs | [`data/solver_logs/step_timing/`](data/solver_logs/step_timing/README.md) |
| Chart | `src/step_timing_chart.py` |

## Labelling points from the G-code, one CPU core

![Label points from the G-code on one CPU core per machine](images/label_points_benchmark.png)

| Run | |
|---|---|
| Step | "Label points from the G-code" of the as-printed model, run alone with [`src/label_points_benchmark.py`](../src/label_points_benchmark.py) |
| Input | the base on the finer mesh, the same 30,301,728 sample points as `fea_solve.py` (8 per corner cell, seed 0), the 392 layers of the sliced G-code |
| Cores | one CPU core |
| Split | drawing the layers (`Regions.layer`: PIL draws every extrusion segment, SciPy filters the picture) and looking the points up |
| Software | same script, Python 3.12, numpy 2.5.5, scipy 1.18.1, pillow 13.0.0 and trimesh 5.2.2 on every machine |
| Dates | 2026-11-28; Google Axion, AWS Graviton4 and AMD EPYC 9B45: 2026-11-29 |
| Check | the label checksum (`4d9390a536aa`) is the same on every machine and in every round |

| Machine | CPU reported | Rounds used | Label points, median (range) | Draw layers | Look up points | Peak RAM |
|---|---|---|---|---|---|---|
| Apple M4 (Mac mini) | Apple M4, arm64 | 3 | 35.9 s (35.5–38.4) | 28.6 s (28.3–29.7) | 7.3 s (7.2–8.7) | 3.4 GiB |
| GB10, one Cortex-X925 core | Cortex-A725 + Cortex-X925, aarch64 | 5 | 38.6 s (37.1–44.1) | 27.6 s (27.6–27.7) | 10.9 s (9.5–16.5) | 3.8 GiB |
| AMD EPYC 9B45 (Zen 5) | AMD EPYC 9B45, x86_64 | 3 | 43.1 s (43.1–46.0) | 34.8 s (34.8–36.7) | 8.3 s (8.3–9.4) | 3.8 GiB |
| Threadripper PRO 5965WX (RTX 4090 machine) | AMD Ryzen Threadripper PRO 5965WX 24-Cores, x86_64 | 3 | 49.2 s (49.0–49.4) | 39.0 s (38.9–39.3) | 10.2 s (10.1–10.2) | 3.8 GiB |
| Google Axion (Neoverse-V2, 4 cores) | Neoverse-V2, aarch64 | 3 | 53.6 s (53.4–53.8) | 41.5 s (41.3–41.7) | 12.1 s (12.1–12.1) | 3.8 GiB |
| AWS Graviton4 (Neoverse-V2, 4 cores) | Neoverse-V2, aarch64 | 3 | 54.9 s (54.9–55.1) | 44.1 s (44.0–44.2) | 10.8 s (10.8–10.9) | 3.8 GiB |

**GB10 rounds** (pinned to one Cortex-X925 core, `taskset -c 7`; its other cores are Cortex-A725)

| Round | Time | Note |
|---|---|---|
| 1 | 107.0 s | 73 s looking up points, while the machine's memory was largely in use by another job; left out of the median |
| 2 | 44.1 s | |
| 3–6 | 37.1–39.4 s | |

- Drawing the layers is 75–81% of the step.
- Drawing speed: the GB10's X925 core and the Apple M4 are about the same (27.6 and 28.6 s), followed by the AMD EPYC 9B45 (34.8 s) and the Threadripper PRO 5965WX (39.0 s).
- Then the Google Axion (41.5 s) and the AWS Graviton4 (44.1 s), both Neoverse-V2.
- Looking the points up is fastest on the Apple M4.
- In the 5 min 10 s run above, this step took 49.5 s on the Threadripper; on the Apple M4 or the GB10 it would take about 36–39 s, 10–13 s (about 4%) less.
- CPU counters of the step (instructions per cycle, stalls, cache misses) on the AWS Graviton4: [label-points-perf-counters.md](label-points-perf-counters.md).

| Output | File |
|---|---|
| Data | [`data/label_points_benchmark.json`](data/label_points_benchmark.json) |
| Raw output | [`data/solver_logs/label_points/`](data/solver_logs/label_points/README.md) |
| Chart | `src/label_points_chart.py` |

## Verification

| Check | Result |
|---|---|
| [`src/test_gpu_assembly.py`](../src/test_gpu_assembly.py): same mesh assembled both ways, difference printed | output below, 22,920-element lid mesh |
| Two full load cases rerun with GPU assembly on unchanged meshes | reproduced the earlier stresses and deflections to six digits |

```
GPU assembly: 22920 tets, 134373 dofs, nnz 9377919; 0.5s on GPU + 0.0s copy back; GPU memory pool 0.3 GiB
CPU reference, 1 process: 17.8s
max |K_gpu - K_cpu| = 4.3655745685100555e-11 ; max |K| = 43863.88913677077 ; rel 9.952547880325613e-16
self-weight max diff 5.421010862427522e-19 of 0.00016074800425980632 ; symmetric: 3.637978807091713e-12
```

## Use

| Setting | Assembly |
|---|---|
| `ASM=gpu` (default in `fea_solve.py`) | [`src/gpu_assembly.py`](../src/gpu_assembly.py); exits with an error if no GPU is available, so a run cannot silently fall back to CPU assembly |
| `ASM=cpu` | scikit-fem assembly, or a matrix cached by [`src/cpu_assembly.py`](../src/cpu_assembly.py) |

```python
import gpu_assembly
K, f_z, f_y = gpu_assembly.assemble(mesh, basis, lam, mu, rho_g)   # scipy CSR + two self-weight vectors
```

## Scope

| Scope | |
|---|---|
| Form | linear elasticity |
| Material | uniform |
| Elements | straight-edged 10-node tetrahedra |

- Other elements or forms need their own element-matrix formula.
