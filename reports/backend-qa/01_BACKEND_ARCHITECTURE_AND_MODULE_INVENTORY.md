# EDUPREDICT AI — BACKEND ARCHITECTURE & COMPLETE MODULE INVENTORY
**Document ID:** `QA-AUDIT-DELIVERABLE-01`  
**Project:** EduPredict AI — Learning Difficulty Predictor  
**Author:** Senior Backend QA Engineer & Backend Architect  
**Audit Date:** November 2026  
**System Status:** MongoDB Atlas Production / Hybrid LMS & ML Platform  

---

## 1. System Architecture Overview

EduPredict AI is built upon an enterprise Python Flask framework combined with asynchronous Flask-SocketIO event handling, a production-grade scikit-learn Machine Learning inference pipeline, Google GenAI (Gemini) foundational model integration, and a centralized MongoDB Atlas cloud data store.

### High-Level Architecture Diagram

```
+----------------------------------------------------------------------------------------------------+
|                                      CLIENT APPLICATION (Vite + React)                             |
|                           HTTP REST Requests (Axios Client) & WebSockets (Socket.IO)               |
+----------------------------------------------------------------------------------------------------+
                                            |                    |
                                            v (HTTP / HTTPS)     v (WebSocket Events)
+----------------------------------------------------------------------------------------------------+
|                                    FLASK APPLICATION BACKEND                                       |
|                                                                                                    |
|  [Entry Point] backend/app.py: create_app(Config)                                                  |
|  [Security Middleware] Security Headers, CORS, Rate Limiting, HTTP Error Handlers                  |
|  [Auth Middleware] JWT Validation (@token_required), RBAC Gatekeeper (@roles_required)             |
|                                                                                                    |
|  +----------------------------------------------------------------------------------------------+  |
|  |                                  18 REGISTERED BLUEPRINTS (113 ROUTES)                       |  |
|  |  auth, users, subjects, materials, assessments, predictions, recommendations, alerts,       |  |
|  |  progress, assignments, chat, notifications, pdf_import, datasets, models_mgmt,              |  |
|  |  admin_analytics, database, core                                                            |  |
|  +----------------------------------------------------------------------------------------------+  |
|                                                                                                    |
|  +-----------------------------+  +-------------------------------+  +--------------------------+  |
|  |      SERVICES SUBSYSTEM     |  |       ML & AI SUBSYSTEM       |  |     DATA ENGINE ADAPTER  |  |
|  | - PDF Curriculum Extraction |  | - MLPredictor (v1.0.0-prod)   |  | - MongoDatabaseAdapter   |  |
|  | - Content NLP Analyzer      |  | - OULAD Candidate (staged)    |  | - MongoManager           |  |
|  | - Gemini Quiz Generator     |  | - ShadowService               |  | - MongoQuery ORM Layer   |  |
|  | - Notification Dispatcher   |  | - Telemetry & Outliers       |  | - Connection Pool        |  |
|  | - Email Service (SMTP)      |  | - UCI Adapter Pipeline        |  | - Atomic Commits         |  |
|  +-----------------------------+  +-------------------------------+  +--------------------------+  |
+----------------------------------------------------------------------------------------------------+
                                            |                    |
                                            v                    v
+-------------------------------------------------------+  +-----------------------------------------+
|                  MONGODB ATLAS CLOUD                  |  |          LOCAL & CLOUD STORAGE          |
|  Cluster: edupredict_db                               |  | - artifacts/versions/ (Model Binaries)  |
|  Collections: users, subjects, topics, assessments,  |  | - data/uploads/ (Course Materials, PDFs)|
|  results, predictions, alerts, recommendations, chat  |  | - artifacts/evaluation_report.json      |
+-------------------------------------------------------+  +-----------------------------------------+
```

---

## 2. Application Entry Point & Configuration

- **Application Factory:** [`backend/app.py`](file:///c:/Users/LENOVO/Desktop/AI%20Learning%20Difficulty%20predictor/backend/app.py) -> `create_app(config_class=Config)`
- **Configuration Management:** [`backend/config.py`](file:///c:/Users/LENOVO/Desktop/AI%20Learning%20Difficulty%20predictor/backend/config.py)
  - `SECRET_KEY`: Session cryptographic signature key.
  - `JWT_SECRET_KEY`: HMAC-SHA256 signature key for bearer access tokens.
  - `JWT_ACCESS_TOKEN_EXPIRES`: Configured token lifecycle (default: 24 hours).
  - `MONGODB_URI`: Secure connection string to MongoDB Atlas replica set.
  - `MONGODB_DB_NAME`: Database namespace (`edupredict_db` for runtime; `edupredict_test_db` for isolated testing).
  - `MAX_CONTENT_LENGTH`: 16 MB upload restriction.
  - `GEMINI_API_KEY`: API key for Google GenAI LLM models.
  - `SMTP_HOST`, `SMTP_PORT`, `SMTP_USER`, `SMTP_PASSWORD`: Outbound email notification credentials.

---

## 3. Database Layer & Model Catalog

EduPredict AI utilizes an active-record object-document mapper (`MongoDatabaseAdapter` in `backend/database/mongo_engine.py`) backed by the official PyMongo client driver connected to MongoDB Atlas.

### Collection & Model Mapping

| # | Model Class | MongoDB Collection | Key Fields | Relationships / References |
|---|:---|:---|:---|:---|
| 1 | `User` | `users` | `id`, `username`, `email`, `password_hash`, `role`, `full_name`, `avatar_url`, `is_active` | Parent of Subjects, Results, Chat, Alerts |
| 2 | `StudentProfile` | `student_profiles` | `id`, `user_id`, `student_id_number`, `institution`, `department`, `academic_year` | 1-to-1 with `User` |
| 3 | `Subject` | `subjects` | `id`, `code`, `name`, `description`, `instructor_id`, `student_id`, `academic_term` | Belongs to `User` (Instructor or Student); Has many `Topic` |
| 4 | `Topic` | `topics` | `id`, `subject_id`, `name`, `order_index`, `difficulty_level`, `learning_objectives` | Belongs to `Subject`; Has many `LearningMaterial`, `Assessment` |
| 5 | `Assessment` | `assessments` | `id`, `subject_id`, `topic_id`, `title`, `max_marks`, `passing_marks`, `questions` | Belongs to `Subject`/`Topic`; Has many `StudentAssessmentResult` |
| 6 | `StudentAssessmentResult` | `student_assessment_results` | `id`, `assessment_id`, `student_id`, `marks_obtained`, `score_percentage`, `attempt_count` | Belongs to `Assessment` and `User` (Student) |
| 7 | `LearningMaterial` | `learning_materials` | `id`, `topic_id`, `title`, `file_type`, `file_path`, `flesch_kincaid_grade`, `key_concepts` | Belongs to `Topic`; uploaded by Instructor/Admin |
| 8 | `PredictionRecord` | `prediction_records` | `id`, `student_id`, `topic_id`, `predicted_difficulty`, `difficulty_score`, `model_version` | References `User` (Student) and `Topic` |
| 9 | `StudyRecommendation` | `study_recommendations` | `id`, `student_id`, `topic_id`, `title`, `action_steps`, `is_completed` | References `User` and `Topic` |
| 10 | `InstructorAlert` | `instructor_alerts` | `id`, `student_id`, `subject_id`, `severity`, `status`, `review_notes` | References `User` (Student) and `Subject` |
| 11 | `StudentInstructorAssignment`| `student_instructor_assignments`| `id`, `student_id`, `instructor_id`, `assigned_by`, `assigned_at` | Links Student and Instructor |
| 12 | `Conversation` | `conversations` | `id`, `participant_one_id`, `participant_two_id`, `last_message_at` | 1-to-1 chat channel between two Users |
| 13 | `ChatMessage` | `chat_messages` | `id`, `conversation_id`, `sender_id`, `content`, `is_read`, `created_at` | Belongs to `Conversation` |
| 14 | `Notification` | `notifications` | `id`, `user_id`, `title`, `message`, `category`, `is_read`, `link` | Belongs to `User` |
| 15 | `ModelVersion` | `model_versions` | `id`, `version_tag`, `algorithm`, `metrics`, `is_active`, `artifacts_path` | Standalone ML registry |
| 16 | `ShadowAuditRecord` | `shadow_audit_records` | `id`, `student_id`, `subject_id`, `topic_id`, `production_prediction`, `candidate_prediction` | Shadow ML telemetry |
| 17 | `OutlierTelemetryRecord` | `outlier_telemetry_records` | `id`, `student_id`, `topic_id`, `feature_name`, `raw_value`, `clamped_value` | Data drift & outlier telemetry |
| 18 | `AdminAuditLog` | `admin_audit_logs` | `id`, `user_id`, `action`, `resource_type`, `resource_id`, `timestamp` | Audit trails for admin actions |

---

## 4. Complete Route & Blueprint Inventory (113 Registered Endpoints)

The application registers 18 Blueprints delivering exactly 113 unique URL routes.

### Blueprint Summary
1. **`assessments`** (16 routes): Quizzes, exams, auto-grading, gradebook CSV import/export, AI practice quizzes.
2. **`users`** (11 routes): Profile management, avatar upload/serving, admin user CRUD, status toggling.
3. **`predictions`** (11 routes): Live inference, batch inference, shadow candidate testing, pilot reviews, telemetry.
4. **`auth`** (9 routes): Registration, login, Google OAuth, password recovery, OTP verification, password reset, logout.
5. **`subjects`** (9 routes): Subject & topic CRUD, personal student subjects, duplicate prevention.
6. **`materials`** (8 routes): File upload, NLP text analysis, readability metrics, key concept extraction.
7. **`models_mgmt`** (6 routes): Active model lookup, model activation, shadow mode configuration, training default.
8. **`chat`** (6 routes): Direct messaging, contacts directory, conversation history, read receipts.
9. **`core`** (5 routes): Health check (`/health`, `/api/health`), readiness probe (`/ready`, `/api/ready`), static files.
10. **`datasets`** (5 routes): Dataset listing, CSV upload, dataset deletion, training trigger.
11. **`notifications`** (5 routes): Notifications listing, unread counter, read status updates, deletion.
12. **`assignments`** (5 routes): Student-instructor pairing CRUD, student's instructors, instructor's students.
13. **`recommendations`** (4 routes): Student personalized action plans, completion status toggling.
14. **`alerts`** (4 routes): Early intervention alert detection, follow-ups, resolution status.
15. **`pdf_import`** (4 routes): Smart PDF upload, Gemini curriculum extraction, MCQ generation, assessment publishing.
16. **`progress`** (2 routes): Student and instructor performance analytics, mastery calculations.
17. **`admin_analytics`** (2 routes): High-level system overview stats, immutable audit logs.
18. **`database`** (1 route): Health check verifying live MongoDB Atlas connectivity and collection statistics.

---

## 5. Security & Authentication Architecture

- **Token Format:** RFC 7519 JSON Web Token (JWT) with HMAC-SHA256 signature (`HS256`).
- **Token Claims:** `sub` (User ID), `user_id`, `username`, `role`, `iat` (Issued At), `exp` (Expiration).
- **Password Hashing:** Multi-scheme support: `scrypt` (default Werkzeug generation with salt), `pbkdf2:sha256`, and `argon2`.
- **Role-Based Access Control:** Dual-decorator pattern:
  - `@token_required`: Authenticates token from `Authorization: Bearer <token>` or active session.
  - `@roles_required(*roles)`: Verifies `request.current_user.role in roles`. Throws `HTTP 403 Forbidden` if unauthorized.
- **HTTP Security Headers:**
  - `X-Content-Type-Options: nosniff`
  - `X-Frame-Options: SAMEORIGIN`
  - `X-XSS-Protection: 1; mode=block`
  - `Referrer-Policy: strict-origin-when-cross-origin`
- **Rate Limiting:** IP and endpoint based sliding-window bucket limiter (`backend/utils/rate_limiter.py`) returning `HTTP 429 Too Many Requests` with `Retry-After` header.

---

## 6. Machine Learning Architecture

- **Active Production Model:** `v1.0.0-production-baseline` (Random Forest Classifier).
- **Preprocessor Artifact:** `preprocessor.joblib` (Feature scaling, imputation, encoding).
- **Feature Vector (9 Core Features):**
  1. `quiz_score` (float 0.0 - 100.0)
  2. `assignment_score` (float 0.0 - 100.0)
  3. `exam_score` (float 0.0 - 100.0)
  4. `study_time_weekly` (float hours)
  5. `attendance_rate` (float 0.0 - 100.0)
  6. `attempt_count` (integer re-attempts)
  7. `repeated_errors_count` (integer mistake frequency)
  8. `previous_topic_score` (float 0.0 - 100.0)
  9. `learning_pace_gap` (float deviation from cohort median)
- **Output Classes:** `Low`, `Moderate`, `High` learning difficulty risk.
- **Data Fidelity Guarantee:** Predictions are strictly derived from actual student records via `compute_student_topic_features`. The engine never introduces synthetic scores when real assessment data exists.

