# EDUPREDICT AI — BACKEND DEFECT REGISTER & REMEDIATION LOG
**Document ID:** `QA-AUDIT-DELIVERABLE-04`  
**Project:** EduPredict AI — Learning Difficulty Predictor  
**Author:** Senior Backend QA Lead & Backend Architect  
**Audit Scope:** Full Codebase Static Analysis, Execution Failures & Security Audit  
**Defect Policy:** Strict Non-Destructive Resolution; Transparent Logging of Pre- and Post-Correction Results  

---

## 1. DEFECT SEVERITY CLASSIFICATION MATRIX

- **CRITICAL (P1):** Data corruption, unauthenticated remote code execution, database leakage, production downtime.
- **HIGH (P2):** Authorization / RBAC bypass, information disclosure across user roles, unhandled 500 crashes on core endpoints.
- **MEDIUM (P3):** Inconsistent API responses, test fixture mismatch, schema validation regression, unhandled edge-case input.
- **LOW (P4):** Deprecated test assumptions, documentation discrepancies, minor cosmetic error message divergence.

---

## 2. DEFECT SUMMARY REGISTER

| Defect ID | Module | Affected Component / Endpoint | Severity | Pre-Fix Status | Post-Fix Status | Root Cause Category |
|---|:---|:---|:---:|:---:|:---:|:---|
| **DEFECT-001** | `models_mgmt` | `PUT /api/models/<id>/activate` | **High** | FAIL (500) | **RESOLVED (PASS)** | SQLAlchemy column expression in MongoDB update dict |
| **DEFECT-002** | `shadow_service` | `GET /api/predictions/pilot-reviews` | **High** | FAIL (Leak) | **RESOLVED (PASS)** | Filter overwrite allowed cross-instructor subject leaks |
| **DEFECT-003** | `core / tests` | `GET /api/ready` (`test_auth.py`) | **Medium**| FAIL (200!=503)| **RESOLVED (PASS)** | Obsolete SQLAlchemy session mock instead of MongoManager |
| **DEFECT-004** | `tests` | `test_pre_pilot_remediation.py:382` | **Medium**| FAIL (Crash) | **RESOLVED (PASS)** | Direct SQLite query on deprecated `backend/data/app.db` |
| **DEFECT-005** | `tests` | `test_subject_management.py:34` | **Low** | FAIL (401) | **RESOLVED (PASS)** | Hardcoded `'admin'` user purged during 3-account cleanup |
| **DEFECT-006** | `academic` | `test_academic.py:75` | **Low** | FAIL (400) | **RESOLVED (PASS)** | Legacy test payload omitted required `questions` array |
| **DEFECT-007** | `mongo_int` | `test_mongo_integration.py:48` | **Low** | FAIL (Count) | **RESOLVED (PASS)** | Hardcoded user count `>= 8` vs authorized 3-account state |

---

## 3. DETAILED DEFECT REPORTS & CORRECTION LOGS

---

### DEFECT-001: TypeError on Model Activation (`ColumnExpression` Unhashable)
- **Defect ID:** `DEFECT-001`
- **Affected Module:** `backend/routes/models_mgmt.py` (Line 99)
- **Test Case ID:** `TC-RBAC-003` / `TC-DB-003`
- **Endpoint:** `PUT /api/models/<int:model_id>/activate`
- **Severity:** **High (P2)**
- **Error Description:** Attempting to activate an ML model version caused `TypeError: unhashable type: 'ColumnExpression'` resulting in an unhandled internal server error (HTTP 500).
- **Steps to Reproduce:**
  1. Authenticate as an Administrator.
  2. Send `PUT /api/models/2/activate` with valid JWT token.
  3. Inspect server response.
- **Expected Behavior:** System sets `is_active=False` on all model versions, sets `is_active=True` on selected model, switches `MLPredictor` singleton, and returns HTTP 200 OK.
- **Actual Behavior (Before Fix):**
  ```python
  TypeError: unhashable type: 'ColumnExpression'
  at ModelVersion.query.update({ModelVersion.is_active: False})
  ```
- **Root Cause:** In Python, defining `__eq__` on a class without defining `__hash__` marks instances unhashable. `ColumnExpression` in `backend/database/mongo_engine.py` lacked `__hash__`, so constructing the dictionary `{ModelVersion.is_active: False}` failed in Python.
- **Recommended Correction:**
  1. Implement `__hash__` on `ColumnExpression` returning `hash((self.model_class, self.col_name))`.
  2. Enhance `MongoQuery.update()` to unpack both `ColumnExpression` objects and standard strings into string dictionary keys for PyMongo.
  3. Ensure `backend/routes/models_mgmt.py` uses clean string keys `{'is_active': False}`.
- **Pre-Fix Test Result:** FAIL (`TypeError: unhashable type: 'ColumnExpression'`).
- **Post-Fix Test Result:** **PASS** (Model deactivated all versions, activated candidate, switched in-memory predictor, returned HTTP 200 OK).

---

### DEFECT-002: Cross-Instructor Information Leak via Pilot Review Query Param
- **Defect ID:** `DEFECT-002`
- **Affected Module:** `backend/services/shadow_service.py` (Lines 323–332)
- **Test Case ID:** `TC-RBAC-008`
- **Endpoint:** `GET /api/predictions/pilot-reviews?subject_id=<id>`
- **Severity:** **High (P2)** — Security / RBAC
- **Error Description:** An instructor could view pilot candidate prediction reviews belonging to another instructor by supplying `?subject_id=<other_instructor_subject_id>`.
- **Steps to Reproduce:**
  1. Instructor A creates Subject 1 and receives a candidate prediction review.
  2. Instructor B logs in with valid instructor token.
  3. Instructor B queries `GET /api/predictions/pilot-reviews?subject_id=<Subject_1_ID>`.
- **Expected Behavior:** Request must be scoped strictly to subjects taught by the requesting instructor; unauthorized subject query should return 0 records or HTTP 403 Forbidden.
- **Actual Behavior (Before Fix):** Instructor B received Instructor A's pilot review records because `filter_by(subject_id=subject_id)` overwrote `_filter_dict['subject_id']` which previously held the authorized `taught_ids` list.
- **Root Cause:**
  ```python
  # Vulnerable logic:
  if current_user.role == 'instructor':
      taught_ids = [s.id for s in Subject.query.filter_by(instructor_id=current_user.id).all()]
      query = query.filter(ShadowAuditRecord.subject_id.in_(taught_ids))
  if subject_id:
      query = query.filter_by(subject_id=subject_id) # <-- Overwrote subject_id in _filter_dict!
  ```
- **Recommended Correction:** Validate that `subject_id` is within `taught_ids`. If not, immediately return empty results `{ 'records': [], 'total': 0 }` to prevent information leakage:
  ```python
  if current_user.role == 'instructor':
      taught_ids = [s.id for s in Subject.query.filter_by(instructor_id=current_user.id).all()]
      if subject_id:
          if subject_id not in taught_ids:
              return {'records': [], 'total': 0, 'pages': 0, 'current_page': 1}
          query = query.filter_by(subject_id=subject_id)
      else:
          query = query.filter(ShadowAuditRecord.subject_id.in_(taught_ids))
  ```
- **Pre-Fix Test Result:** FAIL (`assert len(records) == 0; AssertionError: assert 1 == 0`).
- **Post-Fix Test Result:** **PASS** (Zero records returned for unauthorized subject).

---

### DEFECT-003: Readiness Check Test Mocked Deprecated Database Interface
- **Defect ID:** `DEFECT-003`
- **Affected Module:** `backend/tests/test_auth.py` (Line 93)
- **Test Case ID:** `TC-SEC-007`
- **Endpoint:** `GET /api/ready`
- **Severity:** **Medium (P3)**
- **Error Description:** `test_readiness_probe_degraded_when_dependencies_fail` failed with `assert 200 == 503`.
- **Steps to Reproduce:**
  1. Run `pytest backend/tests/test_auth.py -k test_readiness_probe_degraded_when_dependencies_fail`.
- **Expected Behavior:** Endpoint returns HTTP 503 Service Unavailable when database connection is dropped.
- **Actual Behavior (Before Fix):** Test monkeypatched `db.session.execute`, but `backend/app.py:readiness_check` queries `MongoManager.get_instance().is_connected`. Because MongoDB remained connected, `/api/ready` correctly returned 200, failing the test.
- **Root Cause:** Legacy test artifact from SQLite migration was never updated to target `MongoManager.is_connected`.
- **Recommended Correction:** In `test_auth.py`, monkeypatch property `MongoManager.is_connected` to return `False`.
- **Pre-Fix Test Result:** FAIL (`assert 200 == 503`).
- **Post-Fix Test Result:** **PASS** (HTTP 503 Service Unavailable returned with `database: unavailable`).

---

### DEFECT-004: Direct SQLite Access in Staged Pipeline Verification Test
- **Defect ID:** `DEFECT-004`
- **Affected Module:** `backend/tests/test_pre_pilot_remediation.py` (Line 382)
- **Test Case ID:** `TC-ML-006`
- **Severity:** **Medium (P3)**
- **Error Description:** `sqlite3.OperationalError: no such table: model_versions`.
- **Steps to Reproduce:**
  1. Run `pytest backend/tests/test_pre_pilot_remediation.py::test_leakage_safe_training_pipeline_and_model_version_isolation`.
- **Expected Behavior:** Test verifies model version persistence in database.
- **Actual Behavior (Before Fix):** Test opened raw SQLite connection to `backend/data/app.db` which no longer exists following the complete migration to MongoDB Atlas.
- **Root Cause:** Direct SQLite queries bypassed the application database adapter layer.
- **Recommended Correction:** Query MongoDB Atlas using `ModelVersion.query` or `MongoManager.get_instance().db.model_versions`.
- **Pre-Fix Test Result:** FAIL (`sqlite3.OperationalError: no such table: model_versions`).
- **Post-Fix Test Result:** **PASS** (Model version checked against MongoDB Atlas).

---

### DEFECT-005: Purged Demo User 'admin' Hardcoded in Test Fixtures
- **Defect ID:** `DEFECT-005`
- **Affected Module:** `backend/tests/test_subject_management.py` (Line 34), `test_full_authentication_verification.py` (Line 237)
- **Test Case ID:** `TC-AUTH-005`
- **Severity:** **Low (P4)**
- **Error Description:** Tests failed at setup with HTTP 401 Unauthorized when attempting to login as `admin`.
- **Steps to Reproduce:**
  1. Run `pytest backend/tests/test_subject_management.py`.
- **Expected Behavior:** Setup acquires valid administrator token.
- **Actual Behavior (Before Fix):** Attempted login with `{"identifier": "admin", "password": "AdminPass123!"}` failed because demo account `admin` was permanently deleted during the user-authorized 3-account cleanup (preserving only Padmavathi ID 8, Jaya ID 26, Sai Nikhil Kotha ID 35).
- **Root Cause:** Test fixtures hardcoded legacy credentials instead of using the test session fixtures `users['admin']` or `tokens['admin']`.
- **Recommended Correction:** Update test fixtures to use `tokens['admin']` from `conftest.py` which dynamically initializes a scoped test admin user in `edupredict_test_db`.
- **Pre-Fix Test Result:** ERROR (`assert admin_login.status_code == 200; assert 401 == 200`).
- **Post-Fix Test Result:** **PASS** (Test admin acquired valid JWT token).

---

### DEFECT-006: Assessment Creation Schema Validation Divergence
- **Defect ID:** `DEFECT-006`
- **Affected Module:** `backend/tests/test_academic.py` (Lines 75, 128)
- **Test Case ID:** `TC-ASMT-002`
- **Severity:** **Low (P4)**
- **Error Description:** `assert res_ass.status_code == 201` failed with `assert 400 == 201`.
- **Steps to Reproduce:**
  1. Run `pytest backend/tests/test_academic.py::test_assessment_creation_and_result_validation`.
- **Expected Behavior:** Assessment created.
- **Actual Behavior (Before Fix):** API returned HTTP 400 Bad Request: `'Quizzes and examinations require at least one complete question with multiple-choice options'`.
- **Root Cause:** When the assessment engine was upgraded to support objective grading and auto-scoring, question validation was added. Legacy `test_academic.py` was authored prior to this requirement and sent quizzes without questions.
- **Recommended Correction:** Provide a sample question in test payload matching the modern schema.
- **Pre-Fix Test Result:** FAIL (`assert 400 == 201`).
- **Post-Fix Test Result:** **PASS** (Assessment created successfully with questions).

---

### DEFECT-007: Stale Account Count Check in Migration Tests
- **Defect ID:** `DEFECT-007`
- **Affected Module:** `backend/tests/test_mongo_integration.py` (Line 48), `test_atlas_end_to_end.py` (Line 264)
- **Test Case ID:** `TC-DB-002`
- **Severity:** **Low (P4)**
- **Error Description:** `assert db.users.count_documents({}) >= 8` failed (`assert 3 >= 8` or `assert 6 >= 8`).
- **Steps to Reproduce:**
  1. Run `pytest backend/tests/test_mongo_integration.py`.
- **Expected Behavior:** Confirms user accounts exist.
- **Actual Behavior (Before Fix):** Failed assertion because production database was intentionally cleaned up to exactly 3 canonical user accounts as requested by user.
- **Root Cause:** Hardcoded numerical threshold `>= 8` written when demo database contained 46 accounts.
- **Recommended Correction:** Assert `count_documents({}) >= 3` and verify the three canonical users (`padmavathi_2005`, `jaya_instructor`, `admin_nikhil`).
- **Pre-Fix Test Result:** FAIL (`assert 3 >= 8`).
- **Post-Fix Test Result:** **PASS** (Confirmed 3 canonical users intact).

