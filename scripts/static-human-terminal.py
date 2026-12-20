#!/usr/bin/env python3
"""Create an offline Human Terminal from the exact Workbench-owned Lexicon.
No network, install hooks, runtime shell, or server. Does not modify Workbench.
"""
import argparse
import html
import subprocess
from pathlib import Path

PIN = "f9b80da9f34be8d28001f7206295dc22bba38f67"
SOURCE = "static_workbench/web/living-lexicon.js"

def build(repo, output):
    repo = Path(repo).expanduser().resolve(strict=True)
    if not repo.is_dir():
        raise ValueError("Choose your local static-workbench checkout.")
    script = subprocess.run(
        ["git", "-C", str(repo), "show", PIN + ":" + SOURCE],
        check=True, capture_output=True, text=True, encoding="utf-8"
    ).stdout
    if "window.LivingLexicon=api" not in script:
        raise ValueError("Pinned module is missing its expected browser export.")
    if "</script" in script.lower():
        raise ValueError("Unexpected script terminator in pinned module.")
    page = """<!doctype html>
<html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Human Terminal</title>
<style>
:root{color-scheme:dark}body{font:16px system-ui;background:#151719;color:#eee;max-width:760px;margin:8vh auto;padding:20px}
h1{font-size:2rem}textarea{width:100%;box-sizing:border-box;padding:12px;border-radius:10px;min-height:84px}
button,select,input{font:inherit;margin:6px;padding:8px;max-width:100%}button{cursor:pointer}button:disabled{opacity:.5;cursor:default}
label{display:block;margin:12px 0}pre{white-space:pre-wrap;overflow-wrap:anywhere}#lexicon{margin-top:22px}p{line-height:1.45}
</style><main><h1>human terminal.</h1>
<label for="intent">What’s happening, or what are you trying to do?</label><textarea id="intent" placeholder="I think I’ve got the same photos in here twice."></textarea>
<section id="lexicon" aria-label="Next useful step"></section>
<small>Source: Static Workbench / pinned Living Lexicon. Files stay local.</small></main>
<script>""" + script + """</script>
<script>window.LivingLexicon.mount(document.getElementById('lexicon'),document.getElementById('intent'));</script></html>"""
    output = Path(output).expanduser()
    with output.open("x", encoding="utf-8") as handle:
        handle.write(page)
    return output.resolve()

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--workbench", default=str(Path(__file__).resolve().parents[2] / "static-workbench"))
    p.add_argument("--out", default="human-terminal.html")
    args = p.parse_args()
    try:
        print(build(args.workbench, args.out))
    except (OSError, ValueError, subprocess.CalledProcessError) as err:
        p.exit(2, "Cannot build: " + str(err) + "\n")

if __name__ == "__main__":
    main()
