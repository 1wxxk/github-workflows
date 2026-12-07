# Shared repository policy

Pure standard-library policy engine. PersonalOps and TeamOps vendor an identical reviewed snapshot with a SHA-256 lock. No runtime download or credential sharing. Each controller retains authentication, scope, mutations, approvals and custom CI handling. Sync via reviewed PRs only.

Project options are a strict JSON object (also valid YAML 1.2), not executable configuration. Explicit trusted config overrides defaults. Unknown keys, ambiguous detection and nested personal builds fail closed. Team policy cannot be weakened. API access denial never authorizes merging.

```json
{"profile":"standard","stack":"maven","java_version":"17","dependabot":true}
```

Run `python -m unittest discover -s ops-policy -p 'test_*.py'`. Runtime version options only apply to matching stacks. Existing CI is preserved. Monorepos and custom deployment require explicit reviewed workflows until generalized support is verified.
