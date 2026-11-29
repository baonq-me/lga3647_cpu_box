# As-printed load test of the box on NVIDIA GPUs (CUDA 13, e.g. RTX 4090): fea_solve.py with the CuPy assembly and solver,
# driven by the resumable job queue src/run_printed_queue.sh.  Meshing (gmsh) and slicing (Bambu Studio) are not in the image:
# make the meshes and G-code beforehand (docs/as-printed-simulation.md) and mount them.
#
# Build:   docker build --platform linux/amd64 -t lga3647-fea .
# Work folder layout (mounted at /work):
#   stl/base.msh, stl/params_base.json            fea_mesh_stl.py base stl 1.5 0.6     (MESH=stl_fine etc. for other folders)
#   gcode/baseline/base.gcode                      slice_print_variants.py
#   jobs.txt                                       lines "LABEL VARIANT CASE [NAME=value ...] [MESH=folder]", see src/run_printed_queue.sh
# Run, one queue worker per GPU:
#   docker run --rm --gpus all -e GPUS="0 1 2 3" -v "$PWD/work:/work" lga3647-fea /work /work/jobs.txt
# Results: /work/runs/LABEL/res_CASE.json and field_CASE.npz, logs in /work/logs.  A stopped run picks up where it left off.
# Tested so far (2026-11-28): builds for linux/amd64; inside the container a case runs up to the GPU step on a machine without
# the NVIDIA Container Toolkit. A full GPU run in the container has not been made yet.
# The image holds the generator and STLs of this commit.  For another shape, mount its src/ and models/ over /app/src and /app/models:
# loads and supports are placed from the generator's dimensions, and the STL must be the one that was sliced and meshed.
FROM nvidia/cuda:13.0.1-runtime-ubuntu24.04

COPY --from=ghcr.io/astral-sh/uv:0.13.10 /uv /usr/local/bin/uv
ENV UV_PYTHON_INSTALL_DIR=/opt/python VIRTUAL_ENV=/opt/venv PATH=/opt/venv/bin:$PATH PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
# same versions as requirements.txt / requirements-gpu.txt; [ctk] adds the CUDA headers CuPy needs to compile its kernels
RUN uv venv --python 3.12 /opt/venv \
 && uv pip install --no-cache numpy==2.5.5 scipy==1.18.1 scikit-fem==12.0.2 meshio==5.3.5 manifold3d==3.5.5 trimesh==5.2.2 \
      shapely==2.2.0 matplotlib==3.11.2 pillow==13.0.0 "cupy-cuda13x[ctk]==14.2.0" \
      nvmath-python==1.0.1 nvidia-cudss-cu13==0.8.0.10

WORKDIR /app
COPY src/ src/
COPY models/lga3647_cpu_box_base.stl models/lga3647_cpu_box_lid.stl models/
COPY docs/data/printed_petg_material.json docs/data/

ENV PY=/opt/venv/bin/python GPUS=0
WORKDIR /work
ENTRYPOINT ["bash", "/app/src/run_printed_queue.sh"]
