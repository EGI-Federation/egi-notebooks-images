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

# The environment is written down in `environment.pins`, one package per line,
# and installed from there.
#
# Without it this list is a trap. `r-rgdal` wants a `libgdal` older than 3.9
# and the base ships 3.9, so the solver has to walk a long chain of downgrades
# before it can say yes: 22 downgrades and 160 installs, in the end. How long
# that takes depends on the day. The same list has finished in an hour and has
# also been killed at six hours, twice, with both `mamba` and `micromamba`.
# The front end was never the problem.
#
# With the pins there is nothing left to search: 48 seconds, measured on
# 2026-12-04. The pins are the environment of the last image that built
# (sha-30a7537, 2026-12-03), read back with `conda list --explicit`.
#
# The price is that this image no longer follows its base on its own. When the
# base moves, `environment.pins` has to be regenerated from a build that
# worked, and that is a change of its own.
COPY environment.pins /tmp/environment.pins

RUN mamba install -y $(tr '\n' ' ' < /tmp/environment.pins) \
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
