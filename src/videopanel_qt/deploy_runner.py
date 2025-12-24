import subprocess
import sys
import os
from pathlib import Path
import PySide6


def main() -> int:
    """Run pyside6-deploy with the project spec file.

    Extra CLI args are forwarded to pyside6-deploy.
    """

    project_root = Path(__file__).resolve().parents[2]
    config = project_root / "pysidedeploy.spec"

    if not config.exists():
        print(f"[deploy] Missing config: {config}", file=sys.stderr)
        return 1

    scripts_dir = Path(PySide6.__file__).resolve().parent / "scripts"
    deploy_lib_dir = scripts_dir / "deploy_lib"

    if not deploy_lib_dir.exists():
        print(f"[deploy] Missing deploy_lib in {deploy_lib_dir}; upgrade PySide6 to 6.9+.", file=sys.stderr)
        return 1

    env = os.environ.copy()
    pythonpath = env.get("PYTHONPATH", "")
    env["PYTHONPATH"] = f"{scripts_dir}{os.pathsep}{pythonpath}" if pythonpath else str(scripts_dir)

    cmd = [
        sys.executable,
        "-m",
        "PySide6.scripts.deploy",
        "--config-file",
        str(config),
        *sys.argv[1:],
    ]

    try:
        return subprocess.call(cmd, env=env)
    except FileNotFoundError:
        print("[deploy] PySide6 not installed; run 'poetry install' first.", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
