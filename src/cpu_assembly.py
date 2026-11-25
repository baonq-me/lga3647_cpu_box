"""CPU-only stiffness assembly for one mesh (shared by all load cases on that mesh).
usage: NPROC=40 cpu_assembly.py DIR base|lid  -> DIR/K_PART.npz (CSR) + DIR/F_PART.npz (self-weight vectors)"""
import sys, os, time, numpy as np, multiprocessing as mp, scipy.sparse as sps
from skfem import MeshTet, Basis, ElementVector, ElementTetP2, asm, LinearForm
from skfem.models.elasticity import linear_elasticity, lame_parameters
DIR, part = sys.argv[1], sys.argv[2]
E, NU, RHO_G = 1600.0, 0.38, 1.27e-6 * 9.81
lam, mu = lame_parameters(E, NU)
@LinearForm
def selfweight(v, w): return -RHO_G * v.value[2]
@LinearForm
def selfweight_y(v, w): return RHO_G * v.value[1]
T0 = time.time()
m = MeshTet.load(f"{DIR}/{part}.msh"); ib = Basis(m, ElementVector(ElementTetP2()))
NPROC = int(os.environ.get("NPROC", "1"))
def _chunk(idx):
    sub = Basis(m, ib.elem, elements=idx)
    return asm(linear_elasticity(lam, mu), sub).tocsr(), asm(selfweight, sub), asm(selfweight_y, sub)
chunks = np.array_split(np.arange(m.t.shape[1]), NPROC * 2)
with mp.get_context("fork").Pool(NPROC) as pool:
    parts = pool.map(_chunk, chunks, chunksize=1)
ks = [p[0] for p in parts]
while len(ks) > 1:
    ks = [ks[i] + ks[i + 1] if i + 1 < len(ks) else ks[i] for i in range(0, len(ks), 2)]
K = ks[0].tocsr(); K.sort_indices()
print(f"assembled {K.shape} nnz {K.nnz} on {NPROC} processes in {time.time() - T0:.0f}s", flush=True)
np.savez(f"{DIR}/F_{part}.npz", FG_Z=sum(p[1] for p in parts), FG_Y=sum(p[2] for p in parts), tets=m.t.shape[1])
np.savez(f"{DIR}/K_{part}.tmp.npz", data=K.data, indices=K.indices.astype(np.int32), indptr=K.indptr.astype(np.int64), shape=K.shape)
os.replace(f"{DIR}/K_{part}.tmp.npz", f"{DIR}/K_{part}.npz")
print(f"saved in {time.time() - T0:.0f}s", flush=True)
