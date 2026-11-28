<!-- traceforge:header:start -->
<p align="center"><img src=".github/assets/banner.svg" alt="VerifyStamp: Shows which verification results still apply to the code in your Git worktree, and marks the rest stale." width="100%"></p>

<p align="center">
  <a href="https://github.com/traceforge-lab/verify-stamp/actions/workflows/ci.yml"><img src="https://github.com/traceforge-lab/verify-stamp/actions/workflows/ci.yml/badge.svg" alt="CI"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-blue" alt="License: MIT"></a>
  <img src="https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white" alt="Python 3.10+">
  <a href="#install"><img src="https://img.shields.io/badge/Claude%20Code-plugin-D97757?logo=claude&logoColor=white" alt="Claude Code plugin"></a>
</p>

<p align="center"><a href="#install">Install</a> · <a href="#set-up-a-project">Set up a project</a> · <a href="#how-freshness-works">How freshness works</a> · <a href="#support">Support</a></p>
<!-- traceforge:header:end -->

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

## Results on the example

![Status matrix: before any run both checks are missing; after running, unit passed and lint failed; after editing app.py both are stale; after re-running unit it passes again while lint stays stale](docs/freshness.svg)

Both results were recorded on the first version of the code. Editing `app.py` makes both stale, and only the check that runs again counts as current. The plugin does not judge whether the code is correct; it tells you which results still describe it.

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

`python docs/make_charts.py` reruns the example and rebuilds the figure in `docs/`. ```sh
python -m unittest discover -s tests -v
claude plugin validate .
```

<!-- traceforge:footer:start -->

## Project layout

| Path | Contents |
| --- | --- |
| [`.claude-plugin/`](.claude-plugin) | Claude Code marketplace manifest |
| [`.github/`](.github) | CI workflows, issue and pull request templates |
| [`docs/`](docs) | Guides, README figures and the script that rebuilds them |
| [`plugins/verify-stamp/`](plugins/verify-stamp) | Claude Code plugin: manifest, skills, and its README |
| [`tests/`](tests) | Test suite |

## Support

Questions, bugs and ideas are welcome in English or Portuguese.

- 🐞 [Report a bug or request a feature](https://github.com/traceforge-lab/verify-stamp/issues/new/choose)
- 🤝 [Contributing guide](CONTRIBUTING.md) · [Code of conduct](CODE_OF_CONDUCT.md)
- 🔒 [Security policy](SECURITY.md). Report vulnerabilities privately; never in a public issue.

## More from TraceForge Lab

| Project | What it does |
| --- | --- |
| [**ProofGate**](https://github.com/traceforge-lab/proof-gate) | Stops Claude Code from claiming tests pass or a bug is fixed unless a check ran after the last edit and succeeded. |
| [**SourceLedger**](https://github.com/traceforge-lab/source-ledger) | Keeps each claim tied to its source file, page and excerpt, and lists the claims to review when a source changes. |
| [**ThreadRelay**](https://github.com/traceforge-lab/threadrelay) | Recover past project decisions in Claude Code from the conversations you choose, with sources. Local-only. |
| [**KeyboardRoutes**](https://github.com/traceforge-lab/keyboard-routes) | Replays keyboard-only routes through menus, dialogs and forms, and keeps the focus trail that reproduces each regression. |
| [**LocaleFrame**](https://github.com/traceforge-lab/locale-frame) | Finds translated text that is clipped or overflows on screen and traces it back to its translation key. |

→ [All TraceForge Lab projects](https://github.com/traceforge-lab)

## License

Released under the [MIT](LICENSE) license.

---

<p align="center"><sub>Maintained by <a href="https://github.com/traceforge-lab">TraceForge Lab</a> · VerifyStamp</sub></p>
<!-- traceforge:footer:end -->
