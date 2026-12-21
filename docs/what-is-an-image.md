# What an image is

An _image_ here is a container image that JupyterHub starts for one user. It
carries a Python, usually a Julia and an R, a pile of scientific libraries, and
a Jupyter kernel. When you open a notebook and pick a "server option", you are
choosing one of these.

A few are not notebooks at all: the **sidecars** run next to a notebook to
mount a WebDAV share or an Oneclient filesystem. They are built the same way.

## Where they go

Everything is pushed to Docker Hub under `eginotebooks/`:

```text
eginotebooks/single-user-d4science:next
```

The deployments pull from there. The registry is recorded per image in
`build/images.yml`, so moving one somewhere else is a one-line change. A build
publishes `sha-<short>`, `latest` and `next`; `stable` is promoted by hand. See
[How a build runs](how-a-build-runs.md).

## Two families, one base

There used to be two independent bases, `base` and `d4science-base`, with
different upstream pins and different Python versions. PR #330 (2026-11-18)
deleted `base/Dockerfile` and folded it into the first stage of
`single-user/Dockerfile`, so there is one base left.

```mermaid
flowchart LR
  subgraph EGI["EGI family — one file, five stages"]
    EB["single-user/Dockerfile<br/>stage base<br/>Python 3.13"]
    EF["stage full-base<br/>octave + RStudio"]
    EI["three published targets:<br/>single-user, -eosc, -ai"]
    EB --> EF --> EI
  end
  subgraph D4S["D4Science family"]
    DB["d4science-base/Dockerfile<br/>Python 3.10"]
    DI["children: FROM eginotebooks/d4science-base"]
    DB --> DI
  end
```

`base` and `full-base` are intermediate stages: they are not published, and
nothing outside the file builds on them. The three published images are three
`--target`s cut from the same file.

## The rest

- **D4Science children** — `single-user-d4science` and its relatives, built
  `FROM eginotebooks/d4science-base`.
- **Upstream-based** — a handful start from a Jupyter image directly and ignore
  our base: `single-user-dkrz-wps`, `-pluto-d4science`,
  `-pytorch-notebook-gpu-sm70`, `-d4science-jericocore`, `-d4science-sofia-taf`,
  `-sobigdata-itineris-evs`.
- **Ecological Restoration Lab** — five demonstrator images under
  `single-user-ecologicalrestorationlab/`.
- **Sidecars** — `d4science-storage`, `oneclient-sidecar`, `webdav-sidecar`,
  `webdav-rclone-sidecar`.

---

[Index](../README.md) · [What exists →](what-exists.md)
