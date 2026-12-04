# quay.io/jupyter/datascience-notebook@sha256:14379f24c840f27375e3a4b29a9fa55e449633ac85c9cf3806ca62d11e5603ec 
# is python3.11
FROM quay.io/jupyter/datascience-notebook@sha256:14379f24c840f27375e3a4b29a9fa55e449633ac85c9cf3806ca62d11e5603ec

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

RUN pip install --no-cache-dir shortid

# `micromamba` instead of `mamba`: same libmamba solver, faster front end.
# Here the solve is almost the whole build -- 63 minutes of 66 -- and
# micromamba does it in 51. Measured on 2026-12-02 on a GitHub runner, same
# image, same list, `--dry-run` so the number is the solve and not the
# download: `mamba` 3775s, `micromamba` 3055s.
#
# The binary is pinned by version and checksum: `latest` would make the build
# depend on the day it ran.
RUN curl -fsSL -o "${CONDA_DIR}/bin/micromamba" \
        https://github.com/mamba-org/micromamba-releases/releases/download/2.10.0-0/micromamba-linux-64 \
    && echo "701f39c06f8e6a670a0e186c8479b9e5c0502a2f0cda6cef65d83bdd2875e8bd  ${CONDA_DIR}/bin/micromamba" \
        | sha256sum -c - \
    && chmod +x "${CONDA_DIR}/bin/micromamba" \
    && MAMBA_ROOT_PREFIX="${CONDA_DIR}" micromamba install -p "${CONDA_DIR}" -y -q \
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
        r-plotly \
        r-gdata \
        r-rpostgres \
        r-geojsonio \
        r-rlang  \
        r-rcpp \
        r-vctrs \
        r-pillar \
        r-magrittr \
        r-fansi \
        r-crayon \
        r-cli \
        r-dbi \
        r-cpp11 \
        r-bh \
        r-tibble \
        r-hms \
        r-jsonlite \
        r-zip \
        udunits2  \
        r-rgdal \
        r-pastecs \
        r-factominer \
        r-ggpubr \
    && conda clean -tipy

RUN Rscript  -e "remotes::install_github('eblondel/geoflow', \
                 dependencies = c('Depends', 'Imports'))"

RUN Rscript  -e "install.packages(\
		 c('geometa', \
		   'ggplot2', \
		   'xts', \
		   'reshape2', \
		   'lubridate', \
		   'stats', \
		   'plyr', \
		   'dplyr', \
		   'RColorBrewer', \
		   'viridis', \
		   'parallel', \
		   'doParallel', \
		   'foreach', \
		   'knitr', \
		   'remotes', \
		   'mgcv', \
		   'seacarb', \
                   'ows4R', \
                   'geonapi', \
                   'geosapi', \
                   'raster', \
                   'virtualspecies', \
                   'abind', \
                   'feather', \
                   'reticulate', \
                   'mvrsquared', \
                   'RPostgreSQL', \
                   'Shinybusy', \
                   'TropFishR', \
		   'solrad'), \
                    repos = c('http://cran.r-project.org'))"

RUN Rscript  -e "remotes::install_github('lifewatch/lwdataexplorer', \
                 dependencies = c('Depends', 'Imports'))"

RUN pip install --no-cache-dir \
        import_ipynb \
        nbresuse \
	git+https://github.com/supsi-dacd-isaac/mbtr.git
