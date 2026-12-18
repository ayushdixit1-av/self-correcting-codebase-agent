from src.sandbox.traceback_parser import parse_pytest_output


def test_parse_pytest_output_extracts_failures():
    raw = (
        "calculator.py:6: AssertionError\n"
        "E   AssertionError: assert -1 == 5\n"
        "FAILED test_calculator.py::test_add - assert -1 == 5\n"
        "1 failed, 1 passed in 0.04s\n"
    )
    report = parse_pytest_output(raw, return_code=1)
    assert not report.passed
    assert report.total_failed == 1
    assert report.total_passed == 1
    assert report.failures[0].test_name == "test_calculator.py::test_add"
    assert report.failures[0].error_type == "AssertionError"
