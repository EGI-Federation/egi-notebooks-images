#!/usr/bin/env python3
"""Work out which images a change affects.

The build workflows used to decide this from a hand-maintained list: one
`images:` block per workflow, plus a special case for the base. A list like
that drifts, and it cannot express the one relation that actually matters --
which image is built FROM which. It got it wrong: `single-user-panosc` was
listed under `base/Dockerfile` while its Dockerfile starts from
`jupyter/minimal-notebook`, so a change to `base` rebuilt it for nothing.

That relation is already written down, in the Dockerfiles:

    ARG BASE_IMAGE=eginotebooks/base:latest
    FROM $BASE_IMAGE

So this script reads the Dockerfiles instead of a list. `build/images.yml`
says only what exists -- name, Dockerfile, registry, build arguments -- and
the edges are derived from the `FROM` lines. Change a Dockerfile and you get
that image plus everything built on top of it, transitively.

Multi-stage is handled in both of its meanings:

  * a stage alias (`FROM x AS base`, later `FROM base`) is not a dependency
    on the image called `base` -- it is the same build, so it is skipped;
  * a Dockerfile that yields several images via `--target` is several entries
    in the manifest pointing at the same file, so a change to the file
    rebuilds all of them.

A change inside an image's build context rebuilds it, but only if the
Dockerfile actually reads that path -- see `context_sources()`. Without that,
editing a test notebook rebuilt three 5 GB images for nothing, which is the
same sin as the hand-written list this replaces.

Usage:
    yq -o=json build/images.yml | build/graph.py --changed-from origin/master
    yq -o=json build/images.yml | build/graph.py --changed-file base/Dockerfile
    yq -o=json build/images.yml | build/graph.py --check

`--check` compares the manifest with the directory and exits non-zero if they
disagree, which is what the inventory workflow wants.
"""

import argparse
import json
import os
import re
import subprocess
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# The manifest is a build input, not just an inventory: see `main()`.
MANIFEST = "build/images.yml"

# `FROM image`, `FROM image AS stage`, `FROM --platform=x image`
FROM_RE = re.compile(
    r"^\s*FROM\s+(?:--\S+\s+)*(?P<ref>\S+)(?:\s+[Aa][Ss]\s+(?P<stage>\S+))?"
)
ARG_RE = re.compile(r"^\s*ARG\s+(?P<name>[A-Za-z_][A-Za-z0-9_]*)(?:=(?P<default>.*))?$")
COPY_RE = re.compile(r"^\s*(?:COPY|ADD)\s+(?P<rest>.*)$")


def strip_ref(ref):
    """`quay.io/jupyter/base:tag@sha256:...` -> `quay.io/jupyter/base`."""
    ref = ref.split("@")[0]
    head, _, last = ref.rpartition("/")
    name = last.split(":")[0]
    return f"{head}/{name}" if head else name


def last_component(ref):
    """`quay.io/jupyter/base:tag` -> `base`, the name without a registry."""
    return strip_ref(ref).rpartition("/")[2]


def parse_dockerfile(path):
    """Return (parents, stages) for one Dockerfile.

    `parents` are the image references this file builds on, with ARG defaults
    already substituted. `stages` are the aliases declared in this file, which
    must not be mistaken for images.
    """
    args = {}
    parents = []
    stages = set()

    with open(path, encoding="utf-8", errors="replace") as fh:
        for line in fh:
            line = line.split("#", 1)[0]
            m = ARG_RE.match(line)
            if m and m.group("default") is not None:
                args[m.group("name")] = m.group("default").strip().strip('"').strip("'")
                continue
            m = FROM_RE.match(line)
            if not m:
                continue
            ref = m.group("ref")
            # `FROM $BASE_IMAGE` / `FROM ${BASE_IMAGE}` -> the ARG default
            ref = re.sub(
                r"\$\{?([A-Za-z_][A-Za-z0-9_]*)\}?",
                lambda v: args.get(v.group(1), v.group(0)),
                ref,
            )
            if m.group("stage"):
                stages.add(m.group("stage"))
            parents.append(ref)

    # A reference that is a stage alias of this same file is not a dependency.
    parents = [p for p in parents if p not in stages]
    return parents, stages


def load_manifest(path):
    """The `images:` list of a manifest file, as JSON."""
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)["images"]


def resolve_parent(ref, by_full, by_name):
    """Map a FROM reference to a manifest id, or None if it is upstream."""
    full = strip_ref(ref)
    if full in by_full:
        return by_full[full]
    name = last_component(ref)
    if name in by_name:
        if len(by_name[name]) > 1:
            sys.exit(
                f"ambiguous: '{ref}' matches several manifest entries named "
                f"'{name}' ({', '.join(by_name[name])}). Give them distinct "
                f"registries or reference them by full name."
            )
        return by_name[name][0]
    return None


def build_graph(images):
    """Return (parents, children), both keyed by manifest id."""
    by_full = {f"{i['registry']}/{i['name']}": i["id"] for i in images}
    by_name = {}
    for i in images:
        by_name.setdefault(i["name"], []).append(i["id"])

    parents = {}
    for i in images:
        path = os.path.join(REPO, i["dockerfile"])
        if not os.path.exists(path):
            sys.exit(f"manifest lists {i['id']} but {i['dockerfile']} does not exist")
        refs, _ = parse_dockerfile(path)
        found = []
        for ref in refs:
            pid = resolve_parent(ref, by_full, by_name)
            if pid and pid != i["id"] and pid not in found:
                found.append(pid)
        parents[i["id"]] = found

    children = {i["id"]: [] for i in images}
    for child, ps in parents.items():
        for p in ps:
            children[p].append(child)

    return parents, children


def context_sources(path):
    """Which paths of the build context this Dockerfile actually reads.

    Returns a set of relative paths, or None for "anything in the context".

    None is the safe answer, and it is returned whenever the question cannot
    be answered exactly: a source with a glob, a source with a variable in it
    (`julia/${julia_version}/...`, which resolves differently per variant), or
    a `--from=` that points at another stage. The asymmetry is deliberate --
    missing a rebuild leaves a stale image in production, an extra rebuild
    only costs a runner.

    An empty set is a real answer: a Dockerfile with no COPY and no ADD reads
    nothing from its context, so nothing in the directory can affect it.
    `single-user-d4science/Dockerfile` is like that, and it shares its
    directory with `Dockerfile.next`, whose `pinned` and `requirements.lock`
    used to rebuild it for nothing.
    """
    with open(path, encoding="utf-8", errors="replace") as fh:
        text = fh.read()
    # A COPY split over three lines is one instruction; join it back.
    text = re.sub(r"\\[ \t]*\n[ \t]*", " ", text)

    sources = set()
    for line in text.splitlines():
        line = line.split("#", 1)[0]
        m = COPY_RE.match(line)
        if not m:
            continue
        rest = m.group("rest")
        if "--from" in rest:
            return None
        # Drop the flags (--chown=..., --chmod=...); what is left is
        # `source... destination`.
        parts = [p for p in rest.split() if not p.startswith("--")]
        if len(parts) < 2:
            continue
        for src in parts[:-1]:
            if src.startswith(("http://", "https://", "git@")):
                continue  # ADD from a URL: not a path in the context
            if src in (".", "./"):
                return None  # the whole context
            if any(c in src for c in "*?[$"):
                return None
            sources.add(src.rstrip("/"))
    return sources


def registry_host(registry):
    """`registry.egi.eu/vo/x` -> `registry.egi.eu`; `eginotebooks` -> `docker.io`.

    A registry is a host when its first path component has a dot or a port.
    `eginotebooks` is a Docker Hub namespace, and Docker Hub is the default
    the login action already knows about.
    """
    head = registry.split("/")[0]
    return head if ("." in head or ":" in head) else "docker.io"


def context_of(image):
    """The build context: the Dockerfile's directory unless the manifest says."""
    return image.get("context") or os.path.dirname(image["dockerfile"]) or "."


def reads(image, path, dockerfiles, sources):
    """Does this image's build read `path`?

    `sources` caches `context_sources()` per Dockerfile, because the same file
    is asked about once per changed path.
    """
    ctx = context_of(image)
    if ctx == "." or not path.startswith(ctx + "/"):
        return False
    # A Dockerfile of another image in the same directory is that image's
    # business, not this one's. `single-user-d4science/` holds both
    # `Dockerfile` and `Dockerfile.next`.
    if path in dockerfiles:
        return False
    if image["dockerfile"] not in sources:
        sources[image["dockerfile"]] = context_sources(
            os.path.join(REPO, image["dockerfile"])
        )
    srcs = sources[image["dockerfile"]]
    if srcs is None:
        return True
    rel = path[len(ctx) + 1 :]
    return any(rel == s or rel.startswith(s + "/") for s in srcs)


def affected(changed, images, children):
    """Directly affected images, then everything built on top of them."""
    dockerfiles = {}
    for i in images:
        dockerfiles.setdefault(i["dockerfile"], []).append(i["id"])
    sources = {}
    direct = set()

    for path in changed:
        # `removeprefix`, not `lstrip`: `lstrip("./")` strips a character set,
        # so `.github/x` would become `github/x`.
        path = path.removeprefix("./")
        if path in dockerfiles:
            direct.update(dockerfiles[path])
            continue
        for i in images:
            if reads(i, path, dockerfiles, sources):
                direct.add(i["id"])

    out = set(direct)
    queue = list(direct)
    while queue:
        for child in children.get(queue.pop(), []):
            if child not in out:
                out.add(child)
                queue.append(child)
    return out


def with_ancestors(ids, parents, published):
    """Everything in `ids`, plus the ancestors that have to be built for them.

    A child cannot be built without its parent, but the parent does not always
    have to be built: if it is published, the child builds FROM the registry
    and the parent is only in the plan when it changed itself. An image that is
    not published -- `unpublished: true` in the manifest -- has to be built in
    the same run, because there is nothing to pull.

    `d4science-base` was the only one until 2026-12-03, when it was published;
    the field stays for the next image that needs it.
    """
    out = set(ids)
    queue = list(ids)
    while queue:
        for p in parents.get(queue.pop(), []):
            if p in out or p in published:
                continue
            out.add(p)
            queue.append(p)
    return out


def topo(ids, parents):
    """Parents before children, so a stage can be built in order."""
    order, seen = [], set()

    def visit(n):
        if n in seen:
            return
        seen.add(n)
        for p in parents.get(n, []):
            if p in ids:
                visit(p)
        order.append(n)

    for n in sorted(ids):
        visit(n)
    return order


def stages_of(ids, parents):
    """Group into levels: level 0 has no parent inside the set, and so on."""
    level = {}

    def depth(n):
        if n in level:
            return level[n]
        ps = [p for p in parents.get(n, []) if p in ids]
        level[n] = 0 if not ps else 1 + max(depth(p) for p in ps)
        return level[n]

    for n in ids:
        depth(n)
    out = []
    for d in range(max(level.values()) + 1 if level else 0):
        out.append(sorted(n for n in ids if level[n] == d))
    return out


def changed_from(ref):
    """Paths changed since `ref`, deletions excluded."""
    out = subprocess.run(
        ["git", "-C", REPO, "diff", "--name-only", "--diff-filter=d", ref],
        capture_output=True,
        text=True,
        check=True,
    )
    return [line for line in out.stdout.splitlines() if line]


def check(images):
    """The manifest and the directory must agree, in both directions."""
    on_disk = set()
    for root, dirs, files in os.walk(REPO):
        dirs[:] = [d for d in dirs if d not in (".git", "parked")]
        for f in files:
            if f.startswith("Dockerfile"):
                on_disk.add(os.path.relpath(os.path.join(root, f), REPO))

    listed = {i["dockerfile"] for i in images}
    status = 0

    for path in sorted(on_disk - listed):
        print(f"::error::{path} exists but is not in build/images.yml", file=sys.stderr)
        print("  add it, or move it to parked/", file=sys.stderr)
        status = 1
    for path in sorted(listed - on_disk):
        print(
            f"::error::build/images.yml lists {path}, which does not exist",
            file=sys.stderr,
        )
        status = 1

    if not status:
        print(f"{len(listed)} images, manifest and directory agree")
    return status


def entry(n, by_id, parents, runner, targets):
    """One image, as the workflow consumes it."""
    i = by_id[n]
    e = {
        "id": n,
        "name": i["name"],
        "registry": i["registry"],
        "registry_host": registry_host(i["registry"]),
        "dockerfile": i["dockerfile"],
        "context": context_of(i),
    }
    if i.get("args"):
        e["args"] = i["args"]
        # docker/build-push-action wants `KEY=value` lines, not JSON.
        e["args_lines"] = "\n".join(f"{k}={v}" for k, v in i["args"].items())
    if i.get("target"):
        e["target"] = i["target"]
    # If the parent is being rebuilt in this same run, the child must be
    # built on the fresh parent, not on whatever `:latest` happens to be.
    # The workflow appends the run's tag to this. `runner`, not `build`:
    # a parent this workflow does not build has no fresh image to point
    # at, and a child cannot be built on one.
    fresh = [p for p in parents[n] if p in runner]
    if fresh:
        p = by_id[fresh[0]]
        e["base_image"] = f"{p['registry']}/{p['name']}"
        # On a pull request nothing is pushed, so the child cannot pull
        # the parent from the registry. The workflow uses this to fetch
        # the parent as an artifact instead.
        e["base_id"] = p["id"]
    elif parents[n]:
        # The parent is not in this run, so the child builds from the
        # published one. A tag would move under it -- `latest` is pushed on
        # every change to the base -- so the manifest records a digest. A
        # parent without one is a defect, not a reason to fall back to a
        # moving tag.
        for name in parents[n]:
            parent = by_id[name]
            if parent.get("digest"):
                e["base_image"] = (
                    f"{parent['registry']}/{parent['name']}@{parent['digest']}"
                )
                break
        else:
            raise SystemExit(
                "%s is built FROM %s, which is not in this run and records no "
                "digest. Add `digest:` to its entry in build/images.yml."
                % (n, ", ".join(parents[n]))
            )
    # Tests to run against the built image. Defaults to the context's
    # `tests/`, and to `none` when there is no such directory: most
    # images have none, and `docker run -v` on a path that does not exist
    # creates it, so the step would pass without testing anything.
    # `none` is also spelled out in the manifest where a directory is
    # shared with another image and the tests there are not this one's.
    if "tests" in i:
        e["tests"] = i["tests"]
    else:
        default = f"{context_of(i)}/tests"
        e["tests"] = default if os.path.isdir(os.path.join(REPO, default)) else "none"
    # Cache scope for `type=gha`. Keyed on the Dockerfile, not the image,
    # so the three targets cut from `single-user/Dockerfile` share the
    # cache of the two expensive stages they have in common.
    e["cache_scope"] = re.sub(r"[^A-Za-z0-9_.-]", "-", i["dockerfile"])
    # `mode=max` exports every intermediate stage. That is what lets the
    # three targets of `single-user/Dockerfile` share the two expensive
    # stages they have in common, and it is wasted work for a Dockerfile
    # that yields one image: exporting every layer of a 5 GB base is most
    # of the build time.
    e["cache_mode"] = "max" if targets[i["dockerfile"]] > 1 else "min"
    return e


def targets_of(images):
    """How many published images each Dockerfile yields."""
    out = {}
    for i in images:
        out[i["dockerfile"]] = out.get(i["dockerfile"], 0) + 1
    return out


def split_first_stage(stages, entries):
    """Stage 0 as two lists: what stage 1 is built on, and the rest.

    Stage 1 waits for its own parent, not for the whole of stage 0, so the
    workflow builds the two as separate jobs and a child does not queue behind
    an unrelated 40-minute build: `single-user-d4science` needs
    `d4science-base`, not `single-user-ai`.

    `needs_handoff` is the same fact from the other side -- this image has to
    travel to the next stage as an artifact -- and it is narrower than "has
    children": a child that is not in this run needs no artifact.
    """
    first = stages[0] if stages else []
    second = stages[1] if len(stages) > 1 else []
    needed = {entries[n].get("base_id") for n in second} - {None}
    for n in entries:
        entries[n]["needs_handoff"] = n in needed
    return (
        [entries[n] for n in first if n in needed],
        [entries[n] for n in first if n not in needed],
    )


def plan(build, images, parents, explicit=frozenset()):
    """The JSON the workflow consumes: what to build, and in which stage."""
    by_id = {i["id"]: i for i in images}

    # A parked image is not built by the change-driven path. Naming it with
    # `--image` is an instruction rather than a change, so it is built: that is
    # how a parked image is fished back for an update without editing the
    # manifest first.
    parked = [n for n in build if by_id[n].get("parked") and n not in explicit]
    buildable = [n for n in build if n not in parked]
    remote = [n for n in buildable if by_id[n].get("build") == "remote"]
    runner = [n for n in buildable if by_id[n].get("build") != "remote"]

    ordered = topo(runner, parents)
    stages = stages_of(set(runner), parents)

    # How many published images one Dockerfile yields. More than one means it
    # has intermediate stages the targets share, which is what `mode=max`
    # exports; for a single image there is nothing to share.
    targets = targets_of(images)

    entries = {n: entry(n, by_id, parents, runner, targets) for n in ordered + remote}
    stage0_parents, stage0_leaves = split_first_stage(stages, entries)

    return {
        "build": sorted(build),
        "runner": [entries[n] for n in ordered],
        "remote": [entries[n] for n in remote],
        "parked": parked,
        "stages": [[entries[n] for n in s] for s in stages],
        "stage0_parents": stage0_parents,
        "stage0_leaves": stage0_leaves,
        "matrix": {"image": [entries[n] for n in ordered]},
    }


def select(args, images, children):
    """What the change touches: the named images, or what the diff affects."""
    by_id = {i["id"]: i for i in images}

    if args.image:
        # Naming an image builds that image, not everything built on it: it is
        # how a new image is built without touching a file, and how a rebuild
        # is forced after a registry problem. `all` is every image.
        for n in args.image:
            if n != "all" and n not in by_id:
                sys.exit(f"no image '{n}' in the manifest")
        return [], set(by_id) if "all" in args.image else set(args.image)

    changed = list(args.changed_file)
    if args.changed_from:
        changed += changed_from(args.changed_from)
    if not changed:
        sys.exit("nothing to do: pass --changed-from, --changed-file or --image")

    # The manifest is a build input like any Dockerfile: an entry's `args`,
    # `target`, `context` or `registry` can change without a Dockerfile
    # changing, and `parked:`/`build: remote` can be flipped. There is no way
    # to tell which images such an edit affects, so it affects all of them.
    if MANIFEST in changed or (args.manifest and args.manifest in changed):
        return changed, set(by_id)
    return changed, affected(changed, images, children)


def main():
    """Read the manifest, work out the plan, print it as JSON."""
    ap = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    ap.add_argument("--manifest", help="manifest as JSON (default: read stdin)")
    ap.add_argument("--changed-from", help="git ref to diff against")
    ap.add_argument(
        "--changed-file", action="append", default=[], help="a changed path, repeatable"
    )
    ap.add_argument(
        "--check",
        action="store_true",
        help="compare the manifest with the directory and exit",
    )
    ap.add_argument(
        "--image",
        action="append",
        default=[],
        help="build this image id and its descendants, ignoring the diff; "
        "`all` for every image",
    )
    ap.add_argument("--explain", action="store_true", help="print the graph to stderr")
    args = ap.parse_args()

    if args.manifest:
        images = load_manifest(args.manifest)
    else:
        images = json.load(sys.stdin)["images"]

    if args.check:
        return check(images)

    parents, children = build_graph(images)

    if args.explain:
        for i in images:
            ps = parents[i["id"]]
            print(
                f"{i['id']:45s} <- {', '.join(ps) if ps else '(upstream)'}",
                file=sys.stderr,
            )

    changed, hit = select(args, images, children)

    # `hit` is what the change touches; `build` is what has to be built for
    # those to be buildable at all. A parked image is not built, so it does
    # not drag its parents into the plan; it stays in `build` so the workflow
    # can say it was skipped and why -- unless it was named explicitly, in
    # which case it is built and does need its parents. A published parent is
    # not built either: the child pulls it.
    by_id = {i["id"]: i for i in images}
    published = {i["id"] for i in images if not i.get("unpublished")}
    explicit = set(args.image) - {"all"}
    wanted = {n for n in hit if n in explicit or not by_id[n].get("parked")}
    build = with_ancestors(wanted, parents, published) | (hit - wanted)

    result = {
        "changed": changed,
        "affected": sorted(hit),
        **plan(build, images, parents, explicit),
    }
    json.dump(result, sys.stdout, indent=2)
    print()
    return 0


if __name__ == "__main__":
    sys.exit(main())
