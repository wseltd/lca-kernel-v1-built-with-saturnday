# Saturnday Governance Report

- **Repo:** /home/onur/projects/lca-kernel
- **Date:** 2026-03-23T22:10:21Z
- **Saturnday version:** 0.3.7
- **Disposition:** FAIL
- **Run ID:** review_20260323T221010Z

## Summary

| Metric | Value |
|--------|-------|
| Checks run | 47 |
| Total findings | 12 |
| Passed | 42 |
| Warned / Skipped | 0 |
| Failed | 5 |

## Check Results

| Check | Status | Severity | Findings |
|-------|--------|----------|----------|
| syntax | PASS | error | 0 |
| secrets | PASS | error | 0 |
| placeholders | FAIL | warning | 1 |
| project_runnable | PASS | error | 0 |
| tests_pass | PASS | error | 0 |
| license | PASS | error | 0 |
| readme | PASS | error | 0 |
| readme_consistency | PASS | error | 0 |
| dead_code | PASS | error | 0 |
| blast_radius | FAIL | error | 1 |
| dependency_declaration | PASS | warning | 0 |
| ruff | PASS | warning | 0 |
| bandit | PASS | error | 0 |
| pip_audit | PASS | error | 0 |
| shellcheck | PASS | error | 0 |
| line_continuations | PASS | error | 0 |
| import_check | PASS | error | 0 |
| code_quality | FAIL | warning | 4 |
| stubs | PASS | warning | 0 |
| test_quality | PASS | warning | 0 |
| injection_scan | PASS | warning | 0 |
| version_pinning | PASS | warning | 0 |
| typosquat | PASS | warning | 0 |
| module_conflicts | FAIL | warning | 5 |
| python_version_compat | PASS | error | 0 |
| hardcoded_jwt | PASS | error | 0 |
| jwt_verification_policy | PASS | error | 0 |
| weak_randomness | PASS | error | 0 |
| cookie_security_hard | PASS | error | 0 |
| cookie_security_soft | PASS | warning | 0 |
| token_revocation | PASS | error | 0 |
| token_expiry | PASS | warning | 0 |
| csrf_state_change | PASS | error | 0 |
| oauth_flow_integrity | PASS | error | 0 |
| auth_bypass | FAIL | error | 1 |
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

### placeholders

- `build/lib/lca_agent_120b.py:40` — `        ...`

### blast_radius

- `.:0` — 12 Python files changed out of 8 total (150% of repo). This heuristic catches full rewrites disguised as small changes. Review whether a smaller, incremental edit would suffice.

### code_quality

- `build/lib/app/main.py:186` — Function 'pcf_endpoint' missing return type annotation
- `build/lib/app/main.py:54` — datetime.utcnow() is deprecated, use datetime.now(tz=timezone.utc)
- `build/lib/compute_pcf_cli.py:226` — Function 'main' missing return type annotation
- `build/lib/compute_pcf_cli.py:43` — datetime.utcnow() is deprecated, use datetime.now(tz=timezone.utc)

### module_conflicts

- `` — Module 'bom_mapper' exists in multiple directories: ['app/bom_mapper.py', 'build/lib/app/bom_mapper.py']
- `` — Module 'factor_mapper' exists in multiple directories: ['app/factor_mapper.py', 'build/lib/app/factor_mapper.py']
- `` — Module 'main' exists in multiple directories: ['app/main.py', 'build/lib/app/main.py']
- `` — Module 'compute_pcf_cli' exists in multiple directories: ['build/lib/compute_pcf_cli.py', 'compute_pcf_cli.py']
- `` — Module 'lca_agent_120b' exists in multiple directories: ['build/lib/lca_agent_120b.py', 'lca_agent_120b.py']

### auth_bypass

- `build/lib/app/main.py:186` — Route '/pcf' has no authentication decorator or Depends() auth.

## Action Items

### Code fixes required

- **placeholders**: 1 finding(s)
- **blast_radius**: 1 finding(s)
- **code_quality**: 4 finding(s)
- **module_conflicts**: 5 finding(s)
- **auth_bypass**: 1 finding(s)
