# ADR-0001: Standardized Multi-Ecosystem Dependabot and Semver-Gated Auto-Merge

* **Status:** Accepted
* **Deciders:** Repository Maintainers & Security Governance
* **Date:** 2026-12-05

---

## 1. Context and Problem Statement
To keep open-source dependencies and GitHub Actions continuously patched without introducing breaking upgrades or PR fatigue, `jsoehner/crypto-lab` requires standardized Dependabot coverage across all detected ecosystems (github-actions, npm, pip) and safe automation for routine `minor` and `patch` updates.

## 2. Decision Drivers & Quality Attributes
* **Supply-Chain Security**: Enforce a 4-day cooldown on public package registries, pin GitHub Actions to full 40-character commit SHAs, and block unattended `major` version merges.
* **Operational Velocity**: Group `minor`/`patch` updates and automatically approve/merge passing updates once CI checks succeed.

## 3. Decision Outcome
Standardized `.github/dependabot.yml` across detected ecosystems (github-actions, npm, pip) with 4-day supply-chain cooldowns, `minor`/`patch` grouping, and Conventional Commit prefixes. Deployed SHA-pinned `.github/workflows/dependabot-auto-merge.yml` (`dependabot/fetch-metadata@25dd0e34f4fe68f24cc83900b1fe3fe149efef98` / `v3.1.0`) gated to immutable same-repo `dependabot[bot]` PRs for `semver-minor` and `semver-patch` bumps only.

## 4. Consequences & Trade-offs
* **Positive**: Routine patches and minor updates stay current automatically after passing CI and cooldown windows; breaking `major` updates always require manual review.
* **Trade-off**: Maintainers must review and merge `major` dependency PRs manually.
