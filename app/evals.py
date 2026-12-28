import json
import os
import pathlib
import subprocess
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parent.parent

def run_task(task):
    with tempfile.TemporaryDirectory() as folder:
        env={**os.environ, "PYTHONPATH": str(ROOT)}
        subprocess.run([sys.executable, "-P", "-m", "app.main", "-p", task["prompt"]], cwd=folder, env=env, capture_output=True)
        return subprocess.run(task["check"], shell=True, cwd=folder).returncode == 0

def main():
    lines = pathlib.Path(sys.argv[1]).read_text().splitlines()
    tasks = [json.loads(line) for line in lines if line.strip()]
    passed=0
    for task in tasks:
        ok = run_task(task)
        passed += ok
        print("PASS" if ok else "FAIL", task["name"], flush=True)
    print(f"{passed}/{len(tasks)} passed")
    sys.exit(0 if passed == len(tasks) else 1)

if __name__ == "__main__":  
    main()