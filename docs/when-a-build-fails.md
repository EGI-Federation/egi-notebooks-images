# When a build fails

Most failures are not in the workflow. The workflow tells you _which_ image and
_which_ step; the cause is usually inside the image, and usually one of these.

## The job ends with no conclusion at all

No error, no failed step, just "the hosted runner lost communication with the
server". That is the runner running out of disk and being killed. Look for
`No space left on device` in the annotation, not in the log — there is no log.

The image is probably fine. Build it locally against the same base to confirm,
then either shrink it or mark it `build: remote`. See
[Building locally](building-locally.md).

## `mamba` stops working after a `pip install`

```text
ImportError: cannot import name 'tarfile' from 'backports'
```

`mamba` is a Python program: it imports `conda`, which imports `setuptools`.
A `pip install` that upgrades `setuptools` past 71 makes it need
`backports.tarfile` on Python 3.10, and if that is missing, `mamba` cannot
start. The image's own `setuptools` never needed it; the one pip installs does.

The base ships `backports.tarfile` for this reason. If you add a new base, keep
it.

## `pip` cannot find a package that obviously exists

```text
ERROR: Could not find a version that satisfies the requirement flit_core<4,>=3.11
```

Check whether the step passes `--index-url`. That **replaces** PyPI rather than
adding to it, so build-time dependencies cannot be found. `--extra-index-url`
adds instead.

## A dependency installed from `master` moved on

```text
ERROR: Package 'owslib' requires a different Python: 3.10.11 not in '>=3.12'
```

`pip` does not fall back to an older version when the requirement is
`requires-python` — it stops. Pin the last release that still declares your
Python. The same happens with a dependency range: `argopy` 1.3 wants
`xarray>=2025.7` and 1.2 wants `xarray<2024.3`, so an image with `xarray`
2024.7.0 can use neither without moving something else.

## A command that used to exist does not

```text
The following arguments were not expected: bash init
```

`mamba update --all` upgrades `mamba` itself. In 2.x, `mamba init` became
`mamba shell init`. `conda init bash` does the same thing and is stable.

## The build is slow and nothing is happening

A conda solve with no bound can run for hours and then be killed for memory.
`--freeze-installed` is what makes it finite: it adds what is missing and leaves
the rest alone. Measured on `d4science-base`: `mamba install` ran 4h05m on a
16 GB runner and was then killed by the OOM killer; the same list with
`--freeze-installed` solved in 62 seconds.

## Nothing was built, and you expected something

The plan is derived from the diff. A change to a file inside a build context
only counts if the Dockerfile `COPY`s it — editing a test notebook builds
nothing, which is right, but it also means the tests do not run. Touch the
Dockerfile, or run the workflow by hand with `image: <id>`.

---

[← Adding an image](adding-an-image.md) · [Index](../README.md)
