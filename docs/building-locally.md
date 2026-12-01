# Building locally

The workflow is the normal path. This page is for the two cases where it is not:
you want to try a change before pushing, or the image is too big for a runner.

## One image, by hand

```bash
cd egi-notebooks-images
docker build -f single-user-criticalzone/Dockerfile \
             --build-arg BASE_IMAGE=eginotebooks/d4science-base:latest \
             -t eginotebooks/single-user-criticalzone:test .
```

The `--build-arg` matters. The `ARG BASE_IMAGE` default in the Dockerfile is
only used by a local build — the workflow always injects the base it has just
built. If the default and the injected value disagree, the graph cannot see the
edge, which is exactly the bug that left two images stale for months.

## The base first

A child needs its parent. The workflow always builds the parent in the same run
and injects it, so a local build of a child needs the base built locally first —
`:latest` on the registry is whatever the last successful base build left
behind, which is not what you are testing against:

```bash
docker build -f d4science-base/Dockerfile -t eginotebooks/d4science-base:latest .
```

That is a long build — the conda solve alone is minutes, and the whole thing is
around 12 GB.

## Images a runner cannot hold

An entry marked `build: remote` is too big for a GitHub runner. The workflow
warns about it and does not build it. Those are built on a disposable worker:

```bash
BACKEND=openstack build/remote.sh single-user-sobigdata-lipari23
```

`BACKEND=k8s` is the other option. The backend reads the same plan the workflow
reads — `build/graph.py --image <id>` — so there is still one description of
what exists.

## What "too big" means

Measured on 2026-11-25: a runner has 48 GB free after the cleanup step, and
`single-user-sobigdata-lipari23` is 29.6 GB. The build dies in the export phase
with `No space left on device`, and the runner process is killed, so the job
ends with no conclusion at all — not even an error.

The cleanup step is in `.github/actions/build-image` and removes the hosted tool
cache, boost, ghcup, swift, the Android SDK, .NET and GHC, then prunes the
images the runner ships with. Roughly 25 GB.

---

[← How a build runs](how-a-build-runs.md) · [Index](../README.md) · [Adding an image →](adding-an-image.md)
