import logging
from pathlib import Path
from typing import Optional

import typer
from rich.logging import RichHandler

from neurobyte.exporter import ExportOptions, export_notebook

# Configure logging (will be updated in main)
logging.basicConfig(
    level=logging.INFO, format="%(message)s", datefmt="[%X]", handlers=[RichHandler()]
)
logger = logging.getLogger("neurobyte")

app = typer.Typer(help="Neurobyte by Allostan Labs: The Notebook-to-LLM Code Optimizer (Export, Audit, Format).")


@app.callback()
def callback() -> None:
    """
    Neurobyte CLI.
    """
    pass


def _parse_cell_range(value: str) -> list[int]:
    """Parse cell range like '1-5' or '1,3,5' into list of indices."""
    indices: list[int] = []
    for part in value.split(","):
        part = part.strip()
        if "-" in part:
            start, end = part.split("-", 1)
            indices.extend(range(int(start.strip()), int(end.strip()) + 1))
        else:
            indices.append(int(part))
    return sorted(set(indices))


@app.command()
def export(
    notebooks: list[str] = typer.Argument(..., help="Path to .ipynb file(s)"),
    out: Optional[Path] = typer.Option(
        None, "--out", "-o", help="Output file path (only valid for single notebook)"
    ),
    no_redact: bool = typer.Option(
        False, "--no-redact", help="Disable automatic redaction of secrets"
    ),
    redact_patterns: Optional[list[str]] = typer.Option(
        None, "--redact-pattern", help="Additional regex patterns to redact"
    ),
    cells: Optional[str] = typer.Option(
        None, "--cells", help="Cell range to export, e.g., '1-5' or '1,3,5'"
    ),
    include_markdown: bool = typer.Option(
        False, "--include-markdown", help="Include markdown cells in output"
    ),
    json_output: bool = typer.Option(
        False, "--json", help="Output in JSON format"
    ),
    xml_output: bool = typer.Option(
        False, "--xml", help="Output in XML format (optimized for LLMs)"
    ),
    strip_magics: bool = typer.Option(
        False, "--strip-magics", "--clean", help="Remove magic commands (%, !) and pip installs"
    ),
    clear_outputs: bool = typer.Option(
        False, "--clear-output", help="Clear all cell outputs"
    ),
    verbose: bool = typer.Option(
        False, "--verbose", "-v", help="Enable verbose logging"
    ),
    estimate_tokens: bool = typer.Option(
        False, "--estimate-tokens", help="Estimate token count of output"
    ),
) -> None:
    """
    Export notebook(s) to Neurobyte format.
    
    Optimizes notebook code for LLM context windows by:
    - Redacting secrets
    - Extracting key signals
    - Formatting for maximum model comprehension (Text/JSON/XML)
    """
    if verbose:
        logger.setLevel(logging.DEBUG)
        logger.debug("Verbose mode enabled")

    if out and len(notebooks) > 1:
        logger.error("Cannot specify --out when exporting multiple notebooks")
        raise typer.Exit(code=1)

    # Load configuration
    from neurobyte.config import NeurobyteConfig
    config = NeurobyteConfig.load()
    
    # Merge patterns: CLI > Config
    final_patterns = config.redact_patterns.copy()
    if redact_patterns:
        final_patterns.extend(redact_patterns)

    # Parse cell indices
    cell_indices = None
    if cells:
        cell_indices = _parse_cell_range(cells)

    # Determine format
    output_format = config.default_format
    if json_output:
        output_format = "json"
    elif xml_output:
        output_format = "xml"

    opts = ExportOptions(
        redact_secrets=not no_redact,
        extra_redact_patterns=final_patterns,
        cell_indices=cell_indices,
        include_markdown=include_markdown,
        output_format=output_format,
        strip_magics=strip_magics,
        clear_outputs=clear_outputs,
    )

    for notebook in notebooks:
        logger.info(f"Exporting {notebook}...")
        try:
            out_path = export_notebook(notebook, out, options=opts)
            logger.info(f"Success! Output written to: {out_path}")

            if estimate_tokens:
                from rich import print as rprint
                from neurobyte.tokens import estimate_tokens as count_tokens

                content = out_path.read_text(encoding="utf-8")
                count = count_tokens(content)
                rprint(f"[bold green]Estimated Tokens ({notebook}): {count}[/bold green]")

        except Exception as e:
            logger.error(f"Export failed for {notebook}: {e}")
            # If multiple, maybe we shouldn't exit immediately? 
            # But consistent failure is safer for now.
            raise typer.Exit(code=1) from e


@app.command()
def audit(
    notebooks: list[str] = typer.Argument(..., help="Path to .ipynb file(s)"),
    strict: bool = typer.Option(False, "--strict", help="Fail with exit code 1 if issues found"),
):
    """
    Audit notebook for reproducibility, security, and complexity issues.
    """
    from rich import print as rprint
    from neurobyte.auditor import audit_notebook as run_audit

    has_error = False

    for notebook in notebooks:
        path = Path(notebook).expanduser().resolve()
        if not path.exists():
            rprint(f"[red]File not found: {path}[/red]")
            continue

        rprint(f"[bold]Auditing {path}...[/bold]")
        issues = run_audit(path)

        if not issues:
            rprint("[green]✓ No issues found.[/green]")
        else:
            has_error = True
            for issue in issues:
                color = "red" if issue.severity == "error" else "yellow"
                rprint(
                    f"[{color}]• [{issue.code}] {issue.message}[/{color}] "
                    f"(Cell {issue.cell_index})"
                )
    
    if strict and has_error:
        raise typer.Exit(code=1)

@app.command()
def format(
    notebooks: list[str] = typer.Argument(..., help="Path to .ipynb file(s)"),
    hoist_imports: bool = typer.Option(
        False, "--hoist-imports", "--hoist", help="Move all imports to the top cell."
    ),
):
    """
    Format code cells in notebook(s) using 'ruff'.
    (Requires ruff to be installed in your environment)
    """
    from rich import print as rprint
    from neurobyte.formatter import format_notebook_file, is_ruff_available

    if not is_ruff_available():
        rprint("[bold red]Error:[/bold red] 'ruff' is not found in PATH.")
        rprint("Please run [yellow]pip install ruff[/yellow] to use this feature.")
        raise typer.Exit(code=1)

    for nb_str in notebooks:
        path = Path(nb_str)
        if not path.exists():
            rprint(f"[bold red]File not found: {path}[/bold red]")
            continue

        rprint(f"Formatting {path}...")
        try:
            changed = format_notebook_file(path, hoist_imports=hoist_imports)
            if changed:
                rprint(f"[bold green]✓ Formatted {path}[/bold green]")
            else:
                rprint(f"[dim]• No changes needed for {path}[/dim]")
        except Exception as e:
            rprint(f"[bold red]Failed to format {path}: {e}[/bold red]")

hooks_app = typer.Typer(help="Manage Git hooks")
app.add_typer(hooks_app, name="hooks")


@hooks_app.command("install")
def install_hooks():
    """
    Install a Git pre-commit hook to audit notebooks before committing.
    """
    from rich import print as rprint
    import os
    
    # We check if .git exists in current dir or up
    # Simplified: check local .git/hooks
    hook_path = Path(".git/hooks/pre-commit")
    
    if not hook_path.parent.exists():
        rprint("[red]Not a git repository (checked .git/hooks).[/red]")
        raise typer.Exit(code=1)

    hook_script = """#!/bin/sh
# Auto-generated by neurobyte
# Audits staged .ipynb files before commit

staged_files=$(git diff --cached --name-only --diff-filter=ACM | grep ".ipynb$")

if [ -n "$staged_files" ]; then
    echo "Neurobyte: Auditing staged notebooks..."
    # We use 'xargs' to pass files. standard input to neurobyte audit is path args.
    echo "$staged_files" | xargs neurobyte audit --strict
    
    if [ $? -ne 0 ]; then
        echo "Neurobyte: Audit failed. Fix issues or use --no-verify to bypass."
        exit 1
    fi
fi

exit 0
"""
    hook_path.write_text(hook_script)
    # Make executable
    st = os.stat(hook_path)
    os.chmod(hook_path, st.st_mode | 0o111)
    
    rprint(f"[green]✓ Installed pre-commit hook to {hook_path}[/green]")

def main() -> None:
    app()
