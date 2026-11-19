"""Historical BitNet training contract, retained as an opt-in diagnostic.

The root train_pipeline.py and run_bitnet_search API are absent. This original
check is intentionally preserved, not replaced by a different API assertion.
Run explicitly from the repository root with pytest against this file.
It currently FAILS; it is not part of default discovery or a passed coverage gate.
"""

def test_train_pipeline_has_bitnet():
    import ast
    src = open('train_pipeline.py', encoding='utf-8', errors='replace').read()
    ast.parse(src)
    assert 'def run_bitnet_search' in src
    print("  PASS train_pipeline.py: run_bitnet_search defined, syntax OK")


if __name__ == "__main__":
    test_train_pipeline_has_bitnet()
