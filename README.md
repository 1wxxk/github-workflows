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

## Optional release and deployment
- Dependabot checks GitHub Actions weekly. Publish reviewed version tags; callers pin immutable SHAs and Dependabot proposes upgrades. No automatic merging.
- release.yml: manual workflow_dispatch only, current default branch, vMAJOR.MINOR.PATCH tag and generated notes. Caller must require successful CI and security jobs via needs.
- release-please.yml: optional conventional-commit automation; use a narrowly scoped GitHub App token or dedicated fine-grained token supplied as RELEASE_PLEASE_TOKEN. Do not copy credentials. Confirm bot PRs actually run checks before enabling protected release workflows; default GITHUB_TOKEN events may not trigger downstream workflows.
- publish-image.yml: opt-in manual GHCR publication with immutable commit-SHA tag and production environment; caller needs CI and security. Publishing an image does not deploy to a host.
- deploy-pages.yml: opt-in manual Pages Direct Upload for main, npm project with dist/out/build output; caller needs CI/security. Configure scoped Cloudflare API token/account ID, existing Direct Upload project, production environment protections as available. Build job does not receive deploy credentials. Hidden files are omitted from upload by default; adapt and review if needed.
- Host deployment and rollback are intentionally project-specific. Do not attach public CI to a persistent personal Mac runner.

See the private dev-environment github/ guide for safe installation. All deployment features are opt-in.