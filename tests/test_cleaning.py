from neurobyte.cleaning import strip_magic_commands

def test_strip_magics_basic():
    code = """
    %timeit
    x = 1
    !ls
    print(x)
    """
    cleaned = strip_magic_commands(code)
    assert "%timeit" not in cleaned
    assert "!ls" not in cleaned
    assert "x = 1" in cleaned
    assert "print(x)" in cleaned

def test_strip_pip():
    code = """
    pip install pandas
    import pandas as pd
    conda install numpy
    """
    cleaned = strip_magic_commands(code)
    assert "pip install" not in cleaned
    assert "conda install" not in cleaned
    assert "import pandas as pd" in cleaned

def test_strip_help():
    code = """
    help(print)
    df.head?
    x = 2
    """
    cleaned = strip_magic_commands(code)
    assert "help(print)" not in cleaned
    assert "df.head?" not in cleaned
    assert "x = 2" in cleaned
