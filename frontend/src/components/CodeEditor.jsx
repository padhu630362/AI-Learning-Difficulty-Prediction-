import React, { useState, useEffect, useRef } from 'react';
import { Play, RotateCcw, CheckCircle2, XCircle, AlertTriangle, Clock, Terminal, BookOpen, Code2 } from 'lucide-react';
import axiosClient from '../api/axiosClient';

const DEFAULT_STARTER_CODE = {
  python: `import sys

def solve():
    # Read input from standard input (sys.stdin)
    # lines = sys.stdin.read().split()
    print("Hello from Python!")

if __name__ == '__main__':
    solve()`,
  cpp: `#include <iostream>
#include <vector>
#include <string>

using namespace std;

int main() {
    // Read input from cin
    // int n; cin >> n;
    cout << "Hello from C++!" << endl;
    return 0;
}`,
  c: `#include <stdio.h>

int main() {
    // Read input from scanf
    // int n; scanf("%d", &n);
    printf("Hello from C!\\n");
    return 0;
}`,
  java: `import java.util.Scanner;

public class Solution {
    public static void main(String[] args) {
        Scanner sc = new Scanner(System.in);
        // int n = sc.nextInt();
        System.out.println("Hello from Java!");
    }
}`
};

const CodeEditor = ({
  language = 'python',
  onLanguageChange,
  code = '',
  onChange,
  problemStatement = '',
  inputFormat = '',
  outputFormat = '',
  constraints = '',
  sampleTestCases = [],
  starterCode = {},
  onRunSampleCases,
  compilerStatus: propCompilerStatus = null,
  readOnly = false,
  reviewResults = null
}) => {
  const [activeTab, setActiveTab] = useState('problem'); // 'problem' | 'output'
  const [useCustomInput, setUseCustomInput] = useState(false);
  const [customInputText, setCustomInputText] = useState('');
  const [isRunning, setIsRunning] = useState(false);
  const [execResult, setExecResult] = useState(null);
  const [compilers, setCompilers] = useState(propCompilerStatus || null);
  const textareaRef = useRef(null);

  // Fetch compiler status if not supplied
  useEffect(() => {
    if (!compilers) {
      axiosClient.get('/assessments/compiler-status')
        .then(res => setCompilers(res.data.compilers))
        .catch(() => {});
    }
  }, [compilers]);

  // Handle Tab indentation in code editor
  const handleKeyDown = (e) => {
    if (readOnly) return;
    if (e.key === 'Tab') {
      e.preventDefault();
      const { selectionStart, selectionEnd, value } = e.target;
      const newValue = value.substring(0, selectionStart) + '    ' + value.substring(selectionEnd);
      if (onChange) {
        onChange(newValue);
      }
      setTimeout(() => {
        if (textareaRef.current) {
          textareaRef.current.selectionStart = textareaRef.current.selectionEnd = selectionStart + 4;
        }
      }, 0);
    }
  };

  const handleResetCode = () => {
    if (readOnly) return;
    const template = (starterCode && starterCode[language]) || DEFAULT_STARTER_CODE[language] || '';
    if (onChange) {
      onChange(template);
    }
  };

  const handleRun = async () => {
    if (isRunning || readOnly) return;
    setIsRunning(true);
    setActiveTab('output');
    try {
      if (onRunSampleCases) {
        const res = await onRunSampleCases({
          language,
          code,
          customInput: useCustomInput ? customInputText : null
        });
        setExecResult(res);
      }
    } catch (err) {
      setExecResult({
        type: 'error',
        error: err.response?.data?.error || err.message || 'Execution failed'
      });
    } finally {
      setIsRunning(false);
    }
  };

  const lineCount = (code || '').split('\n').length;
  const lineNumbers = Array.from({ length: Math.max(12, lineCount) }, (_, i) => i + 1);

  const langAvailability = compilers ? compilers[language] : { available: true };

  return (
    <div className="flex flex-col border border-slate-200 dark:border-forest-800 rounded-2xl overflow-hidden bg-white dark:bg-forest-950 shadow-sm transition-all">
      {/* Editor Top Bar */}
      <div className="flex flex-wrap items-center justify-between gap-3 px-4 py-2.5 bg-ivory-100/70 dark:bg-forest-900/60 border-b border-forest-200 dark:border-forest-800 text-xs font-medium text-forest-800 dark:text-forest-200">
        <div className="flex items-center gap-3">
          <div className="flex items-center gap-1.5 text-forest-950 dark:text-forest-100 font-bold">
            <Code2 className="w-4 h-4 text-emerald-700 dark:text-gold-400" />
            <span>Interactive Code IDE</span>
          </div>

          {/* Language Selector */}
          {!readOnly && (
            <div className="flex items-center gap-2">
              <select
                value={language}
                onChange={(e) => onLanguageChange && onLanguageChange(e.target.value)}
                className="px-2.5 py-1 rounded-lg bg-white dark:bg-forest-800 border border-forest-300 dark:border-forest-700 text-xs font-semibold text-forest-900 dark:text-forest-100 focus:outline-none focus:ring-2 focus:ring-emerald-500 cursor-pointer"
              >
                <option value="python">Python 3</option>
                <option value="cpp">C++ (g++)</option>
                <option value="c">C (gcc)</option>
                <option value="java">Java (JDK)</option>
              </select>

              {/* Compiler Status Badge */}
              {langAvailability && (
                <span className={`inline-flex items-center px-2 py-0.5 rounded-full text-[10px] font-bold ${
                  langAvailability.available
                    ? 'bg-emerald-100 text-emerald-800 dark:bg-emerald-950/60 dark:text-emerald-300'
                    : 'bg-amber-100 text-amber-800 dark:bg-amber-950/60 dark:text-amber-300'
                }`}>
                  {langAvailability.available ? 'Ready' : 'Not Installed'}
                </span>
              )}
            </div>
          )}
        </div>

        {/* Action Controls */}
        <div className="flex items-center gap-2">
          {!readOnly && (
            <button
              type="button"
              onClick={handleResetCode}
              title="Reset code to initial template"
              className="flex items-center gap-1 px-2.5 py-1 rounded-lg bg-forest-100/70 hover:bg-forest-100 dark:bg-forest-800 dark:hover:bg-forest-700 text-forest-700 dark:text-forest-200 transition-colors cursor-pointer"
            >
              <RotateCcw className="w-3.5 h-3.5" />
              <span>Reset</span>
            </button>
          )}

          {!readOnly && (
            <button
              type="button"
              onClick={handleRun}
              disabled={isRunning || (langAvailability && !langAvailability.available)}
              className={`flex items-center gap-1.5 px-3.5 py-1.5 rounded-xl text-xs font-bold text-white shadow-xs transition-all cursor-pointer ${
                isRunning || (langAvailability && !langAvailability.available)
                  ? 'bg-forest-400 cursor-not-allowed opacity-60'
                  : 'bg-emerald-700 hover:bg-emerald-600 active:scale-95 shadow-emerald-700/20'
              }`}
            >
              <Play className={`w-3.5 h-3.5 ${isRunning ? 'animate-spin' : 'fill-white'}`} />
              <span>{isRunning ? 'Running...' : 'Run Code'}</span>
            </button>
          )}
        </div>
      </div>

      {/* Compiler warning message if selected language runtime is missing */}
      {langAvailability && !langAvailability.available && (
        <div className="px-4 py-2 bg-amber-50 dark:bg-amber-950/40 border-b border-amber-200 dark:border-amber-800/50 flex items-center gap-2 text-xs text-amber-800 dark:text-amber-200">
          <AlertTriangle className="w-4 h-4 shrink-0 text-amber-600 dark:text-amber-400" />
          <span>
            {language.toUpperCase()} compiler is not available on this server ({langAvailability.display}).
            Please switch to <strong>Python</strong> for automated execution and testing.
          </span>
        </div>
      )}

      {/* Tab Switcher: Problem Specs vs Console Output */}
      <div className="flex items-center border-b border-forest-200 dark:border-forest-800 bg-ivory-50/70 dark:bg-forest-900/40 px-4 text-xs font-medium">
        <button
          type="button"
          onClick={() => setActiveTab('problem')}
          className={`flex items-center gap-1.5 py-2 px-3 border-b-2 font-bold transition-colors cursor-pointer ${
            activeTab === 'problem'
              ? 'border-emerald-700 text-emerald-800 dark:border-gold-400 dark:text-gold-300'
              : 'border-transparent text-forest-600 hover:text-forest-900 dark:text-forest-400 dark:hover:text-forest-100'
          }`}
        >
          <BookOpen className="w-3.5 h-3.5" />
          <span>Problem Statement & Cases</span>
        </button>

        <button
          type="button"
          onClick={() => setActiveTab('output')}
          className={`flex items-center gap-1.5 py-2 px-3 border-b-2 font-bold transition-colors cursor-pointer ${
            activeTab === 'output'
              ? 'border-emerald-700 text-emerald-800 dark:border-gold-400 dark:text-gold-300'
              : 'border-transparent text-forest-600 hover:text-forest-900 dark:text-forest-400 dark:hover:text-forest-100'
          }`}
        >
          <Terminal className="w-3.5 h-3.5" />
          <span>Execution Output & Results</span>
          {(execResult || reviewResults) && (
            <span className="w-2 h-2 rounded-full bg-emerald-500 ml-1"></span>
          )}
        </button>
      </div>

      {/* Main Content Area */}
      <div className="grid grid-cols-1 lg:grid-cols-12 min-h-[380px]">
        {/* Left Side: Context Panel (Problem details or Output console based on tab) */}
        <div className="lg:col-span-5 border-b lg:border-b-0 lg:border-r border-forest-200 dark:border-forest-800 p-4 overflow-y-auto max-h-[500px] bg-ivory-50/30 dark:bg-forest-950/40 text-xs">
          {activeTab === 'problem' ? (
            <div key="problem" className="space-y-4 animate-fade-in-up">
              <div>
                <h4 className="font-bold text-forest-950 dark:text-forest-100 text-sm mb-1.5 font-serif">
                  Problem Description
                </h4>
                <div className="text-forest-700 dark:text-forest-300 whitespace-pre-wrap leading-relaxed">
                  {problemStatement || 'Solve the programming challenge as specified.'}
                </div>
              </div>

              {inputFormat && (
                <div>
                  <span className="font-bold text-forest-800 dark:text-forest-200 block mb-0.5">Input Format:</span>
                  <div className="p-2.5 rounded-xl bg-forest-100/60 dark:bg-forest-900/60 font-mono text-[11px] text-forest-800 dark:text-forest-200 border border-forest-200/60 dark:border-forest-800">
                    {inputFormat}
                  </div>
                </div>
              )}

              {outputFormat && (
                <div>
                  <span className="font-bold text-forest-800 dark:text-forest-200 block mb-0.5">Output Format:</span>
                  <div className="p-2.5 rounded-xl bg-forest-100/60 dark:bg-forest-900/60 font-mono text-[11px] text-forest-800 dark:text-forest-200 border border-forest-200/60 dark:border-forest-800">
                    {outputFormat}
                  </div>
                </div>
              )}

              {constraints && (
                <div>
                  <span className="font-bold text-forest-800 dark:text-forest-200 block mb-0.5">Constraints:</span>
                  <div className="text-forest-600 dark:text-forest-400 font-mono text-[11px]">
                    {constraints}
                  </div>
                </div>
              )}

              {/* Sample Test Cases */}
              {sampleTestCases && sampleTestCases.length > 0 && (
                <div className="space-y-3 pt-2">
                  <span className="font-bold text-forest-950 dark:text-forest-100 block">Sample Test Cases:</span>
                  {sampleTestCases.map((tc, idx) => (
                    <div key={idx} className="p-3 rounded-xl border border-forest-200 dark:border-forest-800 bg-white dark:bg-forest-900/50 space-y-2 shadow-2xs">
                      <div className="text-[11px] font-bold text-emerald-800 dark:text-gold-400">
                        Case #{idx + 1}
                      </div>
                      <div className="grid grid-cols-2 gap-2 text-[11px] font-mono">
                        <div>
                          <span className="text-[10px] text-forest-500 uppercase font-semibold block mb-0.5">Input:</span>
                          <pre className="p-2 rounded-lg bg-forest-50/60 dark:bg-forest-950 text-forest-950 dark:text-forest-200 whitespace-pre-wrap border border-forest-200/60 dark:border-forest-850">
                            {tc.input || '(empty)'}
                          </pre>
                        </div>
                        <div>
                          <span className="text-[10px] text-forest-500 uppercase font-semibold block mb-0.5">Expected Output:</span>
                          <pre className="p-2 rounded-lg bg-forest-50/60 dark:bg-forest-950 text-forest-950 dark:text-forest-200 whitespace-pre-wrap border border-forest-200/60 dark:border-forest-850">
                            {tc.output}
                          </pre>
                        </div>
                      </div>
                      {tc.explanation && (
                        <p className="text-[11px] text-forest-600 dark:text-forest-400 italic pt-1">
                          Explanation: {tc.explanation}
                        </p>
                      )}
                    </div>
                  ))}
                </div>
              )}
            </div>
          ) : (
            /* Output / Results Console Tab */
            <div key="output" className="space-y-4 animate-fade-in-up">
              <div className="flex items-center justify-between">
                <h4 className="font-bold text-forest-950 dark:text-forest-100 text-sm font-serif">
                  Test Results & Console
                </h4>
                {!readOnly && (
                  <label className="flex items-center gap-1.5 cursor-pointer text-[11px] text-forest-600 dark:text-forest-300">
                    <input
                      type="checkbox"
                      checked={useCustomInput}
                      onChange={(e) => setUseCustomInput(e.target.checked)}
                      className="rounded text-emerald-600 focus:ring-emerald-500"
                    />
                    <span>Use Custom Input</span>
                  </label>
                )}
              </div>

              {useCustomInput && !readOnly && (
                <div className="space-y-1">
                  <span className="text-[11px] font-semibold text-forest-700 dark:text-forest-300">Custom Stdin Input:</span>
                  <textarea
                    rows={2}
                    value={customInputText}
                    onChange={(e) => setCustomInputText(e.target.value)}
                    placeholder="Provide input to pipe into stdin..."
                    className="w-full p-2.5 font-mono text-xs rounded-xl bg-white dark:bg-forest-900 border border-forest-300 dark:border-forest-700 text-forest-900 dark:text-forest-100 focus:outline-none focus:ring-2 focus:ring-emerald-500"
                  />
                </div>
              )}

              {/* Execution in progress */}
              {isRunning && (
                <div className="flex items-center justify-center py-10 text-forest-500 dark:text-forest-400 gap-2 font-medium">
                  <Clock className="w-5 h-5 animate-spin text-emerald-600 dark:text-gold-400" />
                  <span>Compiling and executing test cases...</span>
                </div>
              )}

              {/* Review Results from Submitted Quiz/Assessment */}
              {!isRunning && reviewResults && (
                <div className="space-y-3">
                  <div className={`p-3.5 rounded-xl border ${
                    reviewResults.is_correct
                      ? 'bg-emerald-50 border-emerald-300 dark:bg-emerald-950/40 dark:border-emerald-800'
                      : 'bg-rose-50 border-rose-300 dark:bg-rose-950/40 dark:border-rose-800'
                  }`}>
                    <div className="flex items-center justify-between mb-1">
                      <span className="font-bold text-xs flex items-center gap-1.5">
                        {reviewResults.is_correct ? (
                          <CheckCircle2 className="w-4 h-4 text-emerald-600 dark:text-emerald-400" />
                        ) : (
                          <XCircle className="w-4 h-4 text-rose-600 dark:text-rose-400" />
                        )}
                        <span className={reviewResults.is_correct ? 'text-emerald-800 dark:text-emerald-300' : 'text-rose-800 dark:text-rose-300'}>
                          {reviewResults.execution_status || (reviewResults.is_correct ? 'All Passed' : 'Failed')}
                        </span>
                      </span>
                      <span className="text-xs font-bold text-forest-950 dark:text-forest-100">
                        {reviewResults.marks_obtained ?? 0} / {reviewResults.max_marks ?? 10} marks
                      </span>
                    </div>
                    <div className="text-[11px] text-forest-600 dark:text-forest-400">
                      Hidden test cases passed: <strong>{reviewResults.test_cases_passed ?? 0} / {reviewResults.total_test_cases ?? 0}</strong> ({reviewResults.percentage ?? 0}%)
                    </div>
                  </div>

                  {reviewResults.test_case_results && reviewResults.test_case_results.length > 0 && (
                    <div className="space-y-2 animate-fade-in-up">
                      <span className="text-[11px] font-bold text-forest-800 dark:text-forest-200">Test Case Breakdown:</span>
                      {reviewResults.test_case_results.map((tc, idx) => (
                        <div key={idx} className="p-2.5 rounded-xl border border-forest-200 dark:border-forest-800 bg-white dark:bg-forest-900/60 flex items-center justify-between text-xs">
                          <span className="font-mono text-[11px]">Test Case #{tc.case_num}</span>
                          <span className={`inline-flex items-center gap-1 text-[11px] font-bold px-2 py-0.5 rounded-full ${
                            tc.passed
                              ? 'bg-emerald-100 text-emerald-800 dark:bg-emerald-950 dark:text-emerald-300'
                              : 'bg-rose-100 text-rose-800 dark:bg-rose-950 dark:text-rose-300'
                          }`}>
                            {tc.passed ? 'Passed' : (tc.status || 'Failed')}
                            {tc.execution_time_ms ? ` (${tc.execution_time_ms} ms)` : ''}
                          </span>
                        </div>
                      ))}
                    </div>
                  )}

                  {reviewResults.explanation && (
                    <div className="p-3 rounded-xl bg-forest-100/60 dark:bg-forest-900/60 text-xs animate-fade-in-up">
                      <span className="font-bold text-forest-950 dark:text-forest-100 block mb-1">Solution Breakdown:</span>
                      <p className="text-forest-700 dark:text-forest-300 leading-relaxed">{reviewResults.explanation}</p>
                    </div>
                  )}
                </div>
              )}

              {/* Execution result from clicking "Run Code" */}
              {!isRunning && !reviewResults && execResult && (
                <div className="space-y-3 animate-fade-in-up">
                  {execResult.type === 'custom' ? (
                    <div className="space-y-2">
                      <div className="flex items-center justify-between text-xs font-bold">
                        <span className="text-forest-800 dark:text-forest-200">Custom Run Output</span>
                        <span className={`px-2 py-0.5 rounded-full text-[10px] font-bold ${
                          execResult.result?.success
                            ? 'bg-emerald-100 text-emerald-800 dark:bg-emerald-950 dark:text-emerald-300'
                            : 'bg-rose-100 text-rose-800 dark:bg-rose-950 dark:text-rose-300'
                        }`}>
                          {execResult.result?.status} ({execResult.result?.execution_time_ms} ms)
                        </span>
                      </div>
                      <pre className="p-3 rounded-xl bg-forest-950 text-emerald-300 font-mono text-[11px] max-h-48 overflow-y-auto whitespace-pre-wrap shadow-inner border border-forest-800">
                        {execResult.result?.stdout || '(No output produced)'}
                      </pre>
                      {execResult.result?.stderr && (
                        <div>
                          <span className="text-[10px] text-rose-600 uppercase font-bold">Standard Error:</span>
                          <pre className="p-2.5 rounded-xl bg-rose-950 text-rose-200 font-mono text-[10px] whitespace-pre-wrap border border-rose-900">
                            {execResult.result.stderr}
                          </pre>
                        </div>
                      )}
                    </div>
                  ) : (
                    /* Sample test cases evaluation output */
                    <div className="space-y-3">
                      <div className={`p-3 rounded-xl border ${
                        execResult.result?.all_passed
                          ? 'bg-emerald-50 border-emerald-300 dark:bg-emerald-950/40 dark:border-emerald-800'
                          : 'bg-amber-50 border-amber-300 dark:bg-amber-950/40 dark:border-amber-800'
                      }`}>
                        <div className="flex items-center justify-between">
                          <span className="font-bold text-xs flex items-center gap-1.5">
                            {execResult.result?.all_passed ? (
                              <CheckCircle2 className="w-4 h-4 text-emerald-600 dark:text-emerald-400" />
                            ) : (
                              <XCircle className="w-4 h-4 text-amber-600 dark:text-amber-400" />
                            )}
                            <span className={execResult.result?.all_passed ? 'text-emerald-800 dark:text-emerald-300' : 'text-amber-800 dark:text-amber-300'}>
                              {execResult.result?.all_passed ? 'Sample Tests Passed' : 'Some Tests Failed'}
                            </span>
                          </span>
                          <span className="text-xs font-bold text-slate-900 dark:text-forest-100">
                            {execResult.result?.passed} / {execResult.result?.total} passed
                          </span>
                        </div>
                      </div>

                      {execResult.result?.results?.map((caseRes, cIdx) => (
                        <div key={cIdx} className="p-3 rounded-xl border border-slate-200 dark:border-forest-800 bg-white dark:bg-forest-900/50 space-y-2 text-xs shadow-2xs">
                          <div className="flex items-center justify-between font-mono text-[11px]">
                            <span className="font-bold text-slate-800 dark:text-forest-200">Sample Case #{caseRes.case_num}</span>
                            <span className={`px-2 py-0.5 rounded-full text-[10px] font-bold ${
                              caseRes.passed
                                ? 'bg-emerald-100 text-emerald-800 dark:bg-emerald-950 dark:text-emerald-300'
                                : 'bg-rose-100 text-rose-800 dark:bg-rose-950 dark:text-rose-300'
                            }`}>
                              {caseRes.status} ({caseRes.execution_time_ms} ms)
                            </span>
                          </div>

                          <div className="grid grid-cols-2 gap-2 font-mono text-[10px]">
                            <div>
                              <span className="text-forest-500 uppercase font-semibold block mb-0.5">Expected:</span>
                              <pre className="p-2 rounded-lg bg-forest-100/60 dark:bg-forest-950 text-forest-900 dark:text-forest-200 whitespace-pre-wrap border border-forest-200/60 dark:border-forest-850">
                                {caseRes.expected_output}
                              </pre>
                            </div>
                            <div>
                              <span className="text-forest-500 uppercase font-semibold block mb-0.5">Your Output:</span>
                              <pre className={`p-2 rounded-lg whitespace-pre-wrap border ${
                                caseRes.passed
                                  ? 'bg-emerald-50 dark:bg-forest-950 text-emerald-900 dark:text-forest-200 border-emerald-200 dark:border-forest-850'
                                  : 'bg-rose-50 dark:bg-red-950/60 text-rose-900 dark:text-red-200 border-rose-200 dark:border-red-900'
                              }`}>
                                {caseRes.actual_output || '(Empty)'}
                              </pre>
                            </div>
                          </div>

                          {caseRes.error && (
                            <pre className="p-2 rounded-lg bg-rose-950 text-rose-200 font-mono text-[10px] whitespace-pre-wrap border border-rose-900">
                              {caseRes.error}
                            </pre>
                          )}
                        </div>
                      ))}
                    </div>
                  )}
                </div>
              )}

              {!isRunning && !reviewResults && !execResult && (
                <div className="text-center py-12 text-forest-400 dark:text-forest-400">
                  <Terminal className="w-8 h-8 mx-auto mb-2 opacity-40 text-emerald-600 dark:text-gold-400" />
                  <p className="text-xs">Click <strong className="text-emerald-700 dark:text-gold-400">Run Code</strong> to test your solution against visible sample cases before submitting.</p>
                </div>
              )}
            </div>
          )}
        </div>

        {/* Right Side: Code Editor Area */}
        <div className="lg:col-span-7 flex flex-col bg-[#06150f] dark:bg-forest-980 min-h-[380px]">
          <div className="flex-1 flex overflow-hidden">
            {/* Line Numbers Column */}
            <div className="select-none py-3 px-2 text-right font-mono text-xs text-forest-400 dark:text-forest-500 bg-[#0a1c14] dark:bg-forest-950 border-r border-forest-800 w-11 shrink-0 leading-6">
              {lineNumbers.map((num) => (
                <div key={num}>{num}</div>
              ))}
            </div>

            {/* Editable Code Area */}
            <div className="flex-1 relative overflow-auto">
              <textarea
                ref={textareaRef}
                value={code}
                onChange={(e) => onChange && onChange(e.target.value)}
                onKeyDown={handleKeyDown}
                readOnly={readOnly}
                spellCheck={false}
                placeholder="Write your code solution here..."
                className="w-full h-full min-h-[380px] p-3 font-mono text-xs leading-6 bg-transparent text-emerald-400 dark:text-emerald-300 resize-none focus:outline-none placeholder-forest-600 selection:bg-forest-800 selection:text-gold-200"
                style={{ tabSize: 4 }}
              />
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};

export default CodeEditor;
