# How a build runs

One workflow, `.github/workflows/images.yml`, builds every image. It runs on
every push to `master` and on every pull request.

```mermaid
flowchart LR
  P["plan<br/>graph.py"] --> S0["stage0<br/>the base"]
  S0 -->|"push: registry<br/>PR: OCI artifact"| S1["stage1<br/>the children"]
```

## Three jobs

**plan** works out what to build and prints it as a matrix. It also runs
`--check`, so a manifest that disagrees with the directory stops the run before
anything is built.

**stage0** builds the images that nothing else in the plan is built on — today,
the base.

**stage1** builds the children. It needs stage0, because a child must be built
on the parent from _this_ run, not on whatever `:latest` happens to be.

The graph is two levels deep. `plan` fails loudly if it ever gets deeper, rather
than silently building a child on a stale parent.

## How the parent reaches the child

On a push, stage0 pushes the parent with a `ci-<run_id>` tag and stage1 pulls
it. The run ID is in the tag so a child can never pick up a parent from an older
run.

On a pull request nothing is pushed, so the parent travels as an **OCI layout**
artifact instead:

```text
stage0:  --output type=oci,dest=/tmp/image.tar   →  upload artifact
stage1:  download, untar  →  --build-context parent=oci-layout:///tmp/parent/oci
                             --build-arg BASE_IMAGE=parent
```

`docker load` into the daemon is not enough: the buildx `docker-container`
driver does not look at the daemon's images, so the build that follows cannot
see them. `docker-image://` does not help either — with that driver it resolves
through the registry. `oci-layout://` is the form that works.

One constraint follows: an OCI layout must hold **exactly one tag**, or
`oci-layout://` cannot resolve it. That is why `sha-<short>` is only produced
when the build is published.

## The tags a build produces

| Tag           | When    | What it is                                                |
| ------------- | ------- | --------------------------------------------------------- |
| `ci-<run_id>` | always  | the tag the next stage builds on                          |
| `sha-<short>` | on push | the immutable identity of a published build               |
| `latest`      | on push | what a child falls back to when its parent is not rebuilt |

## One action, called twice

The build and the tests live in `.github/actions/build-image`, called by both
stages. The first version of this workflow had the same bug written twice in two
nearly identical jobs.

## Running it by hand

_Build images_ → _Run workflow_:

- `image` — empty means the normal graph, `all` means everything, an ID means
  that image and its ancestors;
- `push` — off by default, so a manual run is a dry run unless you ask.

---

[← What gets rebuilt](what-gets-rebuilt.md) · [Index](../README.md) · [Building locally →](building-locally.md)
