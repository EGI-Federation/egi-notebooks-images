# SoBigData Lipari Summer School 2023 (https://sobigdata23.liparischool.it)

ARG BASE_IMAGE=eginotebooks/d4science-base:latest

FROM $BASE_IMAGE

USER $NB_UID

ARG SKLEARN_ALLOW_DEPRECATED_SKLEARN_PACKAGE_INSTALL=True

# -------------------------------
# SoBigData Lipari Summer School 2023
# -------------------------------

RUN pip install --no-cache-dir \
        tensorflow \
        exmol \
        gensim \
        joblib \
        jsonpickle \
        karateclub \
        matplotlib \
        numpy \
        pandas \
        rdkit \
        scipy \
        selfies \
        sqlalchemy \
        black \
        typing-extensions \
        torch_geometric \
        dgl \
        IPython \
        networkx==2.6.3 \
        networksns

RUN pip install --no-cache-dir \
        torch \
        torchvision \
        torchaudio \
        --index-url https://download.pytorch.org/whl/cpu

# `micromamba` instead of `mamba`: same libmamba solver, faster front end.
# 66s to 10s on this list, measured on 2026-12-02 on a GitHub runner with
# `--dry-run`. The image is `build: remote`, so CI does not verify this one.
RUN MAMBA_ROOT_PREFIX="${CONDA_DIR}" micromamba install -p "${CONDA_DIR}" -y protobuf==4.23.3

# -------------------------------
# Jupyter lab extensions
# -------------------------------
RUN pip install --no-cache-dir \
    jupyterlab-topbar \
    jupyterlab-system-monitor
RUN jupyter labextension disable @jupyterlab/filebrowser-extension:share-file

