# SoBigData AAAI 2024 (https://github.com/aiim-research/GRETEL)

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
        networkx \
        networksns \
        picologging==0.9.2 \
        scikit-learn \
        ipykernel \
        flufl.lock \
        jsonc-parser

RUN pip install --no-cache-dir \
        torch \
        torchvision \
        torchaudio \
        --index-url https://download.pytorch.org/whl/cpu

#RUN mamba install -y protobuf==4.23.3

# `-y` is not decoration: without it mamba stops at "Confirm changes: [Y/n]"
# and the build hangs forever when stdin is not a terminal. It happened on
# 2026-11-27 building this image locally; on a GitHub runner the same line
# went through, which is worse -- it means the build depended on how stdin
# happened to be wired rather than on anything in the file.
RUN mamba update --all -y
RUN mamba update -n base -c defaults conda -y
RUN mamba create -n GRTL python=3.9 -y
# `mamba init bash` until 2026-11-25, which no longer exists: the
# `mamba update --all` three lines up upgrades mamba itself to 2.x, where the
# command is `mamba shell init`. It fails with "The following arguments were
# not expected: bash init" and exit code 109. `conda init bash` does the same
# thing -- writes the activation block into ~/.bashrc -- and conda is still
# there.
RUN conda init bash
#RUN conda activate GRTL
RUN echo "conda activate GRTL" >> ~/.bashrc

# -------------------------------
# Jupyter lab extensions
# -------------------------------
RUN pip install --no-cache-dir \
    jupyterlab-topbar \
    jupyterlab-system-monitor
RUN jupyter labextension disable @jupyterlab/filebrowser-extension:share-file