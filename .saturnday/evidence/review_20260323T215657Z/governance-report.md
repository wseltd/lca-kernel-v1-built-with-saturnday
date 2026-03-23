# Saturnday Governance Report

- **Repo:** /home/onur/projects/lca-kernel
- **Date:** 2026-03-23T21:57:04Z
- **Saturnday version:** 0.3.7
- **Disposition:** FAIL
- **Run ID:** review_20260323T215657Z

## Summary

| Metric | Value |
|--------|-------|
| Checks run | 47 |
| Total findings | 5 |
| Passed | 43 |
| Warned / Skipped | 0 |
| Failed | 4 |

## Check Results

| Check | Status | Severity | Findings |
|-------|--------|----------|----------|
| syntax | PASS | error | 0 |
| secrets | PASS | error | 0 |
| placeholders | PASS | warning | 0 |
| project_runnable | PASS | error | 0 |
| tests_pass | PASS | error | 0 |
| license | FAIL | error | 1 |
| readme | FAIL | error | 2 |
| readme_consistency | PASS | error | 0 |
| dead_code | FAIL | error | 1 |
| blast_radius | PASS | error | 0 |
| dependency_declaration | PASS | warning | 0 |
| ruff | PASS | warning | 0 |
| bandit | PASS | error | 0 |
| pip_audit | PASS | error | 0 |
| shellcheck | PASS | error | 0 |
| line_continuations | PASS | error | 0 |
| import_check | PASS | error | 0 |
| code_quality | PASS | warning | 0 |
| stubs | PASS | warning | 0 |
| test_quality | PASS | warning | 0 |
| injection_scan | PASS | warning | 0 |
| version_pinning | PASS | warning | 0 |
| typosquat | PASS | warning | 0 |
| module_conflicts | PASS | warning | 0 |
| python_version_compat | FAIL | error | 1 |
| hardcoded_jwt | PASS | error | 0 |
| jwt_verification_policy | PASS | error | 0 |
| weak_randomness | PASS | error | 0 |
| cookie_security_hard | PASS | error | 0 |
| cookie_security_soft | PASS | warning | 0 |
| token_revocation | PASS | error | 0 |
| token_expiry | PASS | warning | 0 |
| csrf_state_change | PASS | error | 0 |
| oauth_flow_integrity | PASS | error | 0 |
| auth_bypass | PASS | error | 0 |
| websocket_auth | PASS | error | 0 |
| rate_limit_wiring | PASS | error | 0 |
| rate_limit_backend_quality | PASS | warning | 0 |
| xss_check | PASS | warning | 0 |
| sql_injection | PASS | warning | 0 |
| user_enumeration | PASS | warning | 0 |
| client_trusted_logic | PASS | warning | 0 |
| idor_check | PASS | warning | 0 |
| security_event_logging | PASS | warning | 0 |
| frontend_secret_exposure | PASS | error | 0 |
| payment_secret_frontend | PASS | error | 0 |
| api_version_check | PASS | error | 0 |

## Detailed Findings

### license

- `LICENSE:0` — No LICENSE file found. Every project must include a license.

### readme

- `README.md:0` — README.md is missing required section: Trade-Offs
- `README.md:0` — README.md is missing required section: Non-Goals

### dead_code

- `app/main.py:209` — Function 'pcf_endpoint' is defined but never referenced in any project file

### python_version_compat

- `bbox_step.py:33` — Uses list[str] syntax without 'from __future__ import annotations'. This requires Python 3.10+. Add the future import for 3.9 compatibility.

## Action Items

### Code fixes required

- **license**: 1 finding(s)
- **readme**: 2 finding(s)
- **dead_code**: 1 finding(s)
- **python_version_compat**: 1 finding(s)
