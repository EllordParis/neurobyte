from pathlib import Path
import nbformat
from neurobyte.formatter import format_code_snippet

def test_format_snippet_basic():
    # Needs ruff installed
    code = "x=1\ny=2"
    formatted = format_code_snippet(code)
    # Ruff usually adds spaces: "x = 1\ny = 2"
    assert "x = 1" in formatted

def test_format_snippet_syntax_error():
    code = "if x:"  # Incomplete
    formatted = format_code_snippet(code)
    assert formatted == code  # Should return original

def test_notebook_format(tmp_path):
    # Create dummy notebook
    nb = nbformat.v4.new_notebook()
    nb.cells.append(nbformat.v4.new_code_cell("a=1"))
    
    nb_path = tmp_path / "test.ipynb"
    nbformat.write(nb, nb_path)
    
    from neurobyte.formatter import format_notebook_file
    changed = format_notebook_file(nb_path)
    
    assert changed is True
    
    # Read back
    nb_new = nbformat.read(nb_path, as_version=4)
    assert nb_new.cells[0].source.strip() == "a = 1"
