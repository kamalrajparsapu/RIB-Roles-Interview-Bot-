
# judge/sandbox.py
import tempfile
import subprocess
import json
import os
from typing import List, Dict, Any
from string import Template
# RUNNER_TEMPLATE = r"""
# import json

# # User code:
# {user_code}

# TESTS = {tests_json}

# def run_tests():
#     func_name = "{func_name}"
#     fn = globals().get(func_name)
#     results = []
#     if fn is None or not callable(fn):
#         print(json.dumps({"error": f"Function {func_name} not found"}))
#         return
#     for t in TESTS:
#         inp = t["input"]
#         expected = t["output"]
#         try:
#             out = fn(inp)
#             ok = out == expected
#         except Exception as e:
#             ok = False
#             out = f"EXCEPTION: {repr(e)}"
#         results.append({"input": inp, "expected": expected, "output": out, "ok": ok})
#     print(json.dumps({"results": results, "passed": sum(1 for r in results if r["ok"]), "total": len(results)}))

# if __name__ == "__main__":
#     run_tests()
# """

RUNNER_TEMPLATE = Template(r"""
import json

# User code:
$user_code

TESTS = $tests_json

def run_tests():
    func_name = "$func_name"
    fn = globals().get(func_name)
    results = []
    if fn is None or not callable(fn):
        print(json.dumps({"error": f"Function {func_name} not found"}))
        return
    for t in TESTS:
        inp = t["input"]
        expected = t["output"]
        try:
            out = fn(inp)
            ok = out == expected
        except Exception as e:
            ok = False
            out = f"EXCEPTION: {repr(e)}"
        results.append({"input": inp, "expected": expected, "output": out, "ok": ok})
    print(json.dumps({"results": results, "passed": sum(1 for r in results if r["ok"]), "total": len(results)}))

if __name__ == "__main__":
    run_tests()
""")

def run_python_solution(user_code: str, func_name: str, tests: List[Dict[str, Any]], timeout_sec: int = 3) -> Dict[str, Any]:
    with tempfile.TemporaryDirectory() as tmp:
        runner_path = os.path.join(tmp, "runner.py")
        # code = RUNNER_TEMPLATE.format(
        #     user_code=user_code,
        #     tests_json=json.dumps(tests),
        #     func_name=func_name,
        # )
        
        code = RUNNER_TEMPLATE.substitute(
            user_code=user_code,
            tests_json=json.dumps(tests),
            func_name=func_name
        )

        with open(runner_path, "w", encoding="utf-8") as f:
            f.write(code)
        try:
            proc = subprocess.run([
                "python", runner_path
            ], capture_output=True, text=True, timeout=timeout_sec)
        except subprocess.TimeoutExpired:
            return {"error": "TIMEOUT", "results": [], "passed": 0, "total": len(tests)}
        out = proc.stdout.strip()
        try:
            return json.loads(out)
        except Exception:
            return {"error": "RUNTIME_OR_PARSE_ERROR", "raw": out, "stderr": proc.stderr}
