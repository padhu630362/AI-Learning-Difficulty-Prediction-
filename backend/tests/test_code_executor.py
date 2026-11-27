import pytest
from backend.services.code_executor import CodeExecutor, get_compiler_status, normalize_language

def test_compiler_status():
    status = get_compiler_status()
    assert 'python' in status
    assert status['python']['available'] is True
    assert 'c' in status
    assert 'cpp' in status
    assert 'java' in status

def test_python_execution_success():
    code = "name = input().strip()\nprint(f'Hello, {name}!')"
    res = CodeExecutor.execute('python', code, stdin_input="World")
    assert res['success'] is True
    assert res['status'] == 'Success'
    assert res['stdout'].strip() == 'Hello, World!'

def test_python_execution_runtime_error():
    code = "x = 1 / 0"
    res = CodeExecutor.execute('python', code)
    assert res['success'] is False
    assert res['status'] == 'Runtime Error'
    assert 'ZeroDivisionError' in res['stderr']

def test_python_execution_timeout():
    code = "import time\ntime.sleep(6)"
    res = CodeExecutor.execute('python', code, timeout=1.0)
    assert res['success'] is False
    assert res['status'] == 'Time Limit Exceeded'

def test_evaluate_test_cases():
    code = "n = int(input())\nprint(n * 2)"
    cases = [
        {'input': '5', 'output': '10'},
        {'input': '3', 'output': '6'},
        {'input': '7', 'output': '15'} # Will fail
    ]
    res = CodeExecutor.evaluate_test_cases('python', code, cases, is_hidden=False)
    assert res['total'] == 3
    assert res['passed'] == 2
    assert res['percentage'] == 66.7
    assert res['all_passed'] is False
    assert res['results'][0]['passed'] is True
    assert res['results'][1]['passed'] is True
    assert res['results'][2]['passed'] is False

def test_hidden_test_cases_masking():
    code = "print('wrong')"
    cases = [{'input': 'secret', 'output': 'correct'}]
    res = CodeExecutor.evaluate_test_cases('python', code, cases, is_hidden=True)
    assert res['passed'] == 0
    assert 'input' not in res['results'][0]
    assert 'expected_output' not in res['results'][0]
    assert res['results'][0]['actual_output'] == '[Hidden Test Case]'

def test_unavailable_compiler_graceful():
    # If gcc is not available, check graceful reporting
    status = get_compiler_status()
    if not status['c']['available']:
        res = CodeExecutor.execute('c', 'int main() { return 0; }')
        assert res['success'] is False
        assert res['status'] == 'Compiler Unavailable'
        assert 'not available' in res['stderr'].lower()

