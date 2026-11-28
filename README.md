# VerifyStamp

See which checks still apply to the code in your Git worktree. VerifyStamp records the actual exit code of each check and marks earlier results stale when project files change. The Claude Code plugin includes commands to inspect the results and to run a named check.

## At a glance

| Problem | Approach | Result |
|---|---|---|
| Old test results mistaken for current evidence | Fingerprint the worktree and record exit codes | Explicit freshness status |

```mermaid
flowchart LR
 A[Run named check] --> B[Record result and fingerprint]
 B --> C{Worktree changed?}
 C -->|Yes| D[Stale]
 C -->|No| E[Recorded status]
```

## Example impact

**Illustrative scenario:** two checks passed before a tracked source edit. Neither old result establishes that the edited code passes. A static status list might retain both; VerifyStamp's documented fingerprint policy marks both stale.

```text
Old passes presented as current (lower is better)
Without freshness check   ██  2
With VerifyStamp              0
```

This is a policy illustration, not a measured benchmark. Fresh manual test runs are also valid; the plugin does not guarantee code correctness.


## Install

Requires Git on PATH, Python 3.10 or later, and Claude Code. In Claude Code, add the marketplace and install the plugin.

```text
/plugin marketplace add traceforge-lab/verify-stamp
/plugin install verify-stamp@traceforge-verify-stamp
/reload-plugins
```

From a local checkout or extracted ZIP, you can instead launch Claude Code from the project you want to check with the plugin's absolute path.

```sh
claude --plugin-dir "/absolute/path/to/verify-stamp/plugins/verify-stamp"
```

## Set up a project

Create `.verify-stamp.json` in the Git repository root. Give each check a lowercase name and a command as a JSON argument list.

```json
{
  "checks": {
    "unit": ["python", "-m", "unittest", "discover", "-s", "tests", "-v"],
    "lint": ["python", "-m", "ruff", "check", "."]
  }
}
```

Replace these examples with commands your project already uses. The checks run in the Git root. Use the name of your actual interpreter, such as `python3`, when relevant. On Windows use a native executable or call scripts through their interpreter.

- `/verify-stamp:run unit` runs the named check you selected and saves its result.
- `/verify-stamp:status` reports all the checks in the plan without running them.

Both commands are also available from the terminal. Pass the absolute path to the bundled `verify_stamp.py` script, followed by `run unit` or `status`. The exit codes are 0 for a pass, 1 for findings or an incomplete run, and 2 for a configuration or execution error. The original command's exit code is recorded separately.

## How freshness works

The fingerprint includes the Git HEAD, the staged index, and the paths and contents of tracked and non-ignored untracked files. Symlinks contribute their link target path. A change to the plan also invalidates earlier results. A change detected between the start and end of a check prevents that run from counting as a pass.

The JSON status distinguishes `passed`, `failed`, `stale`, `missing`, and `invalid`. Each Git worktree stores its own receipts under its Git directory. The receipts contain hashes, exit codes, and timestamps. Test output goes to the terminal.

Checks should be repeatable and should write generated files to ignored locations. Re-run them after changes to dependencies, runtime settings, services, or files outside the fingerprint. Results describe the two observed snapshots and cannot detect a concurrent edit that was made and reverted between them. Git submodules are currently unsupported. Only run commands from project plans you trust.

## Test

```sh
python -m unittest discover -s tests -v
claude plugin validate .
```

MIT licensed.
