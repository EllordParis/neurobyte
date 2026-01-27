from __future__ import annotations

import ast
from dataclasses import dataclass
from pathlib import Path
import re

from neurobyte.nb import Cell, read_ipynb_cells


@dataclass
class AuditIssue:
    code: str
    message: str
    cell_index: int | None = None
    severity: str = "warning"  # "warning", "error", "info"


def check_execution_order(cells: list[Cell]) -> list[AuditIssue]:
    """
    Check if code cells were executed in sequential order.
    Returns issues if a later cell has a smaller execution count than a previous one.
    """
    issues: list[AuditIssue] = []
    last_exec_count = -1
    last_cell_index = -1

    for cell in cells:
        if cell.cell_type != "code" or cell.execution_count is None:
            continue
        
        current_count = int(cell.execution_count)
        
        if last_exec_count != -1 and current_count < last_exec_count:
            issues.append(
                AuditIssue(
                    code="E001",
                    message=f"Execution order violation: Cell {cell.index} (count {current_count}) "
                    f"run before previous Cell {last_cell_index} (count {last_exec_count}).",
                    cell_index=cell.index,
                    severity="warning",
                )
            )
        
        last_exec_count = current_count
        last_cell_index = cell.index

    return issues


def check_imports(cells: list[Cell]) -> list[AuditIssue]:
    """
    Basic static analysis to check for unused top-level imports.
    This merges all code into one block to simulate the notebook scope.
    """
    code_map = {c.index: c.content for c in cells if c.cell_type == "code"}
    if not code_map:
        return []

    full_code = "\n".join(code_map.values())
    
    try:
        tree = ast.parse(full_code)
    except SyntaxError:
        return []

    imports_defined = set()
    names_used = set()

    for node in ast.walk(tree):
        if isinstance(node, (ast.Import, ast.ImportFrom)):
            for alias in node.names:
                name = alias.asname or alias.name
                imports_defined.add(name.split(".")[0])
        elif isinstance(node, ast.Name):
            if isinstance(node.ctx, ast.Load):
                names_used.add(node.id)

    unused = imports_defined - names_used
    
    issues: list[AuditIssue] = []
    if unused:
        sorted_unused = sorted(list(unused))
        issues.append(
            AuditIssue(
                code="I001",
                message=f"Potentially unused imports: {', '.join(sorted_unused)}",
                cell_index=None,
                severity="info",
            )
        )
    
    return issues


def check_performance_antipatterns(cells: list[Cell]) -> list[AuditIssue]:
    """Check for common performance anti-patterns."""
    issues: list[AuditIssue] = []
    
    for cell in cells:
        if cell.cell_type != "code":
            continue
            
        try:
            tree = ast.parse(cell.content)
        except SyntaxError:
            continue

        for node in ast.walk(tree):
            if isinstance(node, ast.For):
                if isinstance(node.iter, ast.Call):
                    if isinstance(node.iter.func, ast.Attribute):
                        attr_name = node.iter.func.attr
                        if attr_name in ("iterrows", "itertuples"):
                            issues.append(
                                AuditIssue(
                                    code="P001",
                                    message=f"Detected iteration using `{attr_name}`. Consider vectorization or `.apply()`.",
                                    cell_index=cell.index,
                                    severity="warning",
                                )
                            )
    return issues


def check_reproducibility(cells: list[Cell]) -> list[AuditIssue]:
    """Check for non-reproducible patterns like pip install or absolute paths."""
    issues: list[AuditIssue] = []
    abs_path_pattern = re.compile(r"['\"](/Users/|/home/|C:\\|D:\\)")

    for cell in cells:
        if cell.cell_type != "code":
            continue

        # Check for pip install / system calls
        lines = cell.content.splitlines()
        for line in lines:
            stripped = line.strip()
            if stripped.startswith("!pip") or stripped.startswith("%pip"):
                issues.append(AuditIssue(
                    code="R001",
                    message="Detected package installation (`pip`). Move dependencies to requirements.txt.",
                    cell_index=cell.index,
                    severity="warning"
                ))
                break # One warning per cell is enough
        
        # Check for absolute paths
        if abs_path_pattern.search(cell.content):
            issues.append(AuditIssue(
                code="R002",
                message="Detected hardcoded absolute path. Use relative paths for portability.",
                cell_index=cell.index,
                severity="warning"
            ))

    return issues


def check_complexity(cells: list[Cell]) -> list[AuditIssue]:
    """Check for high cyclomatic complexity (simplified)."""
    issues: list[AuditIssue] = []
    
    for cell in cells:
        if cell.cell_type != "code":
            continue
            
        try:
            tree = ast.parse(cell.content)
        except SyntaxError:
            continue
            
        complexity = 1
        for node in ast.walk(tree):
            if isinstance(node, (ast.If, ast.For, ast.While, ast.ExceptHandler, ast.With, ast.Assert)):
                complexity += 1
            elif isinstance(node, ast.BoolOp):
                complexity += len(node.values) - 1
                
        if complexity > 10:
             issues.append(AuditIssue(
                code="C001",
                message=f"High cyclomatic complexity ({complexity}). Consider refactoring into functions.",
                cell_index=cell.index,
                severity="info"
            ))

    return issues


def check_output_size(cells: list[Cell]) -> list[AuditIssue]:
    """Check for massive outputs that clog context windows."""
    issues: list[AuditIssue] = []
    MAX_OUTPUT_CHARS = 5000
    
    for cell in cells:
        if not cell.outputs:
            continue
            
        total_chars = 0
        for output in cell.outputs:
            # Check text outputs
            if "text" in output:
                # stream output
                 total_chars += len(str(output.get("text", "")))
            elif "data" in output:
                # execute_result or display_data
                data = output.get("data", {})
                if "text/plain" in data:
                    total_chars += len(str(data["text/plain"]))
        
        if total_chars > MAX_OUTPUT_CHARS:
             issues.append(AuditIssue(
                code="S001",
                message=f"Large output detected ({total_chars} chars). Consider clearing output or using --strip-outputs.",
                cell_index=cell.index,
                severity="warning"
            ))
            
    return issues



def check_secrets(cells: list[Cell]) -> list[AuditIssue]:
    """Check for potential hardcoded secrets."""
    import re
    issues: list[AuditIssue] = []
    
    SECRET_PATTERNS = [
        re.compile(r"(?i)(api[_-]?key|secret|token|password)\s*=\s*['\"].+?['\"]"),
        re.compile(r"-----BEGIN [A-Z]+ PRIVATE KEY-----"),
    ]

    for cell in cells:
        if cell.cell_type != "code":
            continue
            
        for pat in SECRET_PATTERNS:
            if pat.search(cell.content):
                issues.append(AuditIssue(
                    code="S002",
                    message="Potential secret detected (api_key/token/password).",
                    cell_index=cell.index,
                    severity="error"
                ))
                break 

    return issues

def audit_notebook(path: Path) -> list[AuditIssue]:
    """Run all audit checks on a notebook."""
    try:
        cells = read_ipynb_cells(path, include_markdown=False)
    except Exception as e:
        return [AuditIssue(code="F001", message=f"Failed to read notebook: {e}")]

    all_issues = []
    all_issues.extend(check_execution_order(cells))
    all_issues.extend(check_imports(cells))
    all_issues.extend(check_performance_antipatterns(cells))
    all_issues.extend(check_reproducibility(cells))
    all_issues.extend(check_complexity(cells))
    all_issues.extend(check_output_size(cells))
    all_issues.extend(check_secrets(cells))
    
    return all_issues
