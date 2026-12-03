# Adding an image

Two files, in this order.

## 1. The Dockerfile

Put it in its own directory, named after the image:

```text
single-user-mything/Dockerfile
```

If it is built on our base, say so in a way the graph can read:

```dockerfile
ARG BASE_IMAGE=eginotebooks/d4science-base:latest
FROM $BASE_IMAGE
```

The default must be the base the build actually uses. The workflow overrides it,
but the graph reads the default — if they disagree, the edge is invisible and a
change to the base leaves your image stale.

## 2. The entry

```yaml
- id: single-user-mything
  name: single-user-mything
  registry: eginnotebooks
  dockerfile: single-user-mything/Dockerfile
```

That is the minimum. Add `target:` if the Dockerfile yields several images,
`args:` for build arguments, `tests:` for a directory of notebooks to run
against the result.

## 3. Push

The push that adds the Dockerfile builds it, because a new file is in the
changed set. Nothing else to do.

## The case that catches people

Adding an entry for a Dockerfile that **already exists** — un-parking an image,
or a second `--target` of an existing file — builds nothing on its own. The
manifest is not an input to any image, so no image changed.

Run the workflow by hand instead: _Build images_ → _Run workflow_ →
`image: <id>`.

## Tests

If the image's directory has a `tests/`, the notebooks and `.sh` files in it are
run against the built image. If it has none, the entry gets `tests: none` and no
test step runs — `docker run -v` on a path that does not exist creates it, so
the alternative was a step that mounted an empty directory and reported success.

Name the directory explicitly when it is shared: the three targets of
`single-user/Dockerfile` each have their own under `single-user/tests/<target>/`,
because the default would be `single-user/tests`, which holds no notebooks.

---

[← Building locally](building-locally.md) · [Index](../README.md) · [When a build fails →](when-a-build-fails.md)
