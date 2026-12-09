# What to build, and why

One workflow builds every image. It used to be one workflow per family, each
with a hand-written list of Dockerfiles, and the list was the problem: it
drifted, and it could not express the relation that actually matters — which
image is built `FROM` which. It got that wrong. `single-user-r-d4science` was
listed under `d4science-base` while its Dockerfile starts from an upstream
digest, so a change to the base rebuilt it for nothing.

So the list is gone. `images.yml` says **what exists** — a name, a Dockerfile,
a registry, the build arguments — and `graph.py` reads the `FROM` lines and
works out the rest: change a Dockerfile and you get that image plus everything
built on top of it, transitively.

```bash
yq -o=json build/images.yml | build/graph.py --check
yq -o=json build/images.yml | build/graph.py --changed-from origin/master
yq -o=json build/images.yml | build/graph.py --changed-file d4science-base/Dockerfile
```

`--check` compares the manifest with the directory and exits non-zero if they
disagree, in either direction: a Dockerfile nobody listed is an image nobody
builds, and that is how `single-user-sobigdata` went unbuilt for two years.

## The edges come from the Dockerfiles

The relation is already written down:

```dockerfile
ARG BASE_IMAGE=eginotebooks/d4science-base:latest
FROM $BASE_IMAGE
```

`graph.py` resolves `$BASE_IMAGE` against the manifest, so the `ARG` default has
to be the base the build actually uses. Two images declared
`eginotebooks/base:latest` while the workflow injected the d4science base; the
published image was never the one the Dockerfile described, and the graph could
not see the edge.

Multi-stage is handled in both of its meanings:

- a stage alias (`FROM x AS base`, later `FROM base`) is not a dependency on an
  image called `base` — it is the same build, so it is skipped;
- a Dockerfile that yields several images via `--target` is several entries in
  the manifest pointing at the same file, so a change to the file rebuilds all
  of them.

Both are in use. Since #330 the whole EGI family is one file,
`single-user/Dockerfile`, with five stages and three published targets:

```dockerfile
FROM quay.io/jupyter/datascience-notebook:4aa9f4159aaf AS base
FROM base AS full-base
FROM full-base AS single-user
FROM full-base AS single-user-eosc
FROM base AS single-user-ai
```

`base` and `full-base` are intermediate: they are not published and nothing
outside the file builds on them, so they are not in the manifest. The three
targets are three entries pointing at the same Dockerfile. The context is
`single-user/`, not the repository root, and `context_of()` derives it from the
Dockerfile's directory.

## A change inside a context rebuilds only if the Dockerfile reads it

`context_sources()` parses the `COPY` and `ADD` lines and keeps only the paths
they name. Without it, editing a test notebook rebuilt three 5 GB images for
nothing, and a change to `single-user-d4science/pinned` rebuilt the
`eginotebooks` image in the same directory, which has no `COPY` at all.

When the question cannot be answered exactly — a glob, a variable in the path
(`julia/${julia_version}/…`), a `--from=` — it falls back to the whole context.
The asymmetry is deliberate: missing a rebuild leaves a stale image in
production, an extra rebuild only costs a runner.

## The workflow

`.github/workflows/images.yml` runs the graph on every push and PR and builds
what it says. Two stages, because a child needs its parent's fresh image. On a
push the parent is pushed with a `ci-<run_id>` tag and the child pulls it; on a
pull request nothing is pushed, so the parent travels as an artifact instead.
The build and the tests live in `.github/actions/build-image`, called by all
three building jobs, so they cannot drift apart.

The first stage is two jobs: `stage0` builds the images stage 1 is built on,
`stage0-leaves` builds the rest, and stage 1 waits only for the first. Without
the split a child queues behind the slowest image in the run that has nothing to
do with it — on 2026-12-02 the base finished at 11m51s and `single-user-ai` at
42m54s, and `single-user-d4science` had not started after 104 minutes.

The plan includes the ancestors of everything it builds, but only the ones that
have to be built. A child cannot be built without its parent; if the parent is
published, the child pulls it at the digest the manifest records, and the parent
is only in the plan when it changed itself. If it is not published —
`unpublished: true` in the manifest — it is built during the same run and handed
over as `ci-<run_id>`.

`d4science-base` was the only one until 2026-12-03, when it was published; the
field stays for the next image that needs it.

The graph is two levels deep today. `plan` fails loudly if it ever gets deeper,
rather than silently building a child on a stale parent.

The three targets cut from `single-user/Dockerfile` share the two expensive
stages they have in common, so the `type=gha` cache is scoped on the Dockerfile
and not on the image.

An image whose context has no `tests/` directory gets `tests: none` and no test
step runs. `docker run -v` on a path that does not exist creates it, so the
alternative was a step that mounted an empty directory and reported success.

## Images a runner cannot hold

An entry may say `build: remote`. The workflow then warns about it instead of
pretending, and it is built somewhere else. Nothing in this repository builds
those; the manifest only records that they exist and what they are built from.

## Adding an image

Add the Dockerfile and an entry in `images.yml`. The push that adds them builds
it, because the Dockerfile is new and therefore in the changed set.

Adding an entry for a Dockerfile that already exists — un-parking an image, or
a second `--target` of an existing file — builds nothing on its own, because
the manifest is not an input to any image. Run the workflow by hand instead:
_Build images_ → _Run workflow_ → `image: <id>`. `all` builds every image, and
`push` is off by default, so a manual run is a dry run unless you ask for it.
