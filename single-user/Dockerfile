# 2026-10-26
# hub-6.2.0
# julia-1.13.4
# lab-4.6.7
# notebook-7.6.6
# python-3.14.10
# r-4.5.3
# ubuntu-26.04
FROM quay.io/jupyter/datascience-notebook:8bf993244e0e AS base

USER root

RUN apt-get update \
    && apt-get install --no-install-recommends -y \
        less \
        graphviz \
        vim \
        openssh-client \
    && apt-get clean \
    && rm -rf /var/lib/apt/lists/*

RUN curl https://raw.githubusercontent.com/kadwanev/retry/master/retry \
         -o /usr/local/bin/retry && chmod +x /usr/local/bin/retry

USER $NB_UID

COPY --chown=$NB_UID:$NB_GID base-no-pip.yml /tmp/base-no-pip.yml
COPY --chown=$NB_UID:$NB_GID base-pip.yml /tmp/base-pip.yml

RUN mamba install -y -f /tmp/base-no-pip.yml \
    && mamba install -y -f /tmp/base-pip.yml \
    && mamba clean --all -f -y \
    && fix-permissions "${CONDA_DIR}" \
    && fix-permissions "/home/${NB_USER}" \
    && rm /tmp/base-no-pip.yml /tmp/base-pip.yml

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

RUN apt-get update \
    # Octave
    && apt-get install --install-recommends -y \
        octave octave-signal gnuplot \
    # RStudio
    && apt-get install -y gdebi-core \
    && wget -q https://download2.rstudio.org/server/jammy/amd64/rstudio-server-2026.10.1-239-amd64.deb \
    && gdebi -n rstudio-server-2026.10.1-239-amd64.deb \
    && rm rstudio-server-2026.10.1-239-amd64.deb \
    && apt-get remove -y gdebi \
    && apt-get clean \
    && rm -rf /var/lib/apt/lists/*

USER $NB_UID

COPY --chown=$NB_UID:$NB_GID full-base-no-pip.yml /tmp/full-base-no-pip.yml
COPY --chown=$NB_UID:$NB_GID full-base-pip.yml /tmp/full-base-pip.yml


RUN mamba install -y -f /tmp/full-base-no-pip.yml \
    && mamba install -y -f /tmp/full-base-pip.yml \
    && mamba clean --all -f -y \
    && fix-permissions "${CONDA_DIR}" \
    && fix-permissions "/home/${NB_USER}" \
    && rm /tmp/full-base-no-pip.yml /tmp/full-base-pip.yml

#
# SINGLE USER EGI
#
FROM full-base AS single-user

COPY --chown=$NB_UID:$NB_GID single-user-no-pip.yml /tmp/single-user-no-pip.yml
COPY --chown=$NB_UID:$NB_GID single-user-pip.yml /tmp/single-user-pip.yml


RUN mamba install -y -f /tmp/single-user-no-pip.yml \
    && mamba install -y -f /tmp/single-user-pip.yml \
    && mamba clean --all -f -y \
    && fix-permissions "${CONDA_DIR}" \
    && fix-permissions "/home/${NB_USER}" \
    && rm /tmp/single-user-no-pip.yml /tmp/single-user-pip.yml

RUN jupyter lab build

#
# SINGLE USER EOSC
#
FROM full-base AS single-user-eosc

COPY --chown=$NB_UID:$NB_GID single-user-eosc-no-pip.yml /tmp/single-user-eosc-no-pip.yml
COPY --chown=$NB_UID:$NB_GID single-user-eosc-pip.yml /tmp/single-user-eosc-pip.yml


RUN mamba install -y -f /tmp/single-user-eosc-no-pip.yml \
    && mamba install -y -f /tmp/single-user-eosc-pip.yml \
    && mamba clean --all -f -y \
    && fix-permissions "${CONDA_DIR}" \
    && fix-permissions "/home/${NB_USER}" \
    && rm /tmp/single-user-eosc-no-pip.yml /tmp/single-user-eosc-pip.yml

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
RUN /bin/bash -c "HOME=/home/linuxbrew $(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"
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

COPY --chown=$NB_UID:$NB_GID single-user-ai-pip.yml /tmp/single-user-ai-pip.yml

RUN mamba install -y -f /tmp/single-user-ai-pip.yml \
    && mamba clean --all -f -y \
    && fix-permissions "${CONDA_DIR}" \
    && fix-permissions "/home/${NB_USER}" \
    && rm /tmp/single-user-ai-pip.yml

RUN jupyter lab build
