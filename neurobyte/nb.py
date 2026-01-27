from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import nbformat

try:
    from IPython import get_ipython  # type: ignore[import-not-found]
except Exception:  # pragma: no cover
    get_ipython = None  # type: ignore[assignment]


@dataclass
class Cell:
    """Represents a notebook cell with type and content."""

    cell_type: str  # "code" or "markdown"
    content: str
    index: int  # 1-indexed position in original notebook
    execution_count: int | None = None
    outputs: list[dict] | None = None  # Raw output objects


def read_ipynb_cells(
    path: Path,
    *,
    include_markdown: bool = False,
    cell_indices: list[int] | None = None,
) -> list[Cell]:
    """
    Read cells from a notebook.

    Args:
        path: Path to .ipynb file
        include_markdown: If True, include markdown cells
        cell_indices: If provided, only include cells at these 1-indexed positions
    """
    nb = nbformat.read(path, as_version=4)
    cells: list[Cell] = []
    idx = 0

    for cell in nb.cells:
        cell_type = cell.get("cell_type", "")
        src = str(cell.get("source") or "").rstrip()

        if not src:
            continue

        if cell_type == "code":
            idx += 1
            if cell_indices is None or idx in cell_indices:
                exec_count = cell.get("execution_count")
                outputs = cell.get("outputs", [])
                cells.append(
                    Cell(
                        cell_type="code",
                        content=src,
                        index=idx,
                        execution_count=exec_count,
                        outputs=outputs,
                    )
                )
        elif cell_type == "markdown" and include_markdown:
            idx += 1
            if cell_indices is None or idx in cell_indices:
                cells.append(Cell(cell_type="markdown", content=src, index=idx))

    return cells


def read_ipynb_code_cells(
    path: Path,
    *,
    max_cells: int | None = None,
) -> list[str]:
    """Legacy function for backward compatibility."""
    cells = read_ipynb_cells(path, include_markdown=False)
    code_only = [c.content for c in cells if c.cell_type == "code"]
    if max_cells is not None:
        return code_only[:max_cells]
    return code_only


def read_ipython_code_cells(*, max_cells: int | None = None) -> list[str]:
    """
    Pull recent inputs from IPython history.

    This is best-effort. Some environments don't store all history.
    """
    if get_ipython is None:
        raise RuntimeError(
            "IPython is not available. "
            "Install neurobyte[ipython] or use export_notebook()."
        )

    ip = get_ipython()
    if ip is None or not hasattr(ip, "history_manager"):
        raise RuntimeError("No active IPython session found.")

    inputs: list[str] = []
    # (session, line, input) tuples
    for _session, _line, text in ip.history_manager.get_range():  # type: ignore[attr-defined]
        t = (text or "").rstrip()
        if t and not t.startswith("%") and not t.startswith("!"):
            inputs.append(t)

    if max_cells is not None:
        return inputs[-max_cells:]
    return inputs
