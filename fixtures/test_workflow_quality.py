"""Negative controls for the exact scanner binaries used in CI.

Fixtures are generated only in a temporary directory; never live workflows.
"""
import json
import subprocess
import sys
import tempfile
from pathlib import Path

def invoke(tool, args, cwd):
    return subprocess.run([tool, *args], cwd=cwd, capture_output=True,
                          text=True, encoding="utf-8")

def main():
    actionlint, zizmor = sys.argv[1:3]
    with tempfile.TemporaryDirectory() as directory:
        root = Path(directory)
        wf = root / ".github" / "workflows" / "probe.yml"
        wf.parent.mkdir(parents=True)
        clean = """name: probe
on: push
permissions: {}
jobs:
  check:
    runs-on: ubuntu-latest
    steps:
      - run: echo ok
"""
        wf.write_text(clean, encoding="utf-8")
        args = ["--offline", "--strict-collection", "--min-severity", "medium", "--format", "json"]
        for tool, options in ((actionlint, [str(wf)]), (zizmor, args + [str(root)])):
            result = invoke(tool, options, root)
            if result.returncode != 0:
                raise AssertionError(f"Clean control rejected: {result.stdout} {result.stderr}")
        wf.write_text(clean.replace("runs-on:", "unknown-job-key:"), encoding="utf-8")
        result = invoke(actionlint, [str(wf)], root)
        if result.returncode == 0 or "unknown-job-key" not in (result.stdout + result.stderr):
            raise AssertionError("actionlint failed to detect the invalid workflow key")
        wf.write_text(clean.replace("on: push", "on: issues").replace(
            "echo ok", 'echo "${{ github.event.issue.title }}"'), encoding="utf-8")
        result = invoke(zizmor, args + [str(root)], root)
        findings = json.loads(result.stdout)
        if result.returncode == 0 or not any(
            item.get("ident") == "template-injection" for item in findings):
            raise AssertionError("zizmor failed to reject the synthetic expression injection")
        print("Both scanners accepted the clean control and rejected their negative controls")

if __name__ == "__main__":
    main()
