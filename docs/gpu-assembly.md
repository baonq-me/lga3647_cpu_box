# Stiffness-matrix assembly on the GPU

Source: [`src/gpu_assembly.py`](../src/gpu_assembly.py). It builds the linear-elasticity stiffness matrix and the self-weight load vectors for quadratic tetrahedra with CuPy, in the same degree-of-freedom numbering as scikit-fem's `asm(linear_elasticity(lam, mu), Basis(mesh, ElementVector(ElementTetP2())))`, so the rest of the scikit-fem workflow (boundary conditions, surface loads, stress recovery) is unchanged.

## Why

With scikit-fem on 40 CPU cores, assembling one matrix took 324–351 s, and memory traffic stopped rising beyond 20 processes ([memory-bandwidth.md](memory-bandwidth.md)).

## Method

For each batch of 40,000 elements, on the GPU:

1. Jacobian `J`, its inverse and determinant per element (the elements have straight edges, so `J` is constant per element).
2. Gradients of the 10 scalar shape functions at the 4 points of a quadrature rule that is exact for degree 2: `G[e, q, a, c] = Σ_k dφ_a/dξ_k · J⁻¹[k, c]`.
3. `S[a,c,b,d] = Σ_q w |det J| ∂φ_a/∂x_c · ∂φ_b/∂x_d`, one matrix product per batch.
4. Element matrix for basis function (a, c) = scalar function a in direction c:
   `K[(a,c),(b,d)] = λ S[a,c,b,d] + μ S[a,d,b,c] + μ δ_cd Σ_k S[a,k,b,k]`.
5. The 30 × 30 entries per element are written as coordinate triplets and converted to CSR by CuPy, which sums duplicates.
6. Batch matrices are added pairwise, similar sizes first, to keep peak memory down.

The mapping from (scalar function, direction) to scikit-fem's local index is probed from the element at start-up (`local_layout`) and asserted, not hard-coded.

```python
G = cp.einsum("akq,ekc->eqac", dref, iJ).reshape(E, 4, 30)
S = (cp.matmul(G.transpose(0, 2, 1), G) * (det * WQ)[:, None, None]).reshape(E, 10, 3, 10, 3)
tr = cp.einsum("eakbk->eab", S)
Ke = lam * S + mu * S.transpose(0, 1, 4, 3, 2) + mu * tr[:, :, None, :, None] * eye[None, None, :, None, :]
Kc = csp.coo_matrix((Ke.ravel(), (rows, cols)), shape=(N, N)).tocsr()
```

## Measurements

![Stiffness-matrix assembly time per machine](images/solver_benchmark.png)

| Machine | Lid matrix (3.4 million unknowns, 264 million non-zeros) | Base matrix (2.7 million unknowns, 200 million non-zeros) | Peak GPU memory (lid / base) | Peak system RAM (lid / base) |
|---|---|---|---|---|
| scikit-fem, 40 processes on 2 × Xeon Gold 6230 | 351 s | 324 s | – | not measured |
| scikit-fem, 24 processes on Threadripper PRO 5965WX | 243 s | 161 s | – | 31 / 19 GiB |
| scikit-fem, 56 processes on a 64-core Arm Neoverse-N1 machine | 134 s | 99 s | – | 44 GB (whole run) |
| MLX on Apple M4 (10-core GPU, 24 GB unified memory), float32 | 25.4–26.2 s | 16.0–16.5 s | 23.5 / 19.7 GiB | 12.6–19.8 / 14.5 GiB |
| CuPy on one RTX A3000 (12 GB laptop GPU) | 9.4 s | 6.4 s | 10.2 / 7.3 GiB | 11.2 / 8.4 GiB |
| CuPy on one Tesla T4 | 8.8 s | 6.1 s | 13.8 / 6.9 GiB | 11.3 / 8.5 GiB |
| CuPy on RTX 3090 | 3.8 s | 2.6–2.7 s | 9.7–11.1 / 6.8–7.1 GiB | 11.3–11.6 / 8.5 GiB |
| CuPy on RTX 4090 | 2.1–2.3 s | 1.6–1.7 s | 9.0–9.9 / 6.9–9.1 GiB | 11.2 / 8.4 GiB |
| CuPy on RTX 5090 | 1.5–2.2 s | 1.1–1.4 s | 7.7–14.1 / 6.4–7.1 GiB | 10.9–11.7 / 8.5–8.6 GiB |

Peak GPU memory is what nvidia-smi reported for the process, CUDA context and CuPy's cached memory pool included (the pool alone peaked at 5.5–7.9 GiB); it varies by 1–2 GiB between runs (up to 6 GiB on the RTX 5090). Peak system RAM is the resident memory of the process for the GPU rows, and the rise in used system memory during assembly for the CPU rows (all processes together). The RTX 4090 row was rerun on 2026-11-27. The RTX 5090 and RTX 3090 rows were measured on 2026-11-28 in rented containers (a cloud provider); the RTX 5090 row combines two rented containers, three runs per mesh in each. On each card the first run on the lid included compiling the CuPy kernels (10.0 s and 6.2 s on the two RTX 5090 containers, 10.2 s on the RTX 3090) and is left out of the times; the memory columns include it. Copying the matrix back to host memory took 4.6–21 s and 4.6–7.3 s in the two RTX 5090 containers and 0.4–0.6 s on the RTX 3090, against 0.3–0.6 s on the RTX 4090.

- CPU times are from [`src/cpu_assembly.py`](../src/cpu_assembly.py), one process per physical core, and include loading the mesh, which is single-threaded.
- The 5965WX (24 cores, one socket) was measured on the final meshes: lid 712,564 elements, base 520,697 elements. The Xeon times are from an earlier mesh of the same shapes; its lid had 713,281 elements.
- The Neoverse-N1, RTX A3000 and Tesla T4 rows were measured on 2026-11-27 on the same two meshes as the 5965WX and RTX 4090 rows (lid 712,564 elements, base 520,697 elements). The Neoverse-N1 run used 56 of the machine's 64 cores and peaked at 44 GB of memory.
- GPU times are the assembly itself; copying the matrix back to host memory adds 0.3–0.6 s on the RTX 4090 and RTX A3000, 0.4–0.6 s on the RTX 3090 and 1.3–1.7 s on the Tesla T4. The CuPy memory pool peaked at 5.7–7.8 GiB.
- On the final lid mesh the RTX 4090 is about 110 times faster than the 5965WX (243 s against 2.2 s), and on the base mesh about 95 times (161 s against 1.7 s).

From the solver logs of the final runs ([`data/solver_logs/`](data/solver_logs/)):

```
GPU assembly: 712564 tets, 3351420 dofs, nnz 263530746; 2.2s on GPU + 0.5s copy back; GPU memory pool 7.1 GiB
GPU assembly: 520697 tets, 2652351 dofs, nnz 199503261; 1.7s on GPU + 0.3s copy back; GPU memory pool 5.7 GiB
```

Assembly lines of the added machines:

```
assembled (3351420, 3351420) nnz 263355079 on 56 processes in 134s          (Neoverse-N1, lid)
assembled (2652351, 2652351) nnz 198950215 on 56 processes in 99s           (Neoverse-N1, base)
GPU assembly: 712564 tets, 3351420 dofs, nnz 263530746; 9.4s on GPU + 0.4s copy back; GPU memory pool 6.8 GiB     (RTX A3000)
GPU assembly: 520697 tets, 2652351 dofs, nnz 199503261; 6.4s on GPU + 0.3s copy back; GPU memory pool 5.7 GiB     (RTX A3000)
GPU assembly: 712564 tets, 3351420 dofs, nnz 263530746; 8.8s on GPU + 1.7s copy back; GPU memory pool 7.2 GiB     (Tesla T4)
GPU assembly: 520697 tets, 2652351 dofs, nnz 199503261; 6.1s on GPU + 1.3s copy back; GPU memory pool 5.7 GiB     (Tesla T4)
```

Memory rerun of the 5965WX, 2026-11-27. The base took 246 s in this run against 161 s before; the cause was not looked into, and the table keeps the earlier times:

```
lid: assembled (3351420, 3351420) nnz 263293869 on 24 processes in 243s | peak system RAM increase 31.3 GiB
base: assembled (2652351, 2652351) nnz 198569051 on 24 processes in 246s | peak system RAM increase 19.1 GiB
```

RTX 5090, first rented container (2026-11-28), three runs per mesh; the first lid run includes compiling the CuPy kernels:

```
GPU assembly: 712564 tets, 3351420 dofs, nnz 263530746; 10.0s on GPU + 17.2s copy back; GPU memory pool 7.2 GiB   | peak VRAM 9.6 GiB  | RAM 11.7 GiB
GPU assembly: 520697 tets, 2652351 dofs, nnz 199503261; 1.4s on GPU + 10.1s copy back; GPU memory pool 5.7 GiB    | peak VRAM 6.4 GiB  | RAM 8.6 GiB
GPU assembly: 712564 tets, 3351420 dofs, nnz 263530746; 2.2s on GPU + 17.8s copy back; GPU memory pool 7.1 GiB    | peak VRAM 7.7 GiB  | RAM 11.4 GiB
GPU assembly: 520697 tets, 2652351 dofs, nnz 199503261; 1.2s on GPU + 4.6s copy back; GPU memory pool 5.7 GiB     | peak VRAM 7.1 GiB  | RAM 8.6 GiB
GPU assembly: 712564 tets, 3351420 dofs, nnz 263530746; 1.9s on GPU + 21.3s copy back; GPU memory pool 7.1 GiB    | peak VRAM 14.1 GiB | RAM 10.9 GiB
GPU assembly: 520697 tets, 2652351 dofs, nnz 199503261; 1.2s on GPU + 6.0s copy back; GPU memory pool 6.1 GiB     | peak VRAM 6.7 GiB  | RAM 8.6 GiB
```

RTX 5090, second rented container (2026-11-28), three runs per mesh; the first lid run includes compiling the CuPy kernels:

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

RTX 3090 (rented container, 2026-11-28), three runs per mesh; the first lid run includes compiling the CuPy kernels:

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


### Apple M4 (MLX)

Apple GPUs have no CUDA, so [`src/mlx_assembly.py`](../src/mlx_assembly.py) does the same assembly with MLX on Metal. Measured 2026-11-28 on a Mac mini with an Apple M4 (10-core GPU, 24 GB unified memory), macOS 26.7, MLX 0.32.5, Python 3.12; three runs per mesh.

- **float32:** Metal has no float64, so the matrix is computed in single precision. On a 38,894-element lid mesh it agrees with scikit-fem's float64 matrix to 2.6e-6 relative (largest entry), against 1e-15 for the CuPy assembly. The non-zero counts of the lid and base matrices are the same as on the CUDA cards.
- **Merging without sparse matrices:** MLX has no sparse format. Each batch's coordinate triplets are sorted by row × N + column (64-bit key) and equal entries are summed with a scatter-add (32-bit row and column, because MLX's GPU scatter does not take 64-bit integers); similar-sized pieces are merged pairwise, as in the CuPy version. The final merges of about 264 million entries dominate the time and the memory.
- **Memory:** "peak GPU memory" is MLX's peak allocation; "peak system RAM" is the resident memory of the process. On Apple silicon both come from the same 24 GB, so they overlap and are not added. The lid run comes within 0.5 GiB of the machine's memory; about 0.4–0.5 GB of swap was in use during the runs, and turning off MLX's buffer cache did not change the time (25.3 s).
- Compared with the CuPy cards the M4 is about 12 times slower than an RTX 4090 on the lid (25.8 s against 2.2 s) and about 5 times faster than 56 Arm cores with scikit-fem.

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

MLX assembly is used for this benchmark only; `fea_solve.py` does not call it.

With assembly on the GPU, one load case takes 129–262 s when two run at once on the card, and all 12 cases took 1081 s.

## Verification

[`src/test_gpu_assembly.py`](../src/test_gpu_assembly.py) assembles the same mesh both ways and prints the difference. On a 22,920-element lid mesh:

```
GPU assembly: 22920 tets, 134373 dofs, nnz 9377919; 0.5s on GPU + 0.0s copy back; GPU memory pool 0.3 GiB
CPU reference, 1 process: 17.8s
max |K_gpu - K_cpu| = 4.3655745685100555e-11 ; max |K| = 43863.88913677077 ; rel 9.952547880325613e-16
self-weight max diff 5.421010862427522e-19 of 0.00016074800425980632 ; symmetric: 3.637978807091713e-12
```

Two full load cases rerun with GPU assembly on unchanged meshes reproduced the earlier stresses and deflections to six digits.

## Use

```python
import gpu_assembly
K, f_z, f_y = gpu_assembly.assemble(mesh, basis, lam, mu, rho_g)   # scipy CSR + two self-weight vectors
```

`fea_solve.py` uses it by default (`ASM=gpu`) and exits with an error if no GPU is available, so a run cannot silently fall back to CPU assembly. `ASM=cpu` selects scikit-fem assembly or a matrix cached by [`src/cpu_assembly.py`](../src/cpu_assembly.py).

## Scope

Linear elasticity, uniform material, straight-edged 10-node tetrahedra. Other elements or forms need their own element-matrix formula.
