# 2026-10-26
# hub-6.2.0
# julia-1.13.4
# lab-4.6.7
# notebook-7.6.6
# python-3.14.10
# r-4.5.3
# ubuntu-26.04
FROM quay.io/jupyter/datascience-notebook@sha256:6d96950fea138c48cf72ab09612ef401ada3a042fe27498f560f66615ff6a3b1 AS base

# The `*-no-pip.yml` files are what we ask for. The `*.pins` files are what
# the last build installed, one package per line, and are what the build
# installs from. To change a package, edit the yml, rebuild, and write the
# new pins from the build log.

USER root

RUN sed -i 's|http://archive.ubuntu.com/ubuntu/|https://snapshot.ubuntu.com/ubuntu/20261214T000000Z/|g; s|http://security.ubuntu.com/ubuntu/|https://snapshot.ubuntu.com/ubuntu/20261214T000000Z/|g' /etc/apt/sources.list.d/ubuntu.sources \
    && apt-get -o Acquire::Retries=5 update \
    && apt-get -o Acquire::Retries=5 install --no-install-recommends -y \
        less=668-1build1 \
        graphviz=14.1.2-1ubuntu1 \
        vim=2:9.1.2141-1ubuntu4.10 \
        openssh-client=1:10.2p1-2ubuntu3.8 \
    && apt-get clean \
    && rm -rf /var/lib/apt/lists/*

RUN curl https://raw.githubusercontent.com/kadwanev/retry/20997c7712a4d70c7243c536ab7cc119c18060d9/retry \
         -o /usr/local/bin/retry && chmod +x /usr/local/bin/retry

USER $NB_UID

COPY --chown=$NB_UID:$NB_GID base.pins /tmp/base.pins
COPY --chown=$NB_UID:$NB_GID base-pip.txt /tmp/base-pip.txt

RUN mamba install -y $(tr '\n' ' ' < /tmp/base.pins) \
    && pip install --no-cache-dir -r /tmp/base-pip.txt \
    && mamba clean --all -f -y \
    && fix-permissions "${CONDA_DIR}" \
    && fix-permissions "/home/${NB_USER}" \
    && rm /tmp/base.pins /tmp/base-pip.txt

COPY --chown=$NB_UID:$NB_GID overrides.json /opt/conda/share/jupyter/lab/settings/

# adds system-wide setting for rstudio to use wget instead libcurl
RUN echo 'options(download.file.method = "wget")' >> /opt/conda/lib/R/etc/Rprofile.site

# This is a potential future feature initialization for conda-switcher
# to ignore specified packages when managing environments
#
# XXX: Requires CONDA_SWITCHER_BLACKLIST=1 for activation
# COPY conda-switcher-pip-blacklist.txt /opt/conda/etc/jupyter/conda-switcher-pip-blacklist.txt
# RUN chmod 644 ${CONDA_PREFIX}/etc/jupyter/conda-switcher-pip-blacklist.txt

RUN rmdir work

#
# Octave and RStudio additions
#
FROM base AS full-base

USER root

RUN apt-get -o Acquire::Retries=5 update \
    # Octave
    && apt-get -o Acquire::Retries=5 install --install-recommends -y \
        octave=11.1.0-3 octave-signal=1.4.7-1build1 gnuplot=6.0.2+dfsg1-2ubuntu2 \
    # RStudio
    && apt-get -o Acquire::Retries=5 install -y gdebi-core=0.9.5.8 \
    && wget -q https://download2.rstudio.org/server/jammy/amd64/rstudio-server-2026.10.1-239-amd64.deb \
    && gdebi -n rstudio-server-2026.10.1-239-amd64.deb \
    && rm rstudio-server-2026.10.1-239-amd64.deb \
    && apt-get remove -y gdebi \
    && apt-get clean \
    && rm -rf /var/lib/apt/lists/*

USER $NB_UID

COPY --chown=$NB_UID:$NB_GID full-base.pins /tmp/full-base.pins
COPY --chown=$NB_UID:$NB_GID full-base-pip.txt /tmp/full-base-pip.txt


RUN mamba install -y $(tr '\n' ' ' < /tmp/full-base.pins) \
    && pip install --no-cache-dir -r /tmp/full-base-pip.txt \
    && mamba clean --all -f -y \
    && fix-permissions "${CONDA_DIR}" \
    && fix-permissions "/home/${NB_USER}" \
    && rm /tmp/full-base.pins /tmp/full-base-pip.txt

#
# SINGLE USER EGI
#
FROM full-base AS single-user

COPY --chown=$NB_UID:$NB_GID single-user.pins /tmp/single-user.pins
COPY --chown=$NB_UID:$NB_GID single-user-pip.txt /tmp/single-user-pip.txt


RUN mamba install -y $(tr '\n' ' ' < /tmp/single-user.pins) \
    && pip install --no-cache-dir -r /tmp/single-user-pip.txt \
    && mamba clean --all -f -y \
    && fix-permissions "${CONDA_DIR}" \
    && fix-permissions "/home/${NB_USER}" \
    && rm /tmp/single-user.pins /tmp/single-user-pip.txt

RUN jupyter lab build

#
# SINGLE USER EOSC
#
FROM full-base AS single-user-eosc

COPY --chown=$NB_UID:$NB_GID single-user-eosc.pins /tmp/single-user-eosc.pins
COPY --chown=$NB_UID:$NB_GID single-user-eosc-pip.txt /tmp/single-user-eosc-pip.txt


RUN mamba install -y $(tr '\n' ' ' < /tmp/single-user-eosc.pins) \
    && pip install --no-cache-dir -r /tmp/single-user-eosc-pip.txt \
    && mamba clean --all -f -y \
    && fix-permissions "${CONDA_DIR}" \
    && fix-permissions "/home/${NB_USER}" \
    && rm /tmp/single-user-eosc.pins /tmp/single-user-eosc-pip.txt

# EOSC customisation
# TODO: trigger image build on changes to these files
COPY --chown=$NB_UID:$NB_GID eosc /opt/conda/share/eosc
RUN mkdir -p /opt/conda/share/jupyter/lab/settings/ \
    && ln -sf /opt/conda/share/eosc/overrides.json /opt/conda/share/jupyter/lab/settings/overrides.json

RUN jupyter lab build

# brew
USER root
RUN useradd -m -s /bin/bash linuxbrew
USER linuxbrew
RUN /bin/bash -c "HOME=/home/linuxbrew $(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/6096e4c85b4908be92dafd6e9a49633622a0003e/install.sh)"
USER root
RUN chmod 777 /home/linuxbrew && chown -R "$NB_UID" /home/linuxbrew/.linuxbrew

USER $NB_UID
ENV PATH="/home/linuxbrew/.linuxbrew/bin:${PATH}"

# Turn off brew analytics
RUN brew analytics off

#
# SINGLE USER AI
#
FROM base AS single-user-ai

COPY --chown=$NB_UID:$NB_GID single-user-ai-pip.txt /tmp/single-user-ai-pip.txt
COPY --chown=$NB_UID:$NB_GID single-user-ai-constraints.txt /tmp/single-user-ai-constraints.txt

RUN pip install --no-cache-dir -c /tmp/single-user-ai-constraints.txt -r /tmp/single-user-ai-pip.txt \
    && fix-permissions "${CONDA_DIR}" \
    && fix-permissions "/home/${NB_USER}" \
    && rm /tmp/single-user-ai-pip.txt /tmp/single-user-ai-constraints.txt

RUN jupyter lab build
