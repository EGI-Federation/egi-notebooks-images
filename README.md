# egi-notebooks-images

The Dockerfiles for the images used in the EGI Notebooks service: the Jupyter
kernels a user gets when they start a notebook, plus the sidecars that run next
to them.

One workflow builds all of them. It works out what to build from the Dockerfiles
themselves, so there is no list to keep in step.

## Read this first

| Page                                             | The question it answers                               |
| ------------------------------------------------ | ----------------------------------------------------- |
| [What an image is](docs/what-is-an-image.md)     | What is in this repository, and who uses it?          |
| [What exists](docs/what-exists.md)               | How do I find out which images there are?             |
| [What gets rebuilt](docs/what-gets-rebuilt.md)   | I changed a Dockerfile — what else has to be rebuilt? |
| [How a build runs](docs/how-a-build-runs.md)     | What happens when I push?                             |
| [Building locally](docs/building-locally.md)     | How do I build one by hand, or one that is too big?   |
| [Adding an image](docs/adding-an-image.md)       | I want a new image. What do I write?                  |
| [When a build fails](docs/when-a-build-fails.md) | It broke. Which of the usual causes is this?          |

## The short version

```bash
# what exists, and does the manifest agree with the directory?
yq -o=json build/images.yml | python3 build/graph.py --check

# what would a change to this file rebuild?
yq -o=json build/images.yml | python3 build/graph.py --changed-file d4science-base/Dockerfile

# what would build this image, and its ancestors?
yq -o=json build/images.yml | python3 build/graph.py --image single-user-criticalzone
```

`build/images.yml` says **what exists**. `build/graph.py` reads the `FROM` lines
and works out **what depends on what**. `.github/workflows/images.yml` builds
what the two of them agree on.

The deeper reference — the reasoning behind each of those choices, and the
mistakes that led to them — is in [`build/README.md`](build/README.md).
