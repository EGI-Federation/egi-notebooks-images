#  ITINERIS EV (see #27742)

FROM quay.io/jupyter/datascience-notebook:r-4.3.3

USER root

RUN apt-get update && \
    apt-get install -y jq libjq-dev libxml2-dev librdf0-dev libsecret-1-dev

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
                   repos = c('http://cran.r-project.org'))"

ENV PROJ_LIB=/opt/conda/share/proj

RUN Rscript -e "install.packages(\
                c('terra'), \
                repos = c('http://cran.r-project.org'))"

RUN Rscript -e "install.packages(\
                c('ReLTER'), \
                repos = c('https://ropensci.r-universe.dev'))"

# -------------------------------
# JupyterLab extensions
# -------------------------------
RUN pip install --no-cache-dir jupyterlab-topbar
RUN jupyter labextension disable @jupyterlab/filebrowser-extension:share-file