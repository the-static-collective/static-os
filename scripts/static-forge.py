#!/usr/bin/env python3
"""FREE FORGE / WORLD SEED 001: offline capture, verification and reconstruction.

Only local paths are admitted. No checkout, execution, peer trust, or automatic
selection of an authoritative ref occurs during recovery.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile

SCHEMA = "static-os/world-seed/1"
HEX = re.compile(r"[0-9a-f]{64}\Z")
ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9._/-]{0,199}\Z")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def git(cwd, *args):
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    env.update(GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull,
               GIT_NO_REPLACE_OBJECTS="1", GIT_NO_LAZY_FETCH="1",
               GIT_TERMINAL_PROMPT="0")
    p = subprocess.run(
        ["git", "-c", "protocol.allow=never", "-c", "protocol.file.allow=always",
         "-c", "core.hooksPath=" + os.devnull, "-C", str(cwd), *args],
        env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
        encoding="utf-8", errors="strict")
    if p.returncode:
        raise ValueError("git " + args[0] + ": " + p.stderr.strip())
    return p.stdout.strip()


def digest(path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def refs(cwd):
    out = git(cwd, "for-each-ref", "--format=%(objectname) %(refname)")
    return dict((name, oid) for oid, name in
                (line.split(" ", 1) for line in out.splitlines()))


def bundle_refs(cwd, bundle):
    out = git(cwd, "bundle", "list-heads", str(bundle))
    return dict((name, oid) for oid, name in
                (line.split(" ", 1) for line in out.splitlines()))


def write_json(path, obj):
    with path.open("x", encoding="utf-8") as f:
        json.dump(obj, f, sort_keys=True, indent=2)
        f.write("\n")


def init_bare(path, fmt):
    git(path.parent, "init", "--bare", "--object-format=" + fmt, str(path))


def capture(source, destination, identity):
    require(ID.fullmatch(identity), "invalid declared repository identity")
    source, destination = Path(source).resolve(), Path(destination).resolve()
    require(source.is_dir(), "source must be a local repository directory")
    require(not destination.is_relative_to(source), "seed must be outside source")
    require(git(source, "rev-parse", "--is-shallow-repository") == "false",
            "shallow source: obtain full history before capture")
    fmt = git(source, "rev-parse", "--show-object-format")
    require(fmt in ("sha1", "sha256"), "unsupported Git object format")
    before = refs(source)
    require(bool(before), "empty repository has no recoverable refs")
    git(source, "fsck", "--full", "--no-reflogs")
    destination.mkdir(parents=False, exist_ok=False)
    bundle = destination / "history.bundle"
    git(source, "bundle", "create", str(bundle), "--all")
    heads = bundle_refs(source, bundle)
    require({k: v for k, v in heads.items() if k != "HEAD"} == before == refs(source),
            "source refs changed during capture or bundle omitted refs")
    seed = {
        "schema": SCHEMA, "repository": identity, "object_format": fmt,
        "bundle": "history.bundle", "sha256": digest(bundle),
        "bytes": bundle.stat().st_size, "refs": heads,
        "scope": "reachable Git objects only; identity declared, not authenticated"
    }
    write_json(destination / "world-seed.json", seed)
    verify(destination)
    return seed


def verify(directory):
    directory = Path(directory).resolve()
    seed = json.loads((directory / "world-seed.json").read_text(encoding="utf-8"))
    require(isinstance(seed, dict) and seed.get("schema") == SCHEMA, "seed schema")
    require(isinstance(seed.get("repository"), str) and ID.fullmatch(seed["repository"]),
            "invalid declared identity")
    require(seed.get("object_format") in ("sha1", "sha256"), "object format")
    require(seed.get("bundle") == "history.bundle", "unexpected artifact path")
    require(isinstance(seed.get("sha256"), str) and HEX.fullmatch(seed["sha256"]),
            "invalid digest")
    bundle = directory / "history.bundle"
    require(bundle.is_file() and not bundle.is_symlink(), "missing or linked bundle")
    require(type(seed.get("bytes")) is int and bundle.stat().st_size == seed["bytes"],
            "size mismatch")
    require(digest(bundle) == seed["sha256"], "SHA-256 mismatch")
    with tempfile.TemporaryDirectory(prefix="static-forge-verify-") as td:
        bare = Path(td) / "verify.git"
        init_bare(bare, seed["object_format"])
        git(bare, "bundle", "verify", str(bundle))
        actual = bundle_refs(bare, bundle)
        require(actual and actual == seed.get("refs"), "ref inventory mismatch")
        require(all(k == "HEAD" or k.startswith("refs/") for k in actual),
                "unexpected ref name")
        git(bare, "fetch", "--no-tags", "--no-write-fetch-head", str(bundle),
            "+refs/*:refs/witnesses/verify/*")
        expected = {"refs/witnesses/verify/" + k[5:]: v
                    for k, v in actual.items() if k.startswith("refs/")}
        require(expected and refs(bare) == expected, "verified refs did not restore")
        git(bare, "fsck", "--full", "--no-reflogs")
    return seed


def inventory(directories):
    require(bool(directories), "at least one seed required")
    seeds = [verify(d) for d in directories]
    identities = sorted({s["repository"] for s in seeds})
    groups = {}
    for identity in identities:
        witnesses = [s for s in seeds if s["repository"] == identity]
        names = sorted({r for s in witnesses for r in s["refs"]})
        comparisons = {}
        for name in names:
            values = sorted({s["refs"][name] for s in witnesses if name in s["refs"]})
            absent = sorted({s["sha256"] for s in witnesses if name not in s["refs"]})
            comparisons[name] = {"observed": values, "absent_from": absent,
                                 "conflict": len(values) > 1}
        groups[identity] = {"witnesses": sorted({s["sha256"] for s in witnesses}),
                            "refs": comparisons}
    return {"status": "HOLD", "authority": "none", "repositories": groups,
            "gap_limit": "absence among supplied witnesses is not proof of global absence"}


def reconstruct(directories, destination):
    directories = [Path(d).resolve() for d in directories]
    seeds = [verify(d) for d in directories]
    require(seeds and len({s["repository"] for s in seeds}) == 1,
            "reconstruct one declared repository identity at a time")
    require(len({s["object_format"] for s in seeds}) == 1, "mixed object formats")
    destination = Path(destination).resolve()
    require(not any(destination.is_relative_to(d) for d in directories),
            "reconstruction must be outside seeds")
    require(not destination.exists(), "destination already exists")
    init_bare(destination, seeds[0]["object_format"])
    expected = {}
    for directory, seed in zip(directories, seeds):
        prefix = "refs/witnesses/" + seed["sha256"] + "/"
        git(destination, "fetch", "--no-tags", "--no-write-fetch-head",
            str(directory / "history.bundle"), "+refs/*:" + prefix + "*")
        expected.update({prefix + k[5:]: v for k, v in seed["refs"].items()
                         if k.startswith("refs/")})
    require(refs(destination) == expected, "reconstructed ref mismatch")
    git(destination, "fsck", "--full", "--no-reflogs")
    report = inventory(directories)
    report["reconstruction"] = "verified witness refs; no canonical branch selected"
    write_json(destination / "forge-reconstruction.json", report)
    return report


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="command", required=True)
    c = sub.add_parser("capture")
    c.add_argument("source")
    c.add_argument("destination")
    c.add_argument("--identity", required=True)
    v = sub.add_parser("verify")
    v.add_argument("seed")
    i = sub.add_parser("inventory")
    i.add_argument("seeds", nargs="+")
    r = sub.add_parser("reconstruct")
    r.add_argument("destination")
    r.add_argument("seeds", nargs="+")
    args = p.parse_args(argv)
    try:
        if args.command == "capture":
            result = capture(args.source, args.destination, args.identity)
        elif args.command == "verify":
            result = verify(args.seed)
        elif args.command == "inventory":
            result = inventory(args.seeds)
        else:
            result = reconstruct(args.seeds, args.destination)
        print(json.dumps(result, indent=2, sort_keys=True))
        return 0
    except (ValueError, OSError, KeyError, TypeError, AttributeError) as exc:
        print("HOLD: " + str(exc), file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
