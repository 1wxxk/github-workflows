# Reusable workflows

Public, GitHub-hosted CI building blocks. Call by immutable commit SHA from your own workflow. No deployment credentials or private infrastructure are included.

- ci.yml: Node (npm lockfile), Gradle wrapper, Maven wrapper or Maven, Rust (non-GUI), Python (pytest). Root project only; adapt the caller for other layouts. Tests and builds fail normally.
- security.yml: Gitleaks history scan. Personal-account repositories; organization usage may require a license.
- sonar.yml: opt-in SonarQube scan. Configure the project and SONAR_TOKEN explicitly; extend in a project-specific workflow if build artifacts or coverage are required. No implicit coverage generation or deploy.

For Spring integration tests enable the dedicated Gradle input only if the task exists. For Maven, verify runs configured integration tests. Node dependency audit and lint can be enabled or extended per repository. Use project-specific deployment workflows and secrets. Existing complex workflows should not be replaced by these defaults.

Caller example (replace SHA with the actual release commit):
```yaml
name: CI
on: [pull_request, push]
permissions:
  contents: read
jobs:
  ci:
    uses: 1wxxk/reusable-workflows/.github/workflows/ci.yml@SHA
    with:
      stack: node
  security:
    uses: 1wxxk/reusable-workflows/.github/workflows/security.yml@SHA
```
