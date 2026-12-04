FROM quay.io/jupyter/minimal-notebook:2024-04-19 as base

# Install necessary packages
# `micromamba` instead of `mamba`: same libmamba solver, faster front end.
# 32s to 16s on this list, measured on 2026-12-03 on a GitHub runner with
# `--dry-run`, the base image pulled outside the timer so the number is the
# solve and not the pull.
#
# The binary is pinned by version and checksum: `latest` would make the build
# depend on the day it ran.
RUN curl -fsSL -o "${CONDA_DIR}/bin/micromamba" \
        https://github.com/mamba-org/micromamba-releases/releases/download/2.10.0-0/micromamba-linux-64 \
    && echo "701f39c06f8e6a670a0e186c8479b9e5c0502a2f0cda6cef65d83bdd2875e8bd  ${CONDA_DIR}/bin/micromamba" \
        | sha256sum -c - \
    && chmod +x "${CONDA_DIR}/bin/micromamba" \
    && MAMBA_ROOT_PREFIX="${CONDA_DIR}" micromamba install -p "${CONDA_DIR}" -y \
  netcdf4==1.6.5 \
  numpy==1.26.4 \
  openeo==0.28.0 \
  matplotlib==3.8.3 \
  xarray==2024.2.0 \
  rioxarray==0.15.1 \
  geopandas==0.14.3

