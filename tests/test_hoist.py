from neurobyte.formatter import hoist_imports_in_notebook
import nbformat

def test_hoist_imports():
    nb = nbformat.v4.new_notebook()
    # Cell 1: Import
    nb.cells.append(nbformat.v4.new_code_cell("import os\nx = 1"))
    # Cell 2: Import from
    nb.cells.append(nbformat.v4.new_code_cell("from sys import path\ny = 2"))
    # Cell 3: No import
    nb.cells.append(nbformat.v4.new_code_cell("z = 3"))
    
    changed = hoist_imports_in_notebook(nb)
    
    assert changed is True
    # Should have 4 cells now (1 new top cell)
    assert len(nb.cells) == 4
    
    # helper to normalize newlines
    def norm(s): return s.strip()
    
    # Top cell should have imports
    # Note: formatter might reorder them or format them. 
    # With ast.unparse, it generates canonical code. 
    # "import os"
    # "from sys import path"
    top_source = norm(nb.cells[0].source)
    assert "import os" in top_source
    assert "from sys import path" in top_source
    
    # Old cells should handle stripped imports
    # Cell 1 -> "x = 1"
    assert norm(nb.cells[1].source) == "x = 1"
    # Cell 2 -> "y = 2"
    assert norm(nb.cells[2].source) == "y = 2"
