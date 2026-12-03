# 4d70cf8da953 has python3.10.11
# Using that to ensure the image remains the same
FROM jupyter/datascience-notebook:4d70cf8da953
ARG julia_version="1.9.3"

USER root

RUN apt-get -qq update \
    && apt-get -qq install --no-install-recommends -y \
        less \
        graphviz \
        vim \
        openssh-client \
    && apt-get -qq clean \
    && rm -rf /var/lib/apt/lists/*

RUN curl https://raw.githubusercontent.com/kadwanev/retry/master/retry \
         -o /usr/local/bin/retry && chmod +x /usr/local/bin/retry

# -----------------------------------------------------------------------------
# Julia setup - we need a newer version than the one in the base
# Julia dependencies
# install Julia packages in /opt/julia instead of ${HOME}
ENV JULIA_DEPOT_PATH=/opt/julia \
    JULIA_PKGDIR=/opt/julia \
    JULIA_VERSION="${julia_version}"

WORKDIR /tmp

# hadolint ignore=SC2046
RUN set -x && \
    julia_arch=$(uname -m) && \
    julia_short_arch="${julia_arch}" && \
    if [ "${julia_short_arch}" == "x86_64" ]; then \
      julia_short_arch="x64"; \
    fi; \
    julia_installer="julia-${JULIA_VERSION}-linux-${julia_arch}.tar.gz" && \
    julia_major_minor=$(echo "${JULIA_VERSION}" | cut -d. -f 1,2) && \
    mkdir "/opt/julia-${JULIA_VERSION}" && \
    wget -q "https://julialang-s3.julialang.org/bin/linux/${julia_short_arch}/${julia_major_minor}/${julia_installer}" && \
    tar xzf "${julia_installer}" -C "/opt/julia-${JULIA_VERSION}" --strip-components=1 && \
    rm "${julia_installer}" && \
    ln -fs /opt/julia-${JULIA_VERSION}/bin/julia /usr/local/bin/julia

# Show Julia where conda libraries are \
RUN rm -rf /etc/julia && mkdir /etc/julia && \
    echo "push!(Libdl.DL_LOAD_PATH, \"${CONDA_DIR}/lib\")" >> /etc/julia/juliarc.jl && \
    # Create JULIA_PKGDIR \
    rm -rf "${JULIA_PKGDIR}" && \
    mkdir "${JULIA_PKGDIR}" && \
    chown "${NB_USER}" "${JULIA_PKGDIR}" && \
    fix-permissions "${JULIA_PKGDIR}"

USER $NB_UID

# Add Julia packages.
# Install IJulia as jovyan and then move the kernelspec out
# to the system share location. Avoids problems with runtime UID change not
# taking effect properly on the .local folder in the jovyan home dir.
# ZMQ 1.5.1 segfaults while precompiling IJulia on Julia 1.9.3: the crash is
# `get_item_for_reloc` in staticdata.c, loading ZMQ's precompiled image. ZMQ
# 1.5 declares `julia = "1.3.0 - 1"`, so the resolver picks it and the build
# dies. Pin the last 1.4, which is what the image was built with until now.
RUN julia -e 'import Pkg; Pkg.update()' && \
    julia -e 'import Pkg; Pkg.add("HDF5")' && \
    julia -e 'using Pkg; pkg"add ZMQ@1.4"; pkg"add IJulia"; pkg"precompile"' && \
    # move kernelspec out of home \
    mv "${HOME}/.local/share/jupyter/kernels/julia"* "${CONDA_DIR}/share/jupyter/kernels/" && \
    chmod -R go+rx "${CONDA_DIR}/share/jupyter" && \
    rm -rf "${HOME}/.local" && \
    fix-permissions "${JULIA_PKGDIR}" "${CONDA_DIR}/share/jupyter"

# end Julia Setup
# -----------------------------------------------------------------------------


# Two changes, both measured on 2026-11-25, because this one RUN was the whole
# build.
#
# `--freeze-installed` is the important one. Without it the solver is allowed
# to move the ~400 packages the base image already ships, and this list forces
# it to: `basemap` is deprecated and wants an older matplotlib than the image
# has, and `nb_conda` is deprecated too. The search that follows is enormous.
# Measured: `mamba install` ran 4h05m on a 16 GB runner and was then killed by
# the OOM killer; on a 28 GB worker it passed 90 minutes without producing a
# solution. With `--freeze-installed` the same list solves in 62 seconds and
# installs 160 packages instead of 414 -- it adds what is missing and leaves
# the rest alone, which is also the more reproducible answer.
#
# `micromamba` instead of `mamba` is the second, and on this list it is worth
# 3.3x. Measured on 2026-12-02 on an 8 vCPU worker, same image, same packages,
# same flag, timing the whole install and not just the solve, order alternated
# so a warm CDN could not favour either side: `mamba` 280s and 280s,
# `micromamba` 84s and 85s. The `mamba` in this image is the old Python-based
# CLI; same libmamba solver, faster front end.
#
# It is not a general win, and it should not be spread to the other images
# without measuring. On the EGI lists -- 17 and 28 packages, which solve in
# seconds -- the same comparison gives 429s for `mamba` and 473s for
# `micromamba`: there the time is download and install, and the front end does
# not matter. This list is the hard one: `basemap` and `nb_conda` are
# deprecated and force a search over the ~400 packages the image already
# ships, which is exactly the case a faster front end helps.
#
# The binary is pinned by version and checksum: `latest` would make the build
# depend on the day it ran, which is the problem this file already has too much
# of.
# Into ${CONDA_DIR}/bin, not /usr/local/bin: at this point the user is
# ${NB_USER}, and /usr/local/bin is root's. ${CONDA_DIR} is the prefix the
# install writes to anyway, and it is already on PATH.
RUN curl -fsSL -o "${CONDA_DIR}/bin/micromamba" \
        https://github.com/mamba-org/micromamba-releases/releases/download/2.10.0-0/micromamba-linux-64 \
    && echo "701f39c06f8e6a670a0e186c8479b9e5c0502a2f0cda6cef65d83bdd2875e8bd  ${CONDA_DIR}/bin/micromamba" \
        | sha256sum -c - \
    && chmod +x "${CONDA_DIR}/bin/micromamba" \
    && MAMBA_ROOT_PREFIX="${CONDA_DIR}" micromamba install -p "${CONDA_DIR}" \
        --freeze-installed --channel conda-forge -y -q \
        rdflib \
        prov \
        graphviz \
        pydot \
        lxml \
        geojson \
        pydap \
        xarray \
        cartopy \
        ipyleaflet \
        nbgitpuller \
        basemap \
        xgboost \
        lightgbm \
        catboost \
        netcdf4 \
        aiohttp \
        graph-tool \
        scikit-learn \
        scikit-mobility \
        dask-jobqueue \
        fs \
        rasterio \
        contextily \
        nb_conda \
        pyophidia \
	# bring dash extension hopefully
	dash \
	jupyter-server-proxy \
        backports.tarfile \
    && conda clean -tipy \
    && conda clean --all

# Two packages that exist for the children, not for this image.
#
# `backports.tarfile` is what setuptools 71 and later import on Python 3.10
# (`from backports import tarfile`). The children run `pip install tensorflow`,
# which upgrades setuptools from the 67.7.2 this image ships to 84.x, and then
# `mamba` -- a Python program that imports conda, which imports setuptools --
# dies with `ImportError: cannot import name 'tarfile' from 'backports'`. The
# image's own setuptools does not need it; the one pip installs does. It is in
# the conda list above because it is a new package and `--freeze-installed`
# allows those: measured, it adds exactly one package and changes nothing.
#
# `typing-extensions` is here for a different reason. torch requires `>=4.10`
# and this image has 4.6.2, so pip goes looking for it on
# `download.pytorch.org/whl/cpu`, whose `typing-extensions` page serves a wheel
# whose metadata says `typing_extensions`; pip discards it as inconsistent,
# falls back to the sdist, and the sdist needs `flit_core`, which that index
# does not have. Satisfying the requirement here means pip never looks. It is
# pip and not conda because `--freeze-installed` refuses to *change* an
# installed package -- measured: "typing-extensions is not installable because
# it conflicts with any installable versions previously reported".
RUN pip install --no-cache-dir shortid "typing-extensions>=4.10"

WORKDIR "${HOME}"
