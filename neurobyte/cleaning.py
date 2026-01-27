import re

def strip_magic_commands(code: str) -> str:
    """
    Remove IPython magic commands (%, !), pip installs, and system calls.
    Retains the rest of the code logic.
    """
    lines = code.splitlines()
    cleaned_lines = []
    
    for line in lines:
        stripped = line.strip()
        # Skip magic commands
        if stripped.startswith("%") or stripped.startswith("!"):
            continue
        # Skip pip/conda installs commonly run in notebooks
        if stripped.startswith("pip install") or stripped.startswith("conda install"):
            continue
        # Skip help/documentation calls
        if stripped.endswith("?") or stripped.startswith("help("):
            continue
            
        cleaned_lines.append(line)
        
    return "\n".join(cleaned_lines)
