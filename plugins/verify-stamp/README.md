# VerifyStamp

VerifyStamp records named test, lint, or build results for a Git worktree. Use `/verify-stamp:run` to execute an explicitly selected check and `/verify-stamp:status` to see whether its result still applies. Set up a `.verify-stamp.json` file at the Git root and give each check an argument list. The bundled script needs Git and Python 3.10 or later.

```text
/plugin install verify-stamp --marketplace traceforge-lab/verify-stamp
```
