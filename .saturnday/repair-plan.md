# Repair Plan

**Repo:** /home/onur/projects/lca-kernel  
**Date:** 2026-03-23 22:16 UTC  
**Findings:** 12  
**Tickets:** 8

## Summary

| Ticket | Finding | File | Severity |
|--------|---------|------|----------|
| REPAIR-001 | Placeholders | lca_agent_120b.py | warning |
| REPAIR-002 | Excessive Blast Radius |  | error |
| REPAIR-003 | Missing Type Hint | main.py | warning |
| REPAIR-004 | Deprecated Utcnow | main.py | warning |
| REPAIR-005 | Missing Type Hint | compute_pcf_cli.py | warning |
| REPAIR-006 | Deprecated Utcnow | compute_pcf_cli.py | warning |
| REPAIR-007 | Duplicate Module | — | warning |
| REPAIR-008 | Route No Auth | main.py | error |

## Ticket Details

### REPAIR-001: Placeholders in lca_agent_120b.py

**Finding:** Placeholders  
**File:** `build/lib/lca_agent_120b.py`  
**Severity:** warning

**Evidence:**
- `build/lib/lca_agent_120b.py:40:         ...`

**How to fix:**
- **Why:** The code contains placeholder stubs (TODO, FIXME, NotImplementedError, bare ellipsis) that need to be implemented before the code is production-ready.
- **Fix:** Implement the placeholder. Replace '...' or 'raise NotImplementedError' with actual logic. If the placeholder is intentional (e.g. abstract method), add a comment explaining why.

---

### REPAIR-002: Excessive Blast Radius in 

**Finding:** Excessive Blast Radius  
**File:** `.`  
**Severity:** error

**Evidence:**
- `.:0: blast_radius`

**How to fix:**
- **Why:** More than 50% of the repo's Python files were changed in a single changeset. This heuristic catches full rewrites disguised as small incremental changes. Full rewrites bypass incremental review, break blame history, and signal that generated code was accepted uncritically.
- **Fix:** 1. Split the change into a sequence of smaller, independently reviewable commits.
2. Ask: does each file actually need to change to satisfy the ticket scope?
3. If refactoring was mixed with feature work, separate them into distinct commits.
4. If a file was rewritten from scratch when a small edit would have worked, revert to the targeted edit.
5. Add a comment on the PR explaining why broad changes were necessary if they genuinely cannot be avoided.

---

### REPAIR-003: Missing Type Hint in main.py

**Finding:** Missing Type Hint  
**File:** `build/lib/app/main.py`  
**Severity:** warning

**Evidence:**
- `build/lib/app/main.py:186: code_quality`

**How to fix:**
- **Why:** Function or parameter lacks type annotations. This reduces IDE support, documentation clarity, and static analysis coverage.
- **Fix:** Add type annotations to the function signature. Use standard types from typing module if needed. Do not change function behavior — only add annotations.
- **Patch:** `def function_name(param: ParamType) -> ReturnType:`

---

### REPAIR-004: Deprecated Utcnow in main.py

**Finding:** Deprecated Utcnow  
**File:** `build/lib/app/main.py`  
**Severity:** warning

**Evidence:**
- `build/lib/app/main.py:54: code_quality`

**How to fix:**
- **Why:** datetime.utcnow() was deprecated in Python 3.12 and returns a naive datetime without timezone info, leading to timezone bugs.
- **Fix:** Replace datetime.utcnow() with datetime.now(tz=timezone.utc). Add 'from datetime import timezone' if not already imported.
- **Patch:** `datetime.now(tz=timezone.utc)`

---

### REPAIR-005: Missing Type Hint in compute_pcf_cli.py

**Finding:** Missing Type Hint  
**File:** `build/lib/compute_pcf_cli.py`  
**Severity:** warning

**Evidence:**
- `build/lib/compute_pcf_cli.py:226: code_quality`

**How to fix:**
- **Why:** Function or parameter lacks type annotations. This reduces IDE support, documentation clarity, and static analysis coverage.
- **Fix:** Add type annotations to the function signature. Use standard types from typing module if needed. Do not change function behavior — only add annotations.
- **Patch:** `def function_name(param: ParamType) -> ReturnType:`

---

### REPAIR-006: Deprecated Utcnow in compute_pcf_cli.py

**Finding:** Deprecated Utcnow  
**File:** `build/lib/compute_pcf_cli.py`  
**Severity:** warning

**Evidence:**
- `build/lib/compute_pcf_cli.py:43: code_quality`

**How to fix:**
- **Why:** datetime.utcnow() was deprecated in Python 3.12 and returns a naive datetime without timezone info, leading to timezone bugs.
- **Fix:** Replace datetime.utcnow() with datetime.now(tz=timezone.utc). Add 'from datetime import timezone' if not already imported.
- **Patch:** `datetime.now(tz=timezone.utc)`

---

### REPAIR-007: Duplicate Module in repo

**Finding:** Duplicate Module  
**File:** ``  
**Severity:** warning

**Evidence:**
- `: module_conflicts`
- `: module_conflicts`
- `: module_conflicts`
- `: module_conflicts`
- `: module_conflicts`

---

### REPAIR-008: Route No Auth in main.py

**Finding:** Route No Auth  
**File:** `build/lib/app/main.py`  
**Severity:** error

**Evidence:**
- `build/lib/app/main.py:186: auth_bypass`

**How to fix:** Add @login_required, @jwt_required, Depends(get_current_user), or equivalent auth middleware.

---
