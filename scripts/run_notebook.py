#!/usr/bin/env python3
from __future__ import annotations

import argparse
import io
import json
import sys
import traceback
from contextlib import redirect_stdout
from pathlib import Path


def _source_to_str(source):
    if isinstance(source, list):
        return "".join(source)
    return str(source)


def execute_notebook(path: Path) -> None:
    """
    Execute a Jupyter notebook by running each code cell in sequence.

    Creates a fresh namespace (global_ns) for each notebook execution to prevent
    state leakage between notebooks when called multiple times (e.g., by
    run_all_notebooks.py). Each notebook gets an isolated execution environment.

    Note: sys.path modifications and imported modules (in sys.modules) do persist
    across calls, but this is intentional and necessary for proper imports.
    """
    nb = json.loads(path.read_text())
    cells = nb.get("cells", [])

    repo_root = Path(__file__).resolve().parents[1]
    src = repo_root / "src"
    if str(src) not in sys.path:
        sys.path.insert(0, str(src))

    # Create fresh namespace for this notebook to isolate execution state
    global_ns = {"__name__": "__main__", "__file__": str(path)}
    exec_count = 1

    for idx, cell in enumerate(cells):
        if cell.get("cell_type") != "code":
            continue

        code = _source_to_str(cell.get("source", ""))
        cell["execution_count"] = exec_count
        exec_count += 1

        stdout = io.StringIO()
        outputs = []

        try:
            with redirect_stdout(stdout):
                compiled = compile(code, f"{path.name}-cell-{idx}", "exec")
                exec(compiled, global_ns, global_ns)

            text = stdout.getvalue()
            if text:
                outputs.append({"output_type": "stream", "name": "stdout", "text": text})
        except Exception as exc:
            text = stdout.getvalue()
            if text:
                outputs.append({"output_type": "stream", "name": "stdout", "text": text})
            tb = traceback.format_exc()
            outputs.append(
                {
                    "output_type": "error",
                    "ename": type(exc).__name__,
                    "evalue": str(exc),
                    "traceback": tb.splitlines(),
                }
            )
            cell["outputs"] = outputs
            path.write_text(json.dumps(nb, indent=1))
            raise RuntimeError(f"Notebook execution failed: {path} cell {idx}\n{tb}") from exc

        cell["outputs"] = outputs

    path.write_text(json.dumps(nb, indent=1))


def main() -> None:
    parser = argparse.ArgumentParser(description="Execute a notebook without Jupyter runtime deps.")
    parser.add_argument("notebook", type=Path)
    args = parser.parse_args()

    execute_notebook(args.notebook)
    print(f"Executed notebook: {args.notebook}")


if __name__ == "__main__":
    main()
