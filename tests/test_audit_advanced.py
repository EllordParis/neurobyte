from neurobyte.nb import Cell
from neurobyte.auditor import check_reproducibility, check_complexity, check_output_size

def test_check_reproducibility():
    cells = [
        Cell("code", "!pip install pandas", 1),
        Cell("code", "path = '/Users/pedro/data.csv'", 2),
        Cell("code", "x = 1", 3)
    ]
    issues = check_reproducibility(cells)
    assert len(issues) == 2
    assert issues[0].code == "R001"
    assert issues[1].code == "R002"

def test_check_complexity():
    # Simple code
    simple = Cell("code", "x=1", 1)
    # Complex code
    complex_code = """
if x:
    if y:
        for i in range(10):
            if z:
                while True:
                    try:
                        assert x
                    except:
                        pass
    """ 
    # complexity > 10? 1 + 1(if)+1(if)+1(for)+1(if)+1(while)+1(try-except? No, ExceptHandler)+0(try)+1(assert) = 8? 
    # Logic in auditor: If, For, While, ExceptHandler, With, Assert. 
    # Let's make it definitely complex.
    complex_code = "if x: pass\n" * 15
    
    cells = [simple, Cell("code", complex_code, 2)]
    
    issues = check_complexity(cells)
    assert len(issues) == 1
    assert issues[0].code == "C001"
    assert issues[0].cell_index == 2

def test_check_output_size():
    # Mocking outputs logic. Cell.outputs is list[dict]
    
    # Small output
    cell1 = Cell("code", "print('hi')", 1, outputs=[{"output_type": "stream", "text": "hi"}])
    
    # Large output
    large_text = "x" * 6000
    cell2 = Cell("code", "print(large)", 2, outputs=[{"output_type": "stream", "text": large_text}])
    
    issues = check_output_size([cell1, cell2])
    assert len(issues) == 1
    assert issues[0].code == "S001"
    assert issues[0].cell_index == 2
