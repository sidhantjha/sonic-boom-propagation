"""Reproduce or validate the complete LM1021 study."""

import argparse
from pathlib import Path
import shutil
import subprocess
import sys
from time import perf_counter
from uuid import uuid4


ROOT = Path(__file__).resolve().parent
REGRESSIONS = ("check_setup.py", "check_model.py", "check_solver.py")
STUDIES = ("check_convergence.py", "check_aircraft.py", "check_optimization.py")


def run(workspace, *args, required=True):
    start = perf_counter()
    print(f"Running {' '.join(args)}", flush=True)
    result = subprocess.run([sys.executable, *args], cwd=workspace, check=required)
    print(f"  {perf_counter()-start:.2f} s, exit {result.returncode}", flush=True)
    return result.returncode == 0


def publish(workspace):
    from studies.audit import MANIFEST, generated_files

    targets = [*generated_files(), MANIFEST]
    backup = workspace / "backup"
    backup.mkdir()
    changed = []
    try:
        for index, target in enumerate(targets):
            target.parent.mkdir(parents=True, exist_ok=True)
            old = backup / str(index) if target.exists() else None
            if old is not None:
                shutil.copyfile(target, old)
            (workspace / target.relative_to(ROOT)).replace(target)
            changed.append((target, old))
    except OSError:
        for target, old in reversed(changed):
            if old is None:
                target.unlink()
            else:
                old.replace(target)
        raise


def execute(check, force):
    start = perf_counter()
    if check:
        run(ROOT, "-m", "studies.audit", "--check")

    workspace = ROOT / f".project-build-{uuid4().hex}"
    workspace.mkdir()
    try:
        for name in (*REGRESSIONS, *STUDIES, "run_all.py", "config.py", "requirements.txt"):
            shutil.copyfile(ROOT / name, workspace / name)
        for name in ("src", "studies", "data"):
            shutil.copytree(ROOT / name, workspace / name, ignore=shutil.ignore_patterns("__pycache__"))
        if not force and (ROOT / "results").is_dir():
            ignore = shutil.ignore_patterns(".phase5_cache") if check else None
            shutil.copytree(ROOT / "results", workspace / "results", ignore=ignore)
        for name in ("docs", "results/figures", "results/tables"):
            (workspace / name).mkdir(parents=True, exist_ok=True)

        for script in REGRESSIONS:
            run(workspace, script)
        for script in STUDIES:
            if check:
                run(workspace, script)
            elif force or not run(workspace, script, required=False):
                run(workspace, script, "--full")
        if not check:
            run(workspace, "-m", "studies.audit")
            run(workspace, "-m", "studies.audit", "--check")
            publish(workspace)
            cache = workspace / "results" / "tables" / ".phase5_cache"
            if cache.is_dir():
                try:
                    shutil.copytree(cache, ROOT / cache.relative_to(workspace), dirs_exist_ok=True)
                except OSError as error:
                    print(f"Optional cache copy skipped ({error}).", flush=True)
    finally:
        if workspace.resolve().parent == ROOT:
            shutil.rmtree(workspace)
    print(f"PASS complete project {'validation' if check else 'generation'} in "
          f"{perf_counter()-start:.2f} s.", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--check", action="store_true", help="validate saved results and run inexpensive regressions")
    modes.add_argument("--force", action="store_true", help="recompute all studies without the integration cache")
    args = parser.parse_args()
    try:
        execute(args.check, args.force)
    except (OSError, subprocess.CalledProcessError) as error:
        parser.exit(1, f"Project pipeline failed ({error}).\n")


if __name__ == "__main__":
    main()
