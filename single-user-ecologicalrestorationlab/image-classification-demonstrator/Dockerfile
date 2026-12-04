# Pinned by digest: `latest` moved to Python 3.14 on 2026-12-03 and this list
# no longer solves against it. This is the digest that was `latest` before
# that: Python 3.13.18. Bumping the list to 3.14 is the other way out, and it
# is a change of its own.
FROM quay.io/jupyter/minimal-notebook@sha256:a03102ca3d8ebd96984821404d769b46a69126997ae013de2af9242765c62342 AS base

RUN mamba install --yes \
    contextily==1.6.2 \
    folium==0.19.5 \
    gdown==5.2.0 \
    geopandas==1.0.1 \
    ipython==9.3.0 \
    ipywidgets==8.1.5 \
    matplotlib==3.10.1 \
    opencv==4.11.0 \
    segment-anything==1.0.1 \
    pandas==2.3.0 \
    pillow==11.1.0 \
    pytorch==2.7.0 \
    requests==2.32.3 \
    shapely==2.1.1 \
    termcolor==3.1.0 \
    torchvision==0.22.0 \
    && pip install sqapi==0.58

