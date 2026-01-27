from typer.testing import CliRunner
from neurobyte.cli import app
from pathlib import Path
import os
import nbformat

runner = CliRunner()

def test_audit_strict(tmp_path):
    # Create bad notebook (absolute path)
    nb = nbformat.v4.new_notebook()
    nb.cells.append(nbformat.v4.new_code_cell("x = '/Users/bad/path'"))
    p = tmp_path / "bad.ipynb"
    nbformat.write(nb, p)
    
    # Run simple audit (should pass exit code 0, just print warning)
    result = runner.invoke(app, ["audit", str(p)])
    assert result.exit_code == 0
    assert "R002" in result.stdout
    
    # Run strict audit (should fail exit code 1)
    result_strict = runner.invoke(app, ["audit", str(p), "--strict"])
    assert result_strict.exit_code == 1
    assert "R002" in result_strict.stdout

def test_hooks_install(tmp_path):
    # Mock .git/hooks directory
    git_dir = tmp_path / ".git" / "hooks"
    git_dir.mkdir(parents=True)
    
    # We need to change cwd to tmp_path for this test to work as it checks local .git
    cwd = os.getcwd()
    os.chdir(tmp_path)
    try:
        result = runner.invoke(app, ["hooks", "install"])
        assert result.exit_code == 0
        
        hook = git_dir / "pre-commit"
        assert hook.exists()
        assert "neurobyte audit --strict" in hook.read_text()
        assert os.access(hook, os.X_OK)
    finally:
        os.chdir(cwd)
