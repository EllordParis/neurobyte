from neurobyte.nb import Cell
from neurobyte.auditor import check_secrets
from neurobyte.exporter import ExportOptions, export_notebook
from pathlib import Path

def test_check_secrets():
    cells = [
        Cell("code", "api_key = '12345'", 1),
        Cell("code", "print('hello')", 2)
    ]
    issues = check_secrets(cells)
    assert len(issues) == 1
    assert issues[0].code == "S002"

def test_clear_outputs(tmp_path):
    # Integration test style
    import nbformat
    nb = nbformat.v4.new_notebook()
    # Create cell with output
    cell = nbformat.v4.new_code_cell("print('hi')")
    cell.outputs.append(nbformat.v4.new_output("stream", text="hi"))
    nb.cells.append(cell)
    
    p = tmp_path / "test.ipynb"
    nbformat.write(nb, p)
    
    # Export with clear_outputs=True
    # We need to check the result. 
    # export_notebook returns a Path to the output file (text/json). 
    # Wait, strict clearing usually implies we are modifying the *internal* representation 
    # before render. Renderers typically *ignore* outputs in Text/XML modes unless designed to show them?
    # Neurobyte default Text renderer *does* currently ignore outputs (it shows code).
    # But JSON renderer *does* include them.
    
    # Let's test with JSON output
    out_p = export_notebook(p, options=ExportOptions(output_format="json", clear_outputs=True))
    
    import json
    data = json.loads(out_p.read_text())
    # data is {"cells": [...], ...}
    assert data["cells"][0]["outputs"] == []
