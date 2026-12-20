# Dependency Compatibility Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Make the bot install and pass its tests under a reproducible Python 3.11 environment without changing application behavior.

**Architecture:** Keep `python-aternos 3.0.6` as the Aternos integration, pin the known-compatible direct dependencies and transitive runtime constraints, and make the local and deployment runtimes consistently select Python 3.11. Verify from a clean virtual environment with both import-level smoke coverage and the existing unit suite.

**Tech Stack:** Python 3.11, pip, unittest, discord.py, python-aternos, mcstatus

**Spec:** No formal design document exists. The source requirements are the conversation request "Busca errores con las dependencias", the README's Python 3.11 requirement, `runtime.txt`, and `requirements.txt`.

## Global Constraints

- The supported runtime is Python 3.11; do not add Python 3.12 or 3.15 support in this change.
- Preserve the existing bot commands and public functions.
- `python-aternos` remains pinned to `3.0.6`.
- Do not replace `python-aternos` merely to avoid its transitive dependency constraints.
- Dependency declarations must be reproducible enough that `pip check` reports no broken requirements.
- Every executable test and verification command must run in the project virtual environment.

## Review Focus

- **Wrong Python version:** A clean environment on Python 3.15 must be rejected or bypassed; Python 3.11 must run imports and tests successfully.
- **Pinned transitive mismatch:** `python-aternos 3.0.6` with `lxml != 4.9.2` must produce a pip warning/error instead of an apparently successful install; the owning task pins the exact compatible version.
- **Runtime-only bytecode failure:** `js2py 0.74` must import successfully under Python 3.11 and must fail no test module import; Task 1 owns the environment verification.
- **Deployment drift:** `runtime.txt`, the virtual environment instructions, and dependency declarations must agree on Python 3.11.9; Task 2 owns the runtime declaration.
- **Future resolver drift:** Direct packages must not silently move to an incompatible later release; Task 2 pins the versions confirmed by the clean environment.

---

### Task 1: Establish a Clean Python 3.11 Environment

**Files:**
- Modify: no source files
- Test: `tests/test_bot.py`

**Interfaces:**
- Consumes: `runtime.txt:1`, `requirements.txt`
- Produces: a local `.venv` backed by Python 3.11.9 and a clean, unmodified baseline test result

- [ ] **Step 1: Install or locate Python 3.11.9**

Use an existing system package or version manager available on the machine. The resulting interpreter must report `Python 3.11.9` exactly.

Run:

```bash
python3.11 --version
```

Expected: `Python 3.11.9`.

- [ ] **Step 2: Recreate the project virtual environment**

Remove only the existing project-local `.venv` directory after confirming it is disposable, then create it with Python 3.11.

Run:

```bash
rm -rf .venv
python3.11 -m venv .venv
.venv/bin/python --version
```

Expected: `.venv/bin/python` reports `Python 3.11.9`.

- [ ] **Step 3: Reinstall dependencies from the declared requirements**

Run:

```bash
.venv/bin/python -m pip install --upgrade pip
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m pip check
```

Expected: installation completes; `pip check` reports `No broken requirements found`.

- [ ] **Step 4: Run the existing suite as the baseline**

Run:

```bash
.venv/bin/python -m unittest discover -s tests -v
```

Expected: all tests collect and pass. Do not modify source code until this baseline passes.

- [ ] **Step 5: Commit no source changes yet**

No commit is required for this environment-only validation step.

### Task 2: Pin Reproducible Dependency Versions

**Files:**
- Modify: `requirements.txt`
- Create: `.python-version`
- Test: `tests/test_bot.py`

**Interfaces:**
- Consumes: the successful package versions from Task 1
- Produces: exact direct dependency declarations and a local Python version selector

- [ ] **Step 1: Record the exact resolved versions**

Run:

```bash
.venv/bin/python -m pip freeze
```

Record only the project-relevant direct dependencies and their exact versions:

- `discord.py`
- `python-aternos`
- `mcstatus`
- `lxml`
- `Js2Py`
- `websockets`

- [ ] **Step 2: Replace ranges in `requirements.txt` with exact working versions**

Set `python-aternos==3.0.6`. Set `discord.py` and `mcstatus` to the exact versions installed successfully in Task 1. Add explicit exact pins for:

- `lxml==4.9.2`
- `Js2Py==0.74`
- `websockets==11.0.3`

Do not pin unrelated transitive packages unless a clean Python 3.11 install later proves they are required for reproducibility.

- [ ] **Step 3: Add `.python-version`**

Create `.python-version` containing exactly:

```text
3.11.9
```

This is a version-manager hint and must match `runtime.txt`.

- [ ] **Step 4: Verify the file declarations from a second clean environment**

Recreate `.venv` with Python 3.11.9, install only `requirements.txt`, then run:

```bash
.venv/bin/python -m pip check
.venv/bin/python - <<'PY'
import discord
import mcstatus
from python_aternos import Client

assert Client is not None
PY
.venv/bin/python -m unittest discover -s tests -v
```

Expected: `pip check` has no broken requirements, all direct imports work, and every test passes.

- [ ] **Step 5: Commit the runtime and dependency declarations**

```bash
git add requirements.txt .python-version
git diff --cached --stat
git diff --cached -- requirements.txt .python-version
git commit -m "Fix Python dependency compatibility"
```

Expected: the commit contains only the dependency and runtime declaration changes.

### Task 3: Tighten Deployment and README Alignment

**Files:**
- Modify: `README.md`
- Modify: `runtime.txt`
- Test: `.venv/bin/python -m unittest discover -s tests -v`

**Interfaces:**
- Consumes: exact runtime and dependency decisions from Task 2
- Produces: deployment instructions that use Python 3.11.9 and reproduce the dependency install

- [ ] **Step 1: Verify `runtime.txt` stays exact**

Keep `runtime.txt` as exactly `python-3.11.9`. If it already differs, update it to that value.

- [ ] **Step 2: Align README with the exact runtime**

Update any Python 3.11 wording that permits a generic 3.11.x to state:

- local runtime: Python 3.11.9
- deployment runtime: Python 3.11.9
- do not use Python 3.12 or newer

Keep the existing virtualenv and `pip install -r requirements.txt` instructions.

- [ ] **Step 3: Add a dependency sanity command to the README**

In the installation section, after `pip install -r requirements.txt`, add:

```bash
python -m pip check
python -m unittest discover -s tests -v
```

Expected: the README describes only commands that the clean Python 3.11 environment can execute.

- [ ] **Step 4: Verify the documented commands**

Run the README's clean-install sequence and final checks in `.venv`.

Expected: `pip check` passes and the test suite passes.

- [ ] **Step 5: Commit the documentation alignment**

```bash
git add README.md runtime.txt
git diff --cached --stat
git diff --cached -- README.md runtime.txt
git commit -m "Document supported Python dependency environment"
```

### Task 4: Final Dependency and Regression Check

**Files:**
- Modify: no source files
- Test: `tests/test_bot.py`

**Interfaces:**
- Consumes: the final `requirements.txt`, `.python-version`, `runtime.txt`, and README
- Produces: a verified clean environment and a final git diff containing only the intended dependency fixes

- [ ] **Step 1: Recreate the environment one final time**

Remove `.venv`, recreate it with Python 3.11.9, and install from `requirements.txt`.

Expected: installation succeeds without manual dependency overrides.

- [ ] **Step 2: Assert the runtime and package metadata**

Run:

```bash
.venv/bin/python --version
.venv/bin/python -m pip check
.venv/bin/python - <<'PY'
import importlib.metadata as metadata

required = {
    "discord.py": "2.7.1",
    "python-aternos": "3.0.6",
    "mcstatus": "15.0.1",
    "lxml": "4.9.2",
    "Js2Py": "0.74",
    "websockets": "11.0.3",
}
for distribution, exact_version in required.items():
    actual = metadata.version(distribution)
    assert actual == exact_version, (distribution, actual, exact_version)
PY
```

Expected: Python is 3.11.9, `pip check` is clean, and every asserted version matches.

Note: the exact `discord.py` and `mcstatus` values must be Task 2's confirmed versions; replace the example `2.7.1` and `15.0.1` only when those are not the values that passed the clean environment in Task 2.

- [ ] **Step 3: Run the full test suite**

Run:

```bash
.venv/bin/python -m unittest discover -s tests -v
```

Expected: all existing tests pass.

- [ ] **Step 4: Review the final diff**

Run:

```bash
git --no-pager status --short
git --no-pager diff --stat
git --no-pager diff
```

Expected: only `.python-version`, `requirements.txt`, `runtime.txt`, and `README.md` are changed unless implementation exposed a genuine source compatibility issue.

- [ ] **Step 5: Commit the final verification state if the fix added source changes**

Only create a source change commit if Task 4 found a real source incompatibility. Use a focused commit naming the compatibility fix.

### Task 5: Reject Unsupported Python Versions Clearly

**Files:**
- Modify: `aternos_server_bot.py`
- Test: `tests/test_bot.py`

**Interfaces:**
- Consumes: the Python 3.11 runtime decision from Tasks 1–3
- Produces: `ensure_python_311(version: tuple[int, int, int]) -> None`, called before importing third-party dependencies

- [ ] **Step 1: Write tests for supported and unsupported interpreter versions**

Add `RuntimeCompatibilityTests` that verifies Python 3.11.9 is accepted and Python 3.10, 3.12, and 3.15 raise a `RuntimeError` containing `Python 3.11`.

- [ ] **Step 2: Run the tests and verify they fail because the guard is missing**

Run:

```bash
.venv/bin/python -m unittest tests.test_bot.RuntimeCompatibilityTests -v
```

Expected: both tests fail because `ensure_python_311` does not exist.

- [ ] **Step 3: Implement the guard before third-party imports**

Define `ensure_python_311(version: tuple[int, int, int]) -> None` in `aternos_server_bot.py`. It must raise a clear `RuntimeError` unless the major/minor pair is `(3, 11)`. Call it with `sys.version_info[:3]` before importing `discord`, `mcstatus`, or `python_aternos`.

- [ ] **Step 4: Verify the guard and existing suite**

Run the targeted test above, then:

```bash
.venv/bin/python -m unittest discover -s tests -v
```

Expected: both guard tests and all existing tests pass. Also verify that `/usr/bin/python3.15 -c 'import aternos_server_bot'` exits nonzero and reports the clear Python 3.11 requirement before any dependency import error.

- [ ] **Step 5: Commit the guard**

```bash
git add aternos_server_bot.py tests/test_bot.py docs/superpowers/plans/2026-12-20-dependency-compatibility.md
git diff --cached --check
git commit -m "Fail clearly on unsupported Python versions"
```
