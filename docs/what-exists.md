# What exists

`build/images.yml` is the list of images. It says **what exists** and nothing
else: a name, a Dockerfile, a registry, the build arguments.

```yaml
- id: single-user-d4science
  name: single-user-d4science
  registry: eginotebooks
  dockerfile: single-user-d4science/Dockerfile
```

It deliberately does **not** say which image depends on which. That relation is
already written in the Dockerfiles, and repeating it is how the old lists went
wrong — see [What gets rebuilt](what-gets-rebuilt.md).

## The fields

| Field        | Meaning                                                       |
| ------------ | ------------------------------------------------------------- |
| `id`         | unique key, used in the graph and in the build matrix         |
| `name`       | image name, as it appears in another Dockerfile's `FROM`      |
| `registry`   | where it is pushed                                            |
| `dockerfile` | path, relative to the repository root                         |
| `context`    | build context; defaults to the Dockerfile's directory         |
| `args`       | `--build-arg` values                                          |
| `target`     | `--target`, for a multi-stage file that yields several images |
| `tests`      | directory of notebooks to run against the built image         |
| `build`      | `runner` (default) or `remote` — too big for a GitHub runner  |
| `parked`     | present on disk, deliberately not built; the reason goes here |

## Three states an entry can be in

**Built.** The default. A change to its Dockerfile, or to anything it is built
on, rebuilds it.

**Parked.** The directory exists but nothing builds it. The reason is written
in the entry, so the decision is visible in one place instead of being a
directory nobody remembers. Five are parked today: `single-user-sobigdata`,
`-seaclearly`, `-xaiss`, `-sobigdata-itineris`, `-pytorch-notebook-gpu-sm70`.
Naming one with `--image` builds it anyway, which is how it comes back.

**Remote.** Too big for a GitHub runner. The workflow warns about it instead of
pretending, and it is built elsewhere — see
[Building locally](building-locally.md). One today:
`single-user-sobigdata-lipari23`, at 29.6 GB.

## The manifest must agree with the directory

```bash
yq -o=json build/images.yml | python3 build/graph.py --check
```

This runs before anything is built and fails in **both** directions: a
Dockerfile nobody listed is an image nobody builds, and an entry pointing at a
file that does not exist is a build that cannot start.

The first direction is not hypothetical. `single-user-sobigdata` went unbuilt
for two years because it was missing from the list.

---

[← What an image is](what-is-an-image.md) · [Index](../README.md) · [What gets rebuilt →](what-gets-rebuilt.md)
