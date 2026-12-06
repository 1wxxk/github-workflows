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
## v1.1 quality and supply-chain policy

Reusable additions:
- dependencies.yml: checksum-pinned OSV, manifest/lockfile prerequisite, fail on findings.
- workflow-quality.yml: checksum-pinned actionlint and offline high-severity zizmor.
- source-analysis.yml: opt-in Semgrep registry rules and Trivy filesystem/IaC.
- pr-title.yml: Conventional Commit PR-title validation, non-PR events pass explicitly.
- sbom.yml: CycloneDX source SBOM, reject empty results.
- ci.yml: optional coverage-min, report-path conventions documented in dev-environment.
- publish-image.yml: Buildx SBOM and minimal provenance; outputs image name and digest.
- publish-image-attested.yml: optional signed GitHub provenance for public repositories.
- validate-workflows.yml: repository self-checks on PRs and main.

External actions are pinned to commit SHAs; downloaded scanner binaries are pinned to
release versions and SHA-256 hashes. Review binary pins manually on updates. Dependabot
uses weekly checks and a 7-day cooldown for version updates (not security updates).
Semgrep registry rules and vulnerability databases change over time. Scanner success
does not prove the absence of vulnerabilities. Source manifests may omit dependencies;
use appropriate lockfiles and project-specific scans. Coverage reports are stack-specific
and empty reports fail. No existing caller is automatically migrated.

## P0/P1 repository hardening

- Public GitHub-hosted workflow jobs use checksum-pinned Actions and Harden-Runner
  in audit mode; it provides visibility, not outbound blocking. Private callers skip
  the external monitoring agent. Review telemetry and network policy before block mode.
- Dependency Review compares PR dependencies and blocks newly introduced HIGH/CRITICAL
  known vulnerabilities. License checks support explicit deny-licenses; no universal
  license deny-list is imposed.
- License inventory uses Trivy, reports findings without declaring legal compatibility.
  Scheduled central audits run Trivy filesystem/IaC and license inventory weekly.
- Repository-native CodeQL, Dependabot security updates, private vulnerability
  reporting and immutable releases are enabled separately. Existing releases are
  not retroactively declared immutable. Required PR checks protect the main branch.
- Use project-specific scheduled OSV/Trivy audits for application manifests; this
  repository has no application package lockfile.
