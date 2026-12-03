# What gets rebuilt

Change a Dockerfile and you get that image, plus everything built on top of it,
transitively. Nobody maintains that relation: `build/graph.py` reads it from the
`FROM` lines.

```dockerfile
ARG BASE_IMAGE=eginotebooks/d4science-base:latest
FROM $BASE_IMAGE
```

`graph.py` resolves `$BASE_IMAGE` against the manifest. That is why the `ARG`
default has to be the base the build actually uses — if it names something else,
the graph cannot see the edge and a change to the base leaves the child stale.

## Multi-stage, in both of its meanings

**A stage alias is not a dependency.** `FROM x AS base` followed by `FROM base`
is the same build, not a dependency on an image called `base`. It is skipped.

**Several targets of one file are several images.** `single-user/Dockerfile`
yields three published images via `--target`, so it is three entries pointing at
the same file, and a change to the file rebuilds all three.

## A change inside a context only counts if the Dockerfile reads it

`context_sources()` parses the `COPY` and `ADD` lines and keeps only the paths
they name. Without it, editing a test notebook rebuilt three 5 GB images for
nothing.

When the question cannot be answered exactly — a glob, a variable in the path,
a `--from=` — it falls back to the whole context. The asymmetry is deliberate:
missing a rebuild leaves a stale image in production, an extra rebuild only
costs a runner.

## The ancestors are in the plan only if they have to be

A child cannot be built without its parent, but the parent does not always have
to be built. If it is published, the child pulls it and the parent is only in the
plan when it changed itself. If it is not published — `unpublished: true` in the
manifest — there is nothing to pull, so it is built during the same run and handed
over.

Today that is `d4science-base` and nothing else: it is not on Docker Hub, so
every child of it drags it into the plan, and a one-line change to a child costs
a base rebuild. Publishing it is one line in the manifest: delete
`unpublished: true` and children pull it instead of rebuilding it.

A `parked` image is the other exception: it is not built, so it does not drag its
parents into the plan.

## The manifest is a build input

Editing `build/images.yml` rebuilds **everything**. An entry's `args`, `target`,
`context` or `registry` can change without any Dockerfile changing, and
`parked:` or `build: remote` can be flipped, so there is no way to tell which
images such an edit affects. It affects all of them.

## Asking the graph yourself

```bash
yq -o=json build/images.yml | python3 build/graph.py --changed-from origin/master
yq -o=json build/images.yml | python3 build/graph.py --changed-file d4science-base/Dockerfile
yq -o=json build/images.yml | python3 build/graph.py --image single-user-criticalzone
yq -o=json build/images.yml | python3 build/graph.py --explain
```

`--image` builds that image **and its ancestors**, not its descendants. `all`
builds everything. Naming a `parked` image builds it anyway: parking applies to
the automatic path, not to an explicit instruction, and that is how a parked
image is fished back for an update. The output is the JSON the workflow
consumes.

---

[← What exists](what-exists.md) · [Index](../README.md) · [How a build runs →](how-a-build-runs.md)
