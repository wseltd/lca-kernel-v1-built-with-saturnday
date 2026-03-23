# Evidence Pack Summary

- **Run ID**: review_20260323T221010Z
- **Mode**: review
- **Repo**: /home/onur/projects/lca-kernel
- **Disposition**: FAIL
- **Created**: 2026-03-23T22:10:10Z
- **Policy**: /home/onur/projects/lca-kernel/.saturnday-policy.yaml

## Check Results

| Check | Status | Severity | Findings | Time (s) |
|-------|--------|----------|----------|----------|
| syntax | PASS | error | 0 | 0.00 |
| secrets | PASS | error | 0 | 0.00 |
| placeholders | FAIL | warning | 1 | 0.00 |
| project_runnable | PASS | error | 0 | 0.00 |
| tests_pass | PASS | error | 0 | 0.00 |
| license | PASS | error | 0 | 0.00 |
| readme | PASS | error | 0 | 0.00 |
| readme_consistency | PASS | error | 0 | 0.00 |
| dead_code | PASS | error | 0 | 0.00 |
| blast_radius | FAIL | error | 1 | 0.00 |
| dependency_declaration | PASS | warning | 0 | 0.00 |
| ruff | PASS | warning | 0 | 0.00 |
| bandit | PASS | error | 0 | 0.00 |
| pip_audit | PASS | error | 0 | 0.00 |
| shellcheck | PASS | error | 0 | 0.00 |
| line_continuations | PASS | error | 0 | 0.00 |
| import_check | PASS | error | 0 | 0.00 |
| code_quality | FAIL | warning | 4 | 0.00 |
| stubs | PASS | warning | 0 | 0.00 |
| test_quality | PASS | warning | 0 | 0.00 |
| injection_scan | PASS | warning | 0 | 0.00 |
| version_pinning | PASS | warning | 0 | 0.00 |
| typosquat | PASS | warning | 0 | 0.00 |
| module_conflicts | FAIL | warning | 5 | 0.00 |
| python_version_compat | PASS | error | 0 | 0.00 |
| hardcoded_jwt | PASS | error | 0 | 0.00 |
| jwt_verification_policy | PASS | error | 0 | 0.00 |
| weak_randomness | PASS | error | 0 | 0.00 |
| cookie_security_hard | PASS | error | 0 | 0.00 |
| cookie_security_soft | PASS | warning | 0 | 0.00 |
| token_revocation | PASS | error | 0 | 0.00 |
| token_expiry | PASS | warning | 0 | 0.00 |
| csrf_state_change | PASS | error | 0 | 0.00 |
| oauth_flow_integrity | PASS | error | 0 | 0.00 |
| auth_bypass | FAIL | error | 1 | 0.00 |
| websocket_auth | PASS | error | 0 | 0.00 |
| rate_limit_wiring | PASS | error | 0 | 0.00 |
| rate_limit_backend_quality | PASS | warning | 0 | 0.00 |
| xss_check | PASS | warning | 0 | 0.00 |
| sql_injection | PASS | warning | 0 | 0.00 |
| user_enumeration | PASS | warning | 0 | 0.00 |
| client_trusted_logic | PASS | warning | 0 | 0.00 |
| idor_check | PASS | warning | 0 | 0.00 |
| security_event_logging | PASS | warning | 0 | 0.00 |
| frontend_secret_exposure | PASS | error | 0 | 0.00 |
| payment_secret_frontend | PASS | error | 0 | 0.00 |
| api_version_check | PASS | error | 0 | 0.00 |

## Issues

- **placeholders**: FAIL (severity=warning, findings=1)
- **blast_radius**: FAIL (severity=error, findings=1)
- **code_quality**: FAIL (severity=warning, findings=4)
- **module_conflicts**: FAIL (severity=warning, findings=5)
- **auth_bypass**: FAIL (severity=error, findings=1)
