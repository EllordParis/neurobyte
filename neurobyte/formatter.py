import ast
import shutil
import subprocess
from pathlib import Path
import nbformat
from rich.console import Console
from typing import Tuple

console = Console()

def is_ruff_available() -> bool:
    return shutil.which("ruff") is not None

def format_code_snippet(code: str) -> str:
    """
    Format a code snippet using ruff via subprocess.
    Returns the formatted code. If failure, returns original.
    """
    if not code.strip():
        return code

    try:
        process = subprocess.run(
            ["ruff", "format", "-"],
            input=code,
            text=True,
            capture_output=True,
            check=False 
        )
        
        if process.returncode == 0:
            return process.stdout.rstrip()
        else:
            return code
    except Exception:
        return code

def hoist_imports_in_notebook(nb: nbformat.NotebookNode) -> bool:
    """
    Extract all imports from all code cells and move them to a new top-level cell.
    Returns True if changes were made.
    """
    all_imports = []
    
    # 1. Collect all imports and remove them from original cells
    changed = False
    
    for cell in nb.cells:
        if cell.get("cell_type") != "code":
            continue
        
        src = cell.get("source", "")
        if not src.strip():
            continue
            
        try:
            tree = ast.parse(src)
        except SyntaxError:
            continue
            
        new_body = []
        imports_in_cell = []
        
        # We need to reconstruct the code without imports.
        # This is hard to do perfectly with AST unparsing if we want to preserve comments/formatting.
        # But we format afterwards anyway? 
        # A safer approach: Split lines and check if line is an import? No, multi-line imports.
        
        # Let's rely on RedBaron or similar for robust editing? No, trying to keep deps low.
        # Fallback: AST unparse (Python 3.9+). It ruins formatting but we run ruff after.
        
        # Identify nodes to remove (Import, ImportFrom)
        # We only remove TOP LEVEL imports.
        
        # Filtering nodes
        has_imports = False
        non_import_nodes = []
        
        for node in tree.body:
            if isinstance(node, (ast.Import, ast.ImportFrom)):
                # We can't easily get the source code of the node in stdlib ast without line numbers hacking.
                # But since we have ruff, maybe rewriting source from AST is acceptable?
                # User gave us permission to "Optimize".
                imports_in_cell.append(node)
                has_imports = True
            else:
                non_import_nodes.append(node)
        
        if has_imports:
            changed = True
            # Reconstruct cell code
            if hasattr(ast, "unparse"):
                # Python 3.9+ has ast.unparse
                # Create a new module with non-import nodes
                mod = ast.Module(body=non_import_nodes, type_ignores=[])
                new_src = ast.unparse(mod)
                cell["source"] = new_src
                
                # Capture imports (as source text? Or reconstruct?)
                # We should reconstruct imports to normalise them.
                mod_imp = ast.Module(body=imports_in_cell, type_ignores=[])
                all_imports.append(ast.unparse(mod_imp))
            else:
                # Fallback for <3.9 if any (but we require 3.9+).
                pass

    if not changed:
        return False
        
    # 2. Create new import cell
    if all_imports:
        # Deduplicate? lines
        # But imports might depend on order? usually not, but maybe.
        # Let's keep order of appearance.
        final_import_block = "\n".join(all_imports)
        
        # Format the import block
        final_import_block = format_code_snippet(final_import_block)
        
        # Insert at top
        new_cell = nbformat.v4.new_code_cell(final_import_block)
        nb.cells.insert(0, new_cell)
        return True

    return False

def format_notebook_file(path: Path, hoist_imports: bool = False) -> bool:
    """
    Format code cells in a notebook in-place.
    Returns True if changes were made.
    """
    if not is_ruff_available():
        raise RuntimeError("Ruff is not installed or not in PATH. Please install it with `pip install ruff`.")

    try:
        nb = nbformat.read(path, as_version=4)
    except Exception as e:
        console.print(f"[red]Failed to read {path}: {e}[/red]")
        return False

    changed = False
    
    if hoist_imports:
        if hoist_imports_in_notebook(nb):
             changed = True
    
    for cell in nb.cells:
        if cell.get("cell_type") == "code":
            original = cell.get("source", "")
            if not original.strip():
                continue
            
            formatted = format_code_snippet(original)
            
            if formatted.strip() != original.strip():
                cell["source"] = formatted
                changed = True

    if changed:
        nbformat.write(nb, path)
        return True
    
    return False
