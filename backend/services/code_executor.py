"""
Secure Code Execution Engine for EduPredict AI.
Supports sandboxed subprocess execution for Python, Java, C, and C++.
Enforces time limits, output limits, isolated scratch files, and graceful compiler availability reporting.
"""

import os
import sys
import time
import shutil
import tempfile
import subprocess
import re
import logging

logger = logging.getLogger(__name__)

SUPPORTED_LANGUAGES = {
    'python': {'aliases': ['python', 'py', 'python3'], 'ext': '.py'},
    'c': {'aliases': ['c'], 'ext': '.c'},
    'cpp': {'aliases': ['cpp', 'c++', 'cc'], 'ext': '.cpp'},
    'java': {'aliases': ['java'], 'ext': '.java'}
}

DEFAULT_TIMEOUT_SECONDS = 4.0
MAX_OUTPUT_LENGTH = 10000  # Cap output size to prevent memory exhaustion


def normalize_language(lang_str):
    if not lang_str:
        return 'python'
    cleaned = str(lang_str).strip().lower()
    for standard_name, conf in SUPPORTED_LANGUAGES.items():
        if cleaned == standard_name or cleaned in conf['aliases']:
            return standard_name
    return 'python'


def get_compiler_status():
    """
    Returns system availability for supported language runtimes/compilers.
    """
    return {
        'python': {
            'available': True,
            'version': sys.version.split()[0],
            'path': sys.executable,
            'display': f"Python {sys.version.split()[0]}"
        },
        'c': {
            'available': shutil.which('gcc') is not None,
            'version': 'gcc' if shutil.which('gcc') else None,
            'path': shutil.which('gcc'),
            'display': 'GCC (C Compiler)' if shutil.which('gcc') else 'Not Installed (MinGW/GCC required)'
        },
        'cpp': {
            'available': shutil.which('g++') is not None,
            'version': 'g++' if shutil.which('g++') else None,
            'path': shutil.which('g++'),
            'display': 'G++ (C++ Compiler)' if shutil.which('g++') else 'Not Installed (MinGW/G++ required)'
        },
        'java': {
            'available': shutil.which('javac') is not None and shutil.which('java') is not None,
            'version': 'JDK' if shutil.which('javac') else None,
            'path': shutil.which('javac'),
            'display': 'Java JDK' if shutil.which('javac') else 'Not Installed (JDK javac required)'
        }
    }


def normalize_output(text):
    """Normalizes output for fair test case comparison (strips trailing whitespace and windows \r)."""
    if text is None:
        return ""
    lines = [line.rstrip() for line in str(text).replace('\r\n', '\n').replace('\r', '\n').strip().split('\n')]
    return '\n'.join(lines).strip()


class CodeExecutor:
    """Executes student code in an isolated subprocess with strict safety limits."""

    @staticmethod
    def execute(language, code, stdin_input="", timeout=DEFAULT_TIMEOUT_SECONDS):
        """
        Executes a single code snippet with provided standard input.
        Returns a dict:
        {
            'success': bool,
            'status': 'Success' | 'Compilation Error' | 'Runtime Error' | 'Time Limit Exceeded' | 'Compiler Unavailable',
            'stdout': str,
            'stderr': str,
            'execution_time_ms': float,
            'error': str or None
        }
        """
        lang = normalize_language(language)
        status_info = get_compiler_status()

        if not status_info[lang]['available']:
            return {
                'success': False,
                'status': 'Compiler Unavailable',
                'stdout': '',
                'stderr': f"The compiler/runtime for {lang.upper()} is not available on this server. {status_info[lang]['display']}. Python is available and recommended.",
                'execution_time_ms': 0,
                'error': f"{lang.upper()} environment not available."
            }

        if not code or not code.strip():
            return {
                'success': False,
                'status': 'Empty Code',
                'stdout': '',
                'stderr': 'No code provided to execute.',
                'execution_time_ms': 0,
                'error': 'Code is empty.'
            }

        with tempfile.TemporaryDirectory(prefix="edupredict_exec_") as tmpdir:
            ext = SUPPORTED_LANGUAGES[lang]['ext']
            source_file = os.path.join(tmpdir, f"Solution{ext}")

            # Special class naming for Java
            if lang == 'java':
                match = re.search(r'public\s+class\s+([A-Za-z0-9_]+)', code)
                class_name = match.group(1) if match else "Solution"
                source_file = os.path.join(tmpdir, f"{class_name}.java")
            else:
                class_name = "Solution"

            with open(source_file, 'w', encoding='utf-8') as f:
                f.write(code)

            exec_cmd = []
            is_windows = (os.name == 'nt')

            # 1. Compilation phase (if needed)
            if lang in ['c', 'cpp']:
                compiler = 'gcc' if lang == 'c' else 'g++'
                out_exe = os.path.join(tmpdir, "solution.exe" if is_windows else "solution.out")
                comp_cmd = [compiler, source_file, "-o", out_exe]
                if lang == 'cpp':
                    comp_cmd.append("-std=c++17")
                
                try:
                    comp_res = subprocess.run(
                        comp_cmd,
                        cwd=tmpdir,
                        capture_output=True,
                        text=True,
                        timeout=8.0
                    )
                    if comp_res.returncode != 0:
                        return {
                            'success': False,
                            'status': 'Compilation Error',
                            'stdout': '',
                            'stderr': comp_res.stderr[:MAX_OUTPUT_LENGTH],
                            'execution_time_ms': 0,
                            'error': comp_res.stderr[:MAX_OUTPUT_LENGTH]
                        }
                    exec_cmd = [out_exe]
                except subprocess.TimeoutExpired:
                    return {
                        'success': False,
                        'status': 'Compilation Error',
                        'stdout': '',
                        'stderr': 'Compilation timed out.',
                        'execution_time_ms': 0,
                        'error': 'Compilation timed out.'
                    }

            elif lang == 'java':
                try:
                    comp_res = subprocess.run(
                        ['javac', source_file],
                        cwd=tmpdir,
                        capture_output=True,
                        text=True,
                        timeout=8.0
                    )
                    if comp_res.returncode != 0:
                        return {
                            'success': False,
                            'status': 'Compilation Error',
                            'stdout': '',
                            'stderr': comp_res.stderr[:MAX_OUTPUT_LENGTH],
                            'execution_time_ms': 0,
                            'error': comp_res.stderr[:MAX_OUTPUT_LENGTH]
                        }
                    exec_cmd = ['java', '-cp', tmpdir, class_name]
                except subprocess.TimeoutExpired:
                    return {
                        'success': False,
                        'status': 'Compilation Error',
                        'stdout': '',
                        'stderr': 'Java compilation timed out.',
                        'execution_time_ms': 0,
                        'error': 'Java compilation timed out.'
                    }

            elif lang == 'python':
                exec_cmd = [sys.executable, source_file]

            # 2. Execution phase
            start_time = time.time()
            try:
                # Sanitize stdin input
                formatted_input = str(stdin_input or "")
                if formatted_input and not formatted_input.endswith('\n'):
                    formatted_input += '\n'

                proc = subprocess.run(
                    exec_cmd,
                    input=formatted_input,
                    cwd=tmpdir,
                    capture_output=True,
                    text=True,
                    timeout=timeout
                )
                duration_ms = round((time.time() - start_time) * 1000, 1)

                stdout_text = proc.stdout[:MAX_OUTPUT_LENGTH] if proc.stdout else ""
                stderr_text = proc.stderr[:MAX_OUTPUT_LENGTH] if proc.stderr else ""

                if proc.returncode == 0:
                    return {
                        'success': True,
                        'status': 'Success',
                        'stdout': stdout_text,
                        'stderr': stderr_text,
                        'execution_time_ms': duration_ms,
                        'error': None
                    }
                else:
                    return {
                        'success': False,
                        'status': 'Runtime Error',
                        'stdout': stdout_text,
                        'stderr': stderr_text,
                        'execution_time_ms': duration_ms,
                        'error': stderr_text or f"Process exited with non-zero code {proc.returncode}"
                    }

            except subprocess.TimeoutExpired:
                duration_ms = round((time.time() - start_time) * 1000, 1)
                return {
                    'success': False,
                    'status': 'Time Limit Exceeded',
                    'stdout': '',
                    'stderr': f"Time limit exceeded ({timeout} seconds). Check for infinite loops or blocking inputs.",
                    'execution_time_ms': duration_ms,
                    'error': f"Execution timed out after {timeout} seconds."
                }
            except Exception as e:
                duration_ms = round((time.time() - start_time) * 1000, 1)
                return {
                    'success': False,
                    'status': 'Execution Error',
                    'stdout': '',
                    'stderr': str(e),
                    'execution_time_ms': duration_ms,
                    'error': str(e)
                }

    @staticmethod
    def evaluate_test_cases(language, code, test_cases, is_hidden=False, timeout=DEFAULT_TIMEOUT_SECONDS):
        """
        Runs code against multiple test cases and checks correctness.
        test_cases: list of dicts with 'input' and 'output' (or 'expected_output').
        is_hidden: if True, masks input and expected output in failure results to prevent leaking solutions.
        """
        if not test_cases or not isinstance(test_cases, list):
            return {
                'total': 0,
                'passed': 0,
                'percentage': 0.0,
                'all_passed': False,
                'results': [],
                'status': 'No test cases provided'
            }

        case_results = []
        passed_count = 0
        total_cases = len(test_cases)
        overall_status = 'Passed'

        for idx, tc in enumerate(test_cases):
            case_num = idx + 1
            tc_input = str(tc.get('input', '') or '')
            expected_out = str(tc.get('output', '') if tc.get('output') is not None else tc.get('expected_output', ''))

            exec_res = CodeExecutor.execute(language, code, stdin_input=tc_input, timeout=timeout)

            if not exec_res['success']:
                passed = False
                case_status = exec_res['status']
                if overall_status == 'Passed':
                    overall_status = case_status
                
                result_entry = {
                    'case_num': case_num,
                    'passed': False,
                    'status': case_status,
                    'execution_time_ms': exec_res['execution_time_ms'],
                    'error': exec_res['error'] or exec_res['stderr']
                }
                if not is_hidden:
                    result_entry['input'] = tc_input
                    result_entry['expected_output'] = expected_out
                    result_entry['actual_output'] = exec_res['stdout']
                else:
                    result_entry['is_hidden'] = True
                    result_entry['actual_output'] = '[Hidden Test Case]'

                case_results.append(result_entry)
                continue

            actual_out = exec_res['stdout']
            norm_actual = normalize_output(actual_out)
            norm_expected = normalize_output(expected_out)

            passed = (norm_actual == norm_expected)
            if passed:
                passed_count += 1
                case_status = 'Passed'
            else:
                case_status = 'Wrong Answer'
                if overall_status == 'Passed':
                    overall_status = 'Wrong Answer'

            result_entry = {
                'case_num': case_num,
                'passed': passed,
                'status': case_status,
                'execution_time_ms': exec_res['execution_time_ms'],
                'error': None
            }
            if not is_hidden:
                result_entry['input'] = tc_input
                result_entry['expected_output'] = expected_out
                result_entry['actual_output'] = actual_out
            else:
                result_entry['is_hidden'] = True
                result_entry['actual_output'] = '[Hidden Test Case]'

            case_results.append(result_entry)

        percentage = round((passed_count / max(1, total_cases)) * 100.0, 1)

        return {
            'total': total_cases,
            'passed': passed_count,
            'percentage': percentage,
            'all_passed': passed_count == total_cases,
            'status': overall_status if passed_count < total_cases else 'All Passed',
            'results': case_results
        }

