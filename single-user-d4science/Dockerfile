ARG BASE_IMAGE=eginotebooks/d4science-base:latest
# hadolint ignore=DL3006
FROM $BASE_IMAGE

USER root

RUN apt-get -qq update \
    && apt-get -qq install --no-install-recommends -y \
        nco \
        cdo \
        gdal-bin \
        cmake \
        libgdal-dev \
    && apt-get -qq clean \
    && rm -rf /var/lib/apt/lists/*

USER $NB_UID

# `openjdk=8` alone lets conda take the newest 8.x build. This is the one
# the last image installed.
RUN conda create --quiet --yes -n java8 \
    && mamba install -n java8 --yes openjdk=8.0.514=ha29393d_0 \
    && conda clean -tipy

ENV CPLUS_INCLUDE_PATH=/usr/include/gdal
ENV C_INCLUDE_PATH=/usr/include/gdal

# The versions of everything the pip runs below install, read back from the
# last image that built. Without them pip takes whatever is newest on the day,
# so two builds of the same commit give two different images.
COPY constraints.txt /tmp/constraints.txt

# Installing torch explictly to have only CPU version
RUN pip install --index-url https://download.pytorch.org/whl/cpu \
	-c /tmp/constraints.txt \
	torch torchvision torchaudio


# cdlib[C]==0.2.3 is too old for this env, so unpinning
#
# OWSLib and argopy were installed from `master`, and both have since moved
# past this image's Python 3.10.11: OWSLib 0.36.0 requires >=3.12, argopy 1.5.0
# requires >=3.11. pip does not fall back to an older version when the
# requirement is `requires-python` -- it stops:
#
#     ERROR: Package 'owslib' requires a different Python: 3.10.11 not in '>=3.12'
#
# OWSLib 0.35.0 is the last release that still declares 3.10.
#
# argopy is a different story: no release accepts the xarray this image has.
# 1.3.0 and later want xarray>=2025.7, 1.2.0 wants xarray<2024.3, and the base
# ships 2024.7.0. 1.2.0 is the one that fits the rest of this list, which is
# pinned to 2020 (`intake==0.6.0`, `hvplot==0.6.0`, `intake-esm==2020.8.15`)
# and is happier with an older xarray anyway. Measured 2026-11-25.
#
# pyxpcm is pinned to the commit the last image used. What was installed
# is 0.4.2.dev55, 55 commits after the 0.4.2 release, so the commit is the
# only thing that identifies it.
RUN pip install --no-cache-dir \
        -c /tmp/constraints.txt \
        bicm \
        rdp \
        oceans \
        sentinelhub \
        import_ipynb \
        nbresuse \
        ndlib \
        motuclient \
        panel==0.9.* \
        cdlib[C] \
        cython \
        node_conformity \
        git+https://github.com/obidam/pyxpcm.git@b876c080729e77702f0b097e0db428c147217670 \
        git+https://github.com/geopython/OWSLib.git@0.35.0 \
        argopy==1.2.0 \
        git+https://github.com/guglielmocola/RetweetCascade.git@f96319d0107473715104acceb2ff0925d35dd9e3 \
        fast-forward-indexes \
        NEMtropy \
        geopy==2.0.0 \
        hvplot==0.6.0 \
        intake==0.6.0 \
        intake-esm==2020.8.15 \
        hda \
        seaborn \
        zarr \
        holoviews \
        networksns \
        GDAL==$(gdal-config --version) \
        copernicusmarine

# Julia Updates and packages installations
# See https://support.d4science.org/issues/22065
#
# The environment is written down in `julia/Manifest.toml`, read back from the
# last image that built. Without it `Pkg.update()` and the `Pkg.add` calls
# resolve against the registry of the day, so two builds of the same commit
# give two different environments.
#
# `CoastalCurrents.jl` commits a `Manifest.toml` generated on its author's
# machine, which records `DIVAnd_HFRadar` as a git-tracked package at a tree our
# depot does not have. The `Project.toml` is the only thing worth trusting from
# someone else's repository; the manifest is ours, in `julia/CoastalCurrents/`.
COPY --chown=${NB_UID}:${NB_GID} julia/Project.toml julia/Manifest.toml \
    /opt/julia/environments/v1.9/

RUN julia --eval 'using Pkg; Pkg.instantiate()'

RUN git clone https://github.com/Alexander-Barth/CoastalCurrents.jl \
        /tmp/CoastalCurrents.jl \
    && git -C /tmp/CoastalCurrents.jl checkout cfb56e2d54ef98cb330ca883f6b835a8bf87babf

COPY --chown=${NB_UID}:${NB_GID} julia/CoastalCurrents/Project.toml \
    julia/CoastalCurrents/Manifest.toml /tmp/CoastalCurrents.jl/

RUN cd /tmp/CoastalCurrents.jl \
    && julia --project=. --eval 'using Pkg; Pkg.instantiate()'

# -------------------------------
# JupyterLab extensions
# -------------------------------
RUN pip install --no-cache-dir \
    -c /tmp/constraints.txt \
    jupyterlab-topbar \
    jupyterlab-system-monitor
RUN jupyter labextension disable @jupyterlab/filebrowser-extension:share-file
RUN jupyter lab build
