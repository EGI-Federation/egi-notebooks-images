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

# Back on `mamba`. `micromamba` was faster on this list when it was measured
# on 2026-12-02 -- 3055s against 3775s -- but on 2026-12-04 it did not finish
# in five hours, twice, while `mamba` had done the same list in 1h05m twice.
#
# The list is the problem, not the front end. `r-rgdal` wants `libgdal <3.9`
# and the base has 3.9, so the solver has to walk a large downgrade cascade,
# and how long that takes depends on the day the build runs. Pinning the list
# is the fix; until then, the solver that has finished before is the one to
# keep.
RUN mamba install -y -q \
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
