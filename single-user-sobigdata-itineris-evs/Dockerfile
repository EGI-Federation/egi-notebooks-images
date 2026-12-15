#  ITINERIS EV (see #27742)

FROM quay.io/jupyter/datascience-notebook@sha256:4b93f99fc05b7a4d2318bc1a25ca36083132bb9dfdf280c2e7edd7f6a3075a11

USER root

RUN sed -i 's|http://archive.ubuntu.com/ubuntu/|https://snapshot.ubuntu.com/ubuntu/20261214T000000Z/|g; s|http://security.ubuntu.com/ubuntu/|https://snapshot.ubuntu.com/ubuntu/20261214T000000Z/|g' /etc/apt/sources.list.d/ubuntu.sources \
    && apt-get -o Acquire::Retries=5 update && \
    apt-get -o Acquire::Retries=5 install -y \
        jq=1.7.1-3ubuntu0.24.04.3 \
        libjq-dev=1.7.1-3ubuntu0.24.04.3 \
        libxml2-dev=2.9.14+dfsg-1.3ubuntu3.10 \
        librdf0-dev=1.0.17-3.1ubuntu3 \
        libsecret-1-dev=0.21.4-1build3

USER $NB_UID

# The environment is written down in `environment.pins`, one package per line,
# and installed from there.
#
# Without it this list is a trap. With `mamba` it ran 1h54m on a GitHub runner
# and died with SIGABRT; with `micromamba` it solved in 6m03s on 2026-12-03 and
# then died the same way on 2026-12-09, after 2h27m. The solver runs out of
# memory, and because the command is quiet it prints nothing for hours before
# it does.
#
# With the pins there is nothing left to search. They are the environment of
# the last image that built (sha-de34cbc, 2026-12-04), read back from it.
#
# Not in the list, and why: `geodata`, `terra`, `zen4R` and `ReLTER` are
# installed from CRAN below; `pkg-config`, `sf`, `V8` and `MODIStsp` are not
# needed.
#
# The binary is pinned by version and checksum: `latest` would make the build
# depend on the day it ran.
COPY environment.pins /tmp/environment.pins

RUN curl -fsSL -o "${CONDA_DIR}/bin/micromamba" \
        https://github.com/mamba-org/micromamba-releases/releases/download/2.10.0-0/micromamba-linux-64 \
    && echo "701f39c06f8e6a670a0e186c8479b9e5c0502a2f0cda6cef65d83bdd2875e8bd  ${CONDA_DIR}/bin/micromamba" \
        | sha256sum -c - \
    && chmod +x "${CONDA_DIR}/bin/micromamba" \
    && MAMBA_ROOT_PREFIX="${CONDA_DIR}" micromamba install -p "${CONDA_DIR}" --channel conda-forge -y \
        $(tr '\n' ' ' < /tmp/environment.pins) \
    && conda clean -tipy \
    && conda clean --all

ENV LIB_DIR='/usr/lib/x86_64-linux-gnu'
ENV INCLUDE_DIR='/usr/include -I/usr/include/raptor2 -I/usr/include/rasqal -I/usr/include/x86_64-linux-gnu'
ENV LIBRARY_PATH='/usr/lib/x86_64-linux-gnu'

RUN Rscript -e "install.packages(\
                c('geodata',\
                  'zen4R'), \
                   repos = c('https://packagemanager.posit.co/cran/2026-12-14'))"

ENV PROJ_LIB=/opt/conda/share/proj

RUN Rscript -e "install.packages(\
                c('terra'), \
                repos = c('https://packagemanager.posit.co/cran/2026-12-14'))"

RUN Rscript -e "download.file('https://ropensci.r-universe.dev/src/contrib/ReLTER_3.1.2.tar.gz?sha256=c26480f9d1733529759dc387d8724c542cc9d4a3ad6149dbffc5aaf92bb9202b&file=/ReLTER_3.1.2.tar.gz', '/tmp/ReLTER.tar.gz'); install.packages('/tmp/ReLTER.tar.gz', repos = NULL, type = 'source')"

# -------------------------------
# JupyterLab extensions
# -------------------------------
COPY constraints.txt /tmp/constraints.txt
RUN pip install --no-cache-dir -c /tmp/constraints.txt jupyterlab-topbar
RUN jupyter labextension disable @jupyterlab/filebrowser-extension:share-file