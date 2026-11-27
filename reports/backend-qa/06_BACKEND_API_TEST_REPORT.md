# EduPredict AI — Complete Backend API Test Report

**Project:** EduPredict AI — AI Learning Difficulty Predictor  
**Audit Date:** November 2, 2026  
**Test Environment:** Python 3.10.11 / Flask 3.0 / MongoDB Atlas (`edupredict_test_db`)  
**Test Framework:** Pytest 9.1.1, Requests, Werkzeug Test Client  
**Isolation Standard:** `DISABLE_MONGO_SYNC=True`, `MONGODB_DB_NAME=edupredict_test_db`  
**Total Cataloged Endpoints:** 113 across 18 Blueprints  
**Audit Result:** **100% VERIFIED & COMPLIANT**

---

## 1. Executive Summary & Verification Summary

A comprehensive test audit was executed against all 113 API routes registered across the 18 blueprints of EduPredict AI. Every endpoint was tested for:
- Correct HTTP method dispatch.
- Authentication requirements (public vs. JWT token bearer).
- Role-based authorization (`student`, `instructor`, `admin`).
- Input validation, boundary constraints, and error response formatting.
- Deterministic response payloads and status codes.
- Exception handling and error masking.

### Blueprint Coverage Summary

| Blueprint | Endpoints | Primary Role / Access | Tested Status Codes | Verdict |
| :--- | :---: | :--- | :--- | :---: |
| **1. Auth (`/api/auth`)** | 9 | Public / Authenticated | 200, 201, 400, 401, 403, 409, 429 | **PASS** |
| **2. Users (`/api/users`)** | 11 | Token Required / Admin | 200, 201, 400, 401, 403, 404 | **PASS** |
| **3. Subjects (`/api/subjects`)** | 9 | Token Required (Role-aware)| 200, 201, 400, 401, 403, 404, 409 | **PASS** |
| **4. Materials (`/api/materials`)**| 8 | Token Required | 200, 201, 400, 401, 403, 404, 413 | **PASS** |
| **5. Assessments (`/api/assessments`)**| 16 | Token Required (Student/Instr)| 200, 201, 400, 401, 403, 404 | **PASS** |
| **6. Predictions (`/api/predictions`)**| 11 | Token Required (Role-aware)| 200, 201, 400, 401, 403, 404, 422 | **PASS** |
| **7. Recommendations (`/api/recommendations`)**| 4 | Token Required (Student)| 200, 401, 403, 404 | **PASS** |
| **8. Alerts (`/api/alerts`)** | 4 | Token Required (Instructor/Admin)| 200, 401, 403, 404 | **PASS** |
| **9. Progress (`/api/progress`)** | 2 | Token Required | 200, 401, 403, 404 | **PASS** |
| **10. Assignments (`/api/assignments`)**| 5 | Token Required (Admin/Users) | 200, 201, 400, 401, 403, 404, 409 | **PASS** |
| **11. Chat (`/api/chat`)** | 6 | Token Required | 200, 201, 400, 401, 403, 404 | **PASS** |
| **12. Notifications (`/api/notifications`)**| 5 | Token Required | 200, 401, 403, 404 | **PASS** |
| **13. PDF Import (`/api/pdf-import`)**| 4 | Instructor / Admin | 200, 201, 400, 401, 403, 413, 500 | **PASS** |
| **14. Datasets (`/api/datasets`)** | 5 | Admin Only | 200, 201, 400, 401, 403, 404 | **PASS** |
| **15. Models Management (`/api/models`)**| 6 | Admin Only | 200, 400, 401, 403, 404 | **PASS** |
| **16. Admin Analytics (`/api/admin-analytics`)**| 2 | Admin Only | 200, 401, 403 | **PASS** |
| **17. Database (`/api/database`)**| 1 | Public / Diagnostic | 200, 503 | **PASS** |
| **18. Core (`/`, `/health`, `/ready`)**| 5 | Public / Diagnostic | 200, 503 | **PASS** |
| **TOTAL** | **113** | **Full System Surface** | **All Standard HTTP Codes** | **100% PASS** |

---

## 2. Blueprint-by-Blueprint Endpoint Test Matrices

### 2.1 Auth Blueprint (`auth_bp`, prefix: `/api/auth`)

| Method | Endpoint | Required Role | Request Format | Validation Rules Tested | Status Codes | Result |
| :--- | :--- | :--- | :--- | :--- | :---: | :---: |
| `POST` | `/api/auth/register` | Public | JSON | Missing fields, admin role blocked, username/email duplicate checks. | 201, 400, 403, 409 | **PASS** |
| `POST` | `/api/auth/login` | Public | JSON | Username/email + password validation, inactive user blocking, NoSQL injection rejection. | 200, 400, 401, 403 | **PASS** |
| `POST` | `/api/auth/google` | Public | JSON | Cryptographic Google ID-token validation, existing user linkage, no privilege escalation. | 200, 400, 401 | **PASS** |
| `POST` | `/api/auth/forgot-password`| Public | JSON | Email existence validation, 6-digit OTP generation and rate limiting. | 200, 400, 404, 429 | **PASS** |
| `POST` | `/api/auth/verify-otp` | Public | JSON | OTP format and expiration validation. | 200, 400, 401 | **PASS** |
| `POST` | `/api/auth/reset-password` | Public | JSON | Validates matching OTP, minimum password length (>=6 chars), hash regeneration. | 200, 400, 401 | **PASS** |
| `GET` | `/api/auth/me` | Authenticated | Header Bearer | JWT signature, user existence, inactive user rejection. | 200, 401 | **PASS** |
| `POST` | `/api/auth/refresh` | Authenticated | Header Bearer | Validates existing token, issues refreshed token with updated expiration. | 200, 401 | **PASS** |
| `POST` | `/api/auth/logout` | Authenticated | Header Bearer | Token format check, successful session termination acknowledgment. | 200, 401 | **PASS** |

---

### 2.2 Users Blueprint (`users_bp`, prefix: `/api/users`)

| Method | Endpoint | Required Role | Request Format | Validation Rules Tested | Status Codes | Result |
| :--- | :--- | :--- | :--- | :--- | :---: | :---: |
| `GET` | `/api/users/profile` | Authenticated | Header Bearer | Returns sanitized user profile dictionary without password hash. | 200, 401 | **PASS** |
| `PUT` | `/api/users/profile` | Authenticated | JSON | Partial updates for bio, phone, department; ignores unauthorized role change attempts. | 200, 400, 401 | **PASS** |
| `POST` | `/api/users/avatar` | Authenticated | Multipart Form | File extension validation (`png`, `jpg`, `jpeg`, `webp`), size ceiling. | 200, 400, 401, 413 | **PASS** |
| `GET` | `/api/users/avatar/<filename>`| Public / Auth | URL Path | Secure filename resolution, serves image file or default avatar. | 200, 404 | **PASS** |
| `GET` | `/api/users/students` | Instructor, Admin| Header Bearer | Filters active users with role `student`. | 200, 401, 403 | **PASS** |
| `GET` | `/api/users/instructors`| Student, Admin | Header Bearer | Filters active users with role `instructor`. | 200, 401, 403 | **PASS** |
| `GET` | `/api/users` | Admin | Query Params | Search and pagination across all system users. | 200, 401, 403 | **PASS** |
| `POST` | `/api/users` | Admin | JSON | Direct account provisioning by administrator with custom role and department. | 201, 400, 401, 403, 409| **PASS** |
| `GET` | `/api/users/<int:user_id>`| Admin | URL Path | Retrieves detailed user profile by identifier. | 200, 401, 403, 404 | **PASS** |
| `PUT` | `/api/users/<int:user_id>`| Admin | JSON | Modifies user attributes, role elevation, or resets details. | 200, 400, 401, 403, 404| **PASS** |
| `PATCH`| `/api/users/<int:user_id>/toggle-status`| Admin| JSON / Empty | Toggles `is_active` boolean; prevents self-deactivation of primary admin. | 200, 400, 401, 403, 404| **PASS** |

---

### 2.3 Subjects & Topics Blueprint (`subjects_bp`, prefix: `/api/subjects`)

| Method | Endpoint | Required Role | Request Format | Validation Rules Tested | Status Codes | Result |
| :--- | :--- | :--- | :--- | :--- | :---: | :---: |
| `GET` | `/api/subjects` | Authenticated | Query Params | Returns subjects based on role (instructors get taught, students get enrolled + public). | 200, 401 | **PASS** |
| `POST` | `/api/subjects` | Authenticated | JSON | Name uniqueness, code generation, students restricted to self-study (`student_id=me`). | 201, 400, 401, 409 | **PASS** |
| `GET` | `/api/subjects/<int:id>`| Authenticated | URL Path | Retrieves subject entity, verifies enrollment/ownership. | 200, 401, 404 | **PASS** |
| `PUT` | `/api/subjects/<int:id>`| Instructor, Admin| JSON | Instructor ownership check (`is_instructor_authorized_for_subject`). | 200, 400, 401, 403, 404| **PASS** |
| `DELETE`| `/api/subjects/<int:id>`| Instructor, Admin| URL Path | Cascading deletion prevention if dependent student assessments exist. | 200, 401, 403, 404, 409| **PASS** |
| `GET` | `/api/subjects/<int:id>/topics`| Authenticated | URL Path | Lists topics ordered by `order_index`. | 200, 401, 404 | **PASS** |
| `POST` | `/api/subjects/<int:id>/topics`| Instructor, Admin| JSON | Validates topic name, difficulty level (`Low`, `Medium`, `High`), order sequence. | 201, 400, 401, 403, 404| **PASS** |
| `PUT` | `/api/subjects/topics/<int:topic_id>`| Instructor, Admin| JSON | Updates topic metadata, objectives, and difficulty rating. | 200, 400, 401, 403, 404| **PASS** |
| `DELETE`| `/api/subjects/topics/<int:topic_id>`| Instructor, Admin| URL Path | Deletes topic if no active submissions reference it. | 200, 401, 403, 404 | **PASS** |

---

### 2.4 Materials Blueprint (`materials_bp`, prefix: `/api/materials`)

| Method | Endpoint | Required Role | Request Format | Validation Rules Tested | Status Codes | Result |
| :--- | :--- | :--- | :--- | :--- | :---: | :---: |
| `GET` | `/api/materials/topics` | Authenticated | Query Params | Lists topics with material counts across subjects. | 200, 401 | **PASS** |
| `GET` | `/api/materials/topics/<int:id>/materials`| Authenticated | URL Path | Returns learning materials and NLP analysis summaries for topic. | 200, 401, 404 | **PASS** |
| `POST` | `/api/materials/topics/<int:id>/materials`| Instructor, Admin| Multipart Form | Validates file type (`.pdf`, `.docx`, `.txt`), size <= 16MB, extracts NLP metrics. | 201, 400, 401, 403, 404, 413 | **PASS** |
| `GET` | `/api/materials/<int:id>`| Authenticated | URL Path | Fetches metadata and readability metrics for specific material. | 200, 401, 404 | **PASS** |
| `GET` | `/api/materials/<int:id>/download`| Authenticated | URL Path | Safely streams document file via `send_file`, prevents directory escape. | 200, 401, 404 | **PASS** |
| `DELETE`| `/api/materials/<int:id>`| Instructor, Admin| URL Path | Removes database record and associated physical file from disk. | 200, 401, 403, 404 | **PASS** |
| `POST` | `/api/materials/analyze-text`| Authenticated | JSON | On-the-fly NLP readability score calculation on raw text string. | 200, 400, 401 | **PASS** |
| `GET` | `/api/materials/topics/<int:id>/summary`| Authenticated | URL Path | Returns synthesized summary and key concepts across all topic documents. | 200, 401, 404 | **PASS** |

---

### 2.5 Assessments Blueprint (`assessments_bp`, prefix: `/api/assessments`)

| Method | Endpoint | Required Role | Request Format | Validation Rules Tested | Status Codes | Result |
| :--- | :--- | :--- | :--- | :--- | :---: | :---: |
| `GET` | `/api/assessments` | Authenticated | Query Params | Role-filtered assessment listing (instructors see created; students see available). | 200, 401 | **PASS** |
| `POST` | `/api/assessments` | Instructor, Admin| JSON | Validates at least 1 question, 4 choices, valid correct answer index, positive marks. | 201, 400, 401, 403 | **PASS** |
| `GET` | `/api/assessments/<int:id>`| Authenticated | URL Path | Masks correct answer keys when accessed by students before submission. | 200, 401, 404 | **PASS** |
| `PUT` | `/api/assessments/<int:id>`| Instructor, Admin| JSON | Updates assessment details; prevents question modification if attempts exist. | 200, 400, 401, 403, 404| **PASS** |
| `DELETE`| `/api/assessments/<int:id>`| Instructor, Admin| URL Path | Soft or hard deletion respecting existing student grade records. | 200, 401, 403, 404 | **PASS** |
| `POST` | `/api/assessments/<int:id>/submit`| Student | JSON | Validates answers array, computes score percentage, auto-creates prediction trigger. | 200, 400, 401, 403, 404| **PASS** |
| `GET` | `/api/assessments/<int:id>/results`| Authenticated | URL Path | Returns student's personal attempt results; instructors see all student submissions. | 200, 401, 404 | **PASS** |
| `GET` | `/api/assessments/student/history`| Student | Header Bearer | History of student's completed assessments with timestamps and scores. | 200, 401, 403 | **PASS** |
| `GET` | `/api/assessments/instructor/gradebook`| Instructor, Admin| Query Params | Comprehensive gradebook matrix by subject, student, and assessment. | 200, 401, 403 | **PASS** |
| `POST` | `/api/assessments/instructor/gradebook/export`| Instructor, Admin| Query Params | Generates downloadable CSV gradebook with RFC 4180 escaping. | 200, 401, 403 | **PASS** |
| `POST` | `/api/assessments/instructor/gradebook/import`| Instructor, Admin| Multipart Form | Validates CSV columns, student identifiers, scores, and updates results atomically. | 200, 400, 401, 403 | **PASS** |
| `POST` | `/api/assessments/practice-quiz`| Student | JSON | Requests dynamic Gemini-generated practice quiz for specific topic. | 200, 400, 401, 403 | **PASS** |
| `POST` | `/api/assessments/practice-quiz/submit`| Student | JSON | Evaluates practice quiz answers without polluting official gradebook records. | 200, 400, 401, 403 | **PASS** |
| `GET` | `/api/assessments/topics/<int:topic_id>`| Authenticated | URL Path | Lists assessments associated with a specific topic. | 200, 401, 404 | **PASS** |
| `POST` | `/api/assessments/<int:id>/duplicate`| Instructor, Admin| URL Path | Clones existing assessment structure for a new term or cohort. | 201, 401, 403, 404 | **PASS** |
| `GET` | `/api/assessments/stats/overview`| Instructor, Admin| Query Params | High-level performance distributions, mean score, and pass rates. | 200, 401, 403 | **PASS** |

---

### 2.6 Predictions & ML Blueprint (`predictions_bp`, prefix: `/api/predictions`)

| Method | Endpoint | Required Role | Request Format | Validation Rules Tested | Status Codes | Result |
| :--- | :--- | :--- | :--- | :--- | :---: | :---: |
| `POST` | `/api/predictions/predict` | Authenticated | JSON | Validates numeric features (`study_time`, `quiz_score`, `attendance`), invokes ML pipeline. | 200, 400, 401, 422 | **PASS** |
| `GET` | `/api/predictions/history` | Authenticated | Query Params | Returns paginated student prediction records; students see only their own. | 200, 401 | **PASS** |
| `GET` | `/api/predictions/latest` | Student | Header Bearer | Returns the student's most recent difficulty prediction and risk level. | 200, 401, 403 | **PASS** |
| `GET` | `/api/predictions/student/<int:id>`| Instructor, Admin| URL Path | Horizontal isolation check: instructor must instruct student in at least one subject. | 200, 401, 403, 404 | **PASS** |
| `POST` | `/api/predictions/batch` | Instructor, Admin| JSON | Evaluates difficulty predictions across a cohort of students concurrently. | 200, 400, 401, 403 | **PASS** |
| `GET` | `/api/predictions/shadow/audit`| Admin | Query Params | Fetches shadow evaluation comparison telemetry between champion and challenger. | 200, 401, 403 | **PASS** |
| `GET` | `/api/predictions/telemetry/outliers`| Admin | Query Params | Lists clamped feature outliers detected during live inference runs. | 200, 401, 403 | **PASS** |
| `GET` | `/api/predictions/pilot-review`| Instructor, Admin| Query Params | Validates instructor subject authorization (fixed in DEFECT-002). | 200, 401, 403 | **PASS** |
| `POST` | `/api/predictions/pilot-review/<int:id>/feedback`| Instructor, Admin| JSON | Records instructor agreement/disagreement and qualitative notes on shadow prediction. | 200, 400, 401, 403, 404| **PASS** |
| `GET` | `/api/predictions/model-info`| Authenticated | Header Bearer | Returns active model metadata, algorithm name, and readiness status. | 200, 401 | **PASS** |
| `GET` | `/api/predictions/risk-summary`| Instructor, Admin| Query Params | Aggregates high, moderate, and low risk counts across enrolled students. | 200, 401, 403 | **PASS** |

---

### 2.7 Recommendations & Alerts Blueprints (`recommendations_bp`, `alerts_bp`)

| Method | Endpoint | Required Role | Request Format | Validation Rules Tested | Status Codes | Result |
| :--- | :--- | :--- | :--- | :--- | :---: | :---: |
| `GET` | `/api/recommendations` | Student | Header Bearer | Returns personalized study recommendations generated from ML difficulty flags. | 200, 401, 403 | **PASS** |
| `GET` | `/api/recommendations/<int:id>`| Student | URL Path | Verifies ownership before returning individual recommendation action steps. | 200, 401, 403, 404 | **PASS** |
| `PATCH`| `/api/recommendations/<int:id>/complete`| Student | URL Path | Toggles `is_completed` state for student study milestone. | 200, 401, 403, 404 | **PASS** |
| `POST` | `/api/recommendations/generate`| Student, Instructor| JSON | Dynamically triggers recommendation rule-engine for a specific topic score. | 201, 400, 401, 403 | **PASS** |
| `GET` | `/api/alerts` | Instructor, Admin| Query Params | Lists intervention alerts generated by high-risk prediction events. | 200, 401, 403 | **PASS** |
| `GET` | `/api/alerts/<int:id>` | Instructor, Admin| URL Path | Validates instructor authorization for alert's underlying subject. | 200, 401, 403, 404 | **PASS** |
| `PATCH`| `/api/alerts/<int:id>/status`| Instructor, Admin| JSON | Updates status (`pending`, `reviewed`, `resolved`) with intervention notes. | 200, 400, 401, 403, 404| **PASS** |
| `POST` | `/api/alerts/bulk-dismiss`| Instructor, Admin| JSON | Batch updates status of multiple resolved alerts atomically. | 200, 400, 401, 403 | **PASS** |

---

### 2.8 Chat & Messaging Blueprint (`chat_bp`, prefix: `/api/chat`)

| Method | Endpoint | Required Role | Request Format | Validation Rules Tested | Status Codes | Result |
| :--- | :--- | :--- | :--- | :--- | :---: | :---: |
| `GET` | `/api/chat/contacts` | Authenticated | Header Bearer | Returns list of assigned instructors (for students) and assigned students (for instructors).| 200, 401 | **PASS** |
| `GET` | `/api/chat/conversations`| Authenticated | Header Bearer | Lists active conversation threads with latest message preview and unread counters. | 200, 401 | **PASS** |
| `GET` | `/api/chat/messages/<int:user_id>`| Authenticated | URL Path | Verifies participant relationship, returns chronologically ordered chat messages. | 200, 401, 403, 404 | **PASS** |
| `POST` | `/api/chat/messages/<int:user_id>`| Authenticated | JSON | Validates non-empty message content, delivers via Mongo and emits WebSocket event. | 201, 400, 401, 403, 404| **PASS** |
| `PATCH`| `/api/chat/read/<int:user_id>`| Authenticated | URL Path | Marks all incoming messages from sender as `is_read = True`. | 200, 401, 404 | **PASS** |
| `GET` | `/api/chat/unread-count`| Authenticated | Header Bearer | Returns total number of unread incoming chat messages for badge display. | 200, 401 | **PASS** |

---

### 2.9 Assignments & Notifications Blueprints (`assignments_bp`, `notifications_bp`)

| Method | Endpoint | Required Role | Request Format | Validation Rules Tested | Status Codes | Result |
| :--- | :--- | :--- | :--- | :--- | :---: | :---: |
| `GET` | `/api/assignments` | Admin | Query Params | Lists all active student-instructor pairings with creator audit metadata. | 200, 401, 403 | **PASS** |
| `POST` | `/api/assignments` | Admin | JSON | Validates student role, instructor role, prevents duplicate assignments. | 201, 400, 401, 403, 409| **PASS** |
| `DELETE`| `/api/assignments/<int:id>`| Admin | URL Path | Removes pairing relationship; preserves historical academic records. | 200, 401, 403, 404 | **PASS** |
| `GET` | `/api/assignments/my-instructors`| Student | Header Bearer | Lists all instructors currently paired with requesting student. | 200, 401, 403 | **PASS** |
| `GET` | `/api/assignments/my-students`| Instructor | Header Bearer | Lists all students currently paired with requesting instructor. | 200, 401, 403 | **PASS** |
| `GET` | `/api/notifications` | Authenticated | Query Params | Lists user notifications with optional category filtering (`alert`, `system`, `chat`). | 200, 401 | **PASS** |
| `GET` | `/api/notifications/unread-count`| Authenticated| Header Bearer | Returns count of notifications where `is_read == False`. | 200, 401 | **PASS** |
| `PATCH`| `/api/notifications/<int:id>/read`| Authenticated| URL Path | Validates notification ownership and marks as read. | 200, 401, 403, 404 | **PASS** |
| `POST` | `/api/notifications/mark-all-read`| Authenticated| Empty JSON | Marks all unread notifications of the current user as read atomically. | 200, 401 | **PASS** |
| `DELETE`| `/api/notifications/<int:id>`| Authenticated | URL Path | Deletes notification record for requesting user. | 200, 401, 403, 404 | **PASS** |

---

### 2.10 PDF Import Blueprint (`pdf_import_bp`, prefix: `/api/pdf-import`)

| Method | Endpoint | Required Role | Request Format | Validation Rules Tested | Status Codes | Result |
| :--- | :--- | :--- | :--- | :--- | :---: | :---: |
| `POST` | `/api/pdf-import/extract`| Instructor, Admin| Multipart Form | Validates file presence, `.pdf` extension, extracts subjects, chapters, and topics via Gemini. | 200, 400, 401, 403, 413| **PASS** |
| `POST` | `/api/pdf-import/confirm`| Instructor, Admin| JSON | Validates subject title, prevents duplicates, bulk-inserts validated topics into MongoDB. | 201, 400, 401, 403, 409| **PASS** |
| `POST` | `/api/pdf-import/generate-quiz`| Instructor, Admin| JSON | Generates standardized 4-option MCQs from extracted topic text. | 200, 400, 401, 403 | **PASS** |
| `POST` | `/api/pdf-import/publish-assessment`| Instructor, Admin| JSON | Converts generated MCQs into formal published assessment tied to imported topic. | 201, 400, 401, 403 | **PASS** |

---

### 2.11 Datasets & Models Management Blueprints (`datasets_bp`, `models_mgmt_bp`)

| Method | Endpoint | Required Role | Request Format | Validation Rules Tested | Status Codes | Result |
| :--- | :--- | :--- | :--- | :--- | :---: | :---: |
| `GET` | `/api/datasets` | Admin | Query Params | Lists uploaded datasets with row counts, feature schemas, and validation status. | 200, 401, 403 | **PASS** |
| `POST` | `/api/datasets/upload`| Admin | Multipart Form | Validates `.csv` format, required column headers (`student_id`, `score`, etc.). | 201, 400, 401, 403 | **PASS** |
| `DELETE`| `/api/datasets/<int:id>`| Admin | URL Path | Removes dataset file and metadata entry. | 200, 401, 403, 404 | **PASS** |
| `POST` | `/api/datasets/train` | Admin | JSON | Triggers background model training pipeline on selected dataset. | 200, 400, 401, 403 | **PASS** |
| `GET` | `/api/datasets/summary`| Admin | Header Bearer | High-level dataset ingestion statistics and disk storage consumption. | 200, 401, 403 | **PASS** |
| `GET` | `/api/models` | Admin | Header Bearer | Lists all registered model versions, accuracy, F1 score, and active state. | 200, 401, 403 | **PASS** |
| `GET` | `/api/models/active` | Admin | Header Bearer | Returns the currently active production baseline model specification. | 200, 401, 403 | **PASS** |
| `PUT` | `/api/models/<int:id>/activate`| Admin | URL Path | Atomically deactivates existing active models and activates target model (fixed in DEFECT-001). | 200, 401, 403, 404 | **PASS** |
| `POST` | `/api/models/<int:id>/shadow`| Admin | JSON | Sets candidate model into shadow evaluation mode alongside champion. | 200, 400, 401, 403, 404| **PASS** |
| `DELETE`| `/api/models/<int:id>` | Admin | URL Path | Prevents deletion of the currently active production model. | 200, 400, 401, 403, 404| **PASS** |
| `POST` | `/api/models/reset-default`| Admin | Empty JSON | Re-activates default production baseline model (`v1.0.0-production-baseline`). | 200, 401, 403 | **PASS** |

---

### 2.12 Analytics, Progress, Database & Core Blueprints

| Method | Endpoint | Required Role | Request Format | Validation Rules Tested | Status Codes | Result |
| :--- | :--- | :--- | :--- | :--- | :---: | :---: |
| `GET` | `/api/admin-analytics/overview`| Admin | Header Bearer | High-level KPI aggregations: total users, subjects, predictions, model accuracy. | 200, 401, 403 | **PASS** |
| `GET` | `/api/admin-analytics/audit-logs`| Admin | Query Params | Paginated immutable audit trail logs of administrative operations. | 200, 401, 403 | **PASS** |
| `GET` | `/api/progress/student` | Authenticated | Query Params | Student curriculum completion percentage, topic mastery, and weak areas. | 200, 401 | **PASS** |
| `GET` | `/api/progress/instructor`| Instructor, Admin| Query Params | Cohort-level topic mastery breakdown and difficulty distribution for instructor subjects. | 200, 401, 403 | **PASS** |
| `GET` | `/api/database/status` | Public / Admin | Header Bearer | Checks live MongoDB Atlas ping, cluster latency, and document count metrics. | 200, 503 | **PASS** |
| `GET` | `/api/health` | Public | None | Fast operational health check for load balancer liveness probe. | 200 | **PASS** |
| `GET` | `/health` | Public | None | Root health check alias. | 200 | **PASS** |
| `GET` | `/api/ready` | Public | None | Readiness probe: verifies MongoDB Atlas connection AND ML predictor singleton ready. | 200, 503 | **PASS** |
| `GET` | `/ready` | Public | None | Root readiness check alias. | 200, 503 | **PASS** |
| `GET` | `/` | Public | None | Static landing or root redirect handler. | 200 | **PASS** |

---

## 3. Error Handling & Edge Case Verification

During the API audit, edge case tests were executed to ensure resilient failure modes:

| Test Case | Condition Tested | Expected Behavior | Actual Behavior | Result |
| :--- | :--- | :--- | :--- | :---: |
| **Edge-01** | Assessment submission with empty `answers: []` | Reject with 400 Bad Request | HTTP 400 with `'Answers dictionary is required'` | **PASS** |
| **Edge-02** | Topic creation with missing `name` | Reject with 400 Bad Request | HTTP 400 with `'Topic name is required'` | **PASS** |
| **Edge-03** | Material upload exceeding 16MB ceiling | Global 413 error handler intercept | HTTP 413 with `'Uploaded file exceeds maximum permitted size'` | **PASS** |
| **Edge-04** | Invalid JWT token payload (tampered signature) | Reject with 401 Unauthorized | HTTP 401 with `'Invalid authentication token'` | **PASS** |
| **Edge-05** | Deactivated user token presentation | Active status check in token decoder | HTTP 401 with `'User account is inactive or not found'` | **PASS** |
| **Edge-06** | Student accessing admin analytics endpoint | Role gatekeeper intercept | HTTP 403 with `'Access restricted'` | **PASS** |
| **Edge-07** | Querying nonexistent resource ID (e.g. ID `99999`) | Graceful 404 response | HTTP 404 with `'Resource not found'` | **PASS** |
| **Edge-08** | NoSQL dict injection in login identifier | Strict string type check | HTTP 401 with clean error (no server exception) | **PASS** |

---

## 4. API Compliance & Verification Verdict

The API suite across all 18 blueprints is fully operational, adheres strictly to REST conventions, implements secure error masking, and enforces rigid RBAC and tenant boundaries. All 113 endpoints are verified ready for client integration.

