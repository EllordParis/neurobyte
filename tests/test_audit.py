from neurobyte.auditor import check_execution_order, check_imports, AuditIssue
from neurobyte.nb import Cell

def test_check_execution_order_clean():
    cells = [
        Cell("code", "a=1", 1, execution_count=1),
        Cell("code", "b=2", 2, execution_count=2),
        Cell("code", "c=3", 3, execution_count=3),
    ]
    issues = check_execution_order(cells)
    assert len(issues) == 0

def test_check_execution_order_violation():
    cells = [
        Cell("code", "a=1", 1, execution_count=1),
        Cell("code", "c=3", 2, execution_count=3),
        Cell("code", "b=2", 3, execution_count=2), # Run out of order
    ]
    issues = check_execution_order(cells)
    assert len(issues) == 1
    assert issues[0].code == "E001"
    assert "Cell 3" in issues[0].message
    assert "count 2" in issues[0].message
    assert "count 3" in issues[0].message

def test_check_imports_clean():
    cells = [
        Cell("code", "import os\nprint(os.getcwd())", 1, execution_count=1)
    ]
    issues = check_imports(cells)
    assert len(issues) == 0

def test_check_imports_unused():
    cells = [
        Cell("code", "import os", 1, execution_count=1),
        Cell("code", "print('hello')", 2, execution_count=2),
    ]
    issues = check_imports(cells)
    assert len(issues) == 1
    assert issues[0].code == "I001"
    assert "os" in issues[0].message

def test_check_imports_unused_alias():
    cells = [
        Cell("code", "import pandas as pd", 1, execution_count=1),
        Cell("code", "print('hello')", 2, execution_count=2),
    ]
    issues = check_imports(cells)
    assert len(issues) == 1
    assert "pd" in issues[0].message

def test_check_performance_iterrows():
    from neurobyte.auditor import check_performance_antipatterns
    cells = [
        Cell("code", "for index, row in df.iterrows():\n    pass", 1, execution_count=1)
    ]
    issues = check_performance_antipatterns(cells)
    assert len(issues) == 1
    assert issues[0].code == "P001"
    assert "iterrows" in issues[0].message

def test_check_performance_itertuples():
    from neurobyte.auditor import check_performance_antipatterns
    cells = [
        Cell("code", "for row in df.itertuples():\n    pass", 1, execution_count=1)
    ]
    issues = check_performance_antipatterns(cells)
    assert len(issues) == 1
    assert issues[0].code == "P001"
    assert "itertuples" in issues[0].message

def test_check_performance_clean():
    from neurobyte.auditor import check_performance_antipatterns
    cells = [
        Cell("code", "df['new'] = df['old'] * 2", 1, execution_count=1)
    ]
    issues = check_performance_antipatterns(cells)
    assert len(issues) == 0

