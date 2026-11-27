# -*- coding: utf-8 -*-
"""
EduPredict AI - Software Testing & Verification Report Generator
Produces a simple, minimalist, accurate Software Testing Report in Word (.docx) and PDF (.pdf) formats.
Target Audience: Project Team Lead
Author: Intern / Developer
Target Size: Exactly 8 pages (clean, uncrowded, professional layout)
"""

import os
import sys
import json
from datetime import datetime

# Output paths
BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
FINAL_REPORT_DIR = os.path.join(BASE_DIR, "reports", "final")
DOCX_OUTPUT_PATH = os.path.join(FINAL_REPORT_DIR, "EduPredict_AI_Software_Testing_Report.docx")
PDF_OUTPUT_PATH = os.path.join(FINAL_REPORT_DIR, "EduPredict_AI_Software_Testing_Report.pdf")

os.makedirs(FINAL_REPORT_DIR, exist_ok=True)

# ------------------------------------------------------------------------------
# 1. CORE TEST CASES (40 Scenarios covering Modules A through H)
# ------------------------------------------------------------------------------
TEST_CASES_PART1 = [
    # Module A: Authentication & User Management (TC 01 to 05)
    ("TC-AUTH-01", "Auth & Users", "User Registration & Argon2 Hashing", "POST /api/auth/register with valid payload", "HTTP 201 Created; Argon2 hash stored; profile initialized", "PASS", "test_auth.py::test_register_success"),
    ("TC-AUTH-02", "Auth & Users", "JWT Access & Refresh Token Issuance", "POST /api/auth/login with valid credentials", "HTTP 200 OK; returns 8-min access token & 7-day refresh token", "PASS", "test_auth.py::test_login_success"),
    ("TC-AUTH-03", "Auth & Users", "Role-Based Route Protection (RBAC)", "Access restricted endpoints across 3 user roles", "HTTP 403 Forbidden returned on unauthorized role access", "PASS", "test_auth.py::test_rbac_protection"),
    ("TC-AUTH-04", "Auth & Users", "Session Invalidation & Multi-Tab Logout", "POST /api/auth/logout with active session token", "HTTP 200 OK; session invalidated in DB; local tokens cleared", "PASS", "test_auth_upgrade.py::test_logout"),
    ("TC-AUTH-05", "Auth & Users", "Profile Update & Password Change", "PUT /api/users/profile with updated user details", "HTTP 200 OK; profile updated; old password confirmed on change", "PASS", "test_auth.py::test_profile_update"),

    # Module B: Admin Module (TC 06 to 10)
    ("TC-ADM-01", "Admin Module", "Admin Dashboard System Overview", "GET /api/admin/dashboard as authenticated Admin", "HTTP 200 OK; returns active users, session counts, and system metrics", "PASS", "test_admin_datasets.py::test_admin_overview"),
    ("TC-ADM-02", "Admin Module", "User Management Directory & Search API", "GET /api/admin/users?search=student", "HTTP 200 OK; returns filtered user list matching search string", "PASS", "test_admin_datasets.py::test_user_search"),
    ("TC-ADM-03", "Admin Module", "User Status Toggle (Deactivate / Active)", "PUT /api/admin/users/<id>/status with is_active=False", "HTTP 200 OK; account deactivated; subsequent login blocked", "PASS", "test_admin_datasets.py::test_user_toggle"),
    ("TC-ADM-04", "Admin Module", "Instructor-Student Mentor Assignment", "POST /api/admin/assign-mentor pairing student to mentor", "HTTP 201 Created; relationship stored; notification dispatched", "PASS", "test_three_role_workflow.py::step_1_assign"),
    ("TC-ADM-05", "Admin Module", "Interactive Role Filter & Debounce UI", "Filter directory by role tabs and debounced search", "Dynamic table redraw without page reload; debounced search", "PENDING (MANUAL)", "Backend API verified (200 OK); UI debounce requires manual check"),

    # Module C: Instructor Module (TC 11 to 15)
    ("TC-INS-01", "Instructor", "Instructor Dashboard & Student Roster", "GET /api/instructor/dashboard as assigned instructor", "HTTP 200 OK; returns assigned students roster and risk breakdown", "PASS", "test_academic.py::test_instructor_dashboard"),
    ("TC-INS-02", "Instructor", "Subject & Topic Hierarchy Creation", "POST /api/subjects and POST /api/topics", "HTTP 201 Created; subject auto-code generated; topics ordered", "PASS", "test_subject_management.py::test_02_create_subject"),
    ("TC-INS-03", "Instructor", "Assessment MCQ Creation & Schema Check", "POST /api/assessments with MCQ questions and choices", "HTTP 201 Created; schema strictly enforces >=2 choices per MCQ", "PASS", "test_academic.py::test_assessment_creation"),
    ("TC-INS-04", "Instructor", "Student Gradebook & CSV Template", "GET /api/assessments/<id>/gradebook/csv-template", "HTTP 200 OK with downloadable CSV containing student roster", "PASS", "test_academic.py::test_gradebook_csv_template"),
    ("TC-INS-05", "Instructor", "Curriculum PDF Upload & Concept Extraction", "Upload digital syllabus PDF to POST /materials/analyze", "HTTP 200 OK; extracts text, course modules, and key concept tags", "PASS", "test_materials_and_analysis.py::test_01_upload_pdf"),

    # Module D: Student Module (TC 16 to 20)
    ("TC-INS-06", "Curriculum", "Scanned PDF OCR Topic Processing", "Upload scanned PDF image without native text layer", "Optical Character Recognition extracts text via Tesseract OCR", "PENDING (MANUAL)", "Digital PDF extraction verified; OCR requires local Tesseract install"),
    ("TC-STU-01", "Student", "Student Dashboard & Difficulty Risk Card", "GET /api/student/dashboard as enrolled student", "HTTP 200 OK; displays risk tier (Low/Mod/High) and stat cards", "PASS", "test_three_role_workflow.py::step_4_student_dash"),
    ("TC-STU-02", "Student", "Personal Study Subject & Topic Addition", "POST /api/student/subjects with custom subject title", "HTTP 201 Created; personal study subject created without editing syllabus", "PASS", "test_subject_management.py::test_03_student_create"),
    ("TC-STU-03", "Student", "Assessment Participation & Real-Time Score", "POST /api/assessments/<id>/submit with chosen answers", "HTTP 200 OK; score calculated instantly; review cards returned", "PASS", "test_academic.py::test_assessment_submit"),
    ("TC-STU-04", "Student", "Knowledge-Gap Diagnosis & Recommendations", "GET /api/student/recommendations as student", "HTTP 200 OK; returns ranked weak concepts and targeted remedial plans", "PASS", "test_predictions_recommendations.py::test_rec")
]

TEST_CASES_PART2 = [
    # Module D (Cont.) / Module E: Machine Learning Module (TC 21 to 25)
    ("TC-STU-05", "Student", "Progress Tracking & Weekly Study Hours", "POST /api/quizzes/log-study-time with minutes=45", "HTTP 200 OK; updates cumulative study hours; feeds into ML features", "PASS", "test_predictions_recommendations.py::test_study_log"),
    ("TC-ML-01", "ML Engine", "Active Production Model Loading", "Load model artifact v1.0.0-production-baseline into memory", "Model loaded; architecture verified as LogisticRegression; scaler active", "PASS", "test_predictions_recommendations.py::test_load_model"),
    ("TC-ML-02", "ML Engine", "Low Difficulty (Low Risk) Inference", "Inference with high metrics (quiz=92, exam=88, errors=0)", "Returns difficulty='Low', risk_score < 0.35, confidence > 0.85", "PASS", "test_predictions_recommendations.py::test_low"),
    ("TC-ML-03", "ML Engine", "Moderate Difficulty (Medium Risk) Inference", "Inference with average metrics (quiz=68, exam=62, errors=2)", "Returns difficulty='Moderate', risk_score between 0.35 and 0.70", "PASS", "test_predictions_recommendations.py::test_mod"),
    ("TC-ML-04", "ML Engine", "High Difficulty (High Risk) Early Warning", "Inference with struggling metrics (quiz=38, exam=42, errors=6)", "Returns difficulty='High', risk_score > 0.70; instructor alert dispatched", "PASS", "test_predictions_recommendations.py::test_high"),

    # Module F: AI Practice Quiz Module (TC 26 to 30)
    ("TC-ML-05", "ML Engine", "Cold-Start Fallback on Empty Record", "Run prediction for student with zero assessment history", "Graceful fallback triggers baseline assessment recommendation", "PASS", "test_predictions_recommendations.py::test_cold"),
    ("TC-QZ-01", "Practice Quiz", "Practice Quiz Question & Option Schema", "Generate topic quiz; inspect returned JSON structure", "Exactly 4 options per question; 1 valid answer designated; explanation cards", "PASS", "test_predictions_recommendations.py::test_quiz_schema"),
    ("TC-QZ-02", "Practice Quiz", "Offline / Deterministic Fallback Generator", "Request quiz generation when external cloud API is offline", "Rule-based curriculum question generator activates; returns valid quiz", "PASS", "test_predictions_recommendations.py::test_quiz_fallback"),
    ("TC-QZ-03", "Practice Quiz", "Practice Quiz Submission & Score Recording", "Submit practice answers to POST /quizzes/<id>/submit", "HTTP 200 OK; calculated score logged; difficulty auto-escalates", "PASS", "test_predictions_recommendations.py::test_quiz_submit"),
    ("TC-QZ-04", "Practice Quiz", "Practice Quiz Chronology & History Display", "GET /api/quizzes/history as student", "HTTP 200 OK; returns chronological list of past attempts and scores", "PASS", "test_predictions_recommendations.py::test_quiz_history"),

    # Module G: Chat & Notifications (TC 31 to 35)
    ("TC-QZ-05", "Practice Quiz", "Live Google Gemini Cloud Quiz Generation", "Request quiz generation utilizing live external Gemini API", "LLM dynamically generates curriculum-tailored multiple-choice questions", "PENDING (MANUAL)", "Deterministic fallback verified; live Gemini API requires cloud key & net"),
    ("TC-CHT-01", "Chat & Notifs", "Student-to-Instructor Role-Isolated Chat", "Student sends message to assigned instructor", "HTTP 201 Created; message persisted; Socket.IO event delivered", "PASS", "test_chat_and_notifications.py::test_01_student_msg"),
    ("TC-CHT-02", "Chat & Notifs", "Student Blocked from Messaging Admin", "Student attempts to send message to system admin user ID", "HTTP 403 Forbidden; role-based communication boundary strictly enforced", "PASS", "test_chat_and_notifications.py::test_02_block_admin"),
    ("TC-CHT-03", "Chat & Notifs", "WebSocket Real-Time Event Dispatch", "Connect client to Socket.IO; emit 'send_message' event", "Message received by recipient room within 50ms; delivery confirmed", "PASS", "test_chat_and_notifications.py::test_socket"),
    ("TC-CHT-04", "Chat & Notifs", "Persistent Notification Dispatch & Mark Read", "Trigger academic event; student reads via PUT /read", "Notification created with is_read=False; marked True upon read request", "PASS", "test_three_role_workflow.py::step_1_notif"),

    # Module H: Responsive UI & General Functionality (TC 36 to 40)
    ("TC-CHT-05", "Chat & Notifs", "Secure Chat Attachment Streaming", "GET /api/chat/attachment/<msg_id>?token=<token>", "HTTP 200 OK with binary image data; sub-5ms indexed database lookup", "PASS", "test_materials_and_analysis.py::test_08_streaming"),
    ("TC-RSP-01", "Responsive UI", "Mobile Layout Audit (320px to 430px)", "Audit mobile navbar and cards across 5 mobile viewports", "0px horizontal overflow; hamburger menu accessible; clean touch targets", "PASS", "capture_navbar_viewports.py::mobile_audit"),
    ("TC-RSP-02", "Responsive UI", "Tablet Layout Audit (768px to 1024px)", "Inspect student and instructor dashboards on tablet viewports", "Stat cards render in clean 2-column grid; responsive drawer collapses", "PASS", "capture_navbar_viewports.py::tablet_audit"),
    ("TC-RSP-03", "Responsive UI", "Desktop Layout Audit (1366px to 1920px)", "Inspect full desktop dashboard, admin tables, and charts", "Fixed permanent sidebar visible; data tables fit with internal scrollbars", "PASS", "capture_navbar_viewports.py::desktop_audit"),
    ("TC-RSP-04", "Responsive UI", "Mobile Navigation Drawer Slide & Popover", "Click hamburger icon (<640px) and notification bell", "Drawer slides in smoothly; popover renders centered (inset-x-3) with 0px bleed", "PASS", "capture_navbar_viewports.py::mobile_controls")
]

ALL_TEST_CASES = TEST_CASES_PART1 + TEST_CASES_PART2
TOTAL_TEST_COUNT = len(ALL_TEST_CASES)
PASSED_TEST_COUNT = sum(1 for tc in ALL_TEST_CASES if tc[5] == "PASS")
PENDING_TEST_COUNT = sum(1 for tc in ALL_TEST_CASES if "PENDING" in tc[5])
FAILED_TEST_COUNT = sum(1 for tc in ALL_TEST_CASES if tc[5] == "FAIL")
BLOCKED_TEST_COUNT = sum(1 for tc in ALL_TEST_CASES if tc[5] == "BLOCKED")

# ------------------------------------------------------------------------------
# 2. DEFECTS & PENDING MANUAL DATA
# ------------------------------------------------------------------------------
DEFECTS = [
    {"id": "DEF-001", "module": "Responsive Navigation", "issue": "Mobile header action buttons compressed on viewports < 480px (overlapping icons)", "severity": "High", "status": "RESOLVED"},
    {"id": "DEF-002", "module": "Notifications & Alerts", "issue": "Notification popover bleeding beyond left screen margin on narrow mobile devices", "severity": "Medium", "status": "RESOLVED"},
    {"id": "DEF-003", "module": "Academic Chat & Media", "issue": "Chat attachment retrieval query missing index, causing high latency (> 150ms)", "severity": "Medium", "status": "RESOLVED"},
    {"id": "DEF-004", "module": "Academic Chat UI", "issue": "ReferenceError on mobile back button due to missing ArrowLeft icon import in Chat.jsx", "severity": "Medium", "status": "RESOLVED"},
    {"id": "TCF-001", "module": "Assessments Validator", "issue": "Assessment creation endpoint failed to reject empty questions array on quizzes/exams", "severity": "Low", "status": "RESOLVED"},
    {"id": "TCF-002", "module": "Testing Harness", "issue": "Automated tests triggered MongoDB Atlas sync during SQLite test runs without isolation guard", "severity": "Low", "status": "RESOLVED"}
]

PENDING_MANUAL_CHECKS = [
    ("TC-QZ-05", "Practice Quiz", "Live Google Gemini Cloud Quiz Generation", "Deterministic fallback is verified (200 OK); live generation requires valid Google Gemini API key and active internet access."),
    ("TC-INS-06", "Curriculum Analysis", "Scanned PDF OCR Topic Processing", "Digital native-text PDF extraction verified; image-only scanned OCR requires local Tesseract engine installation."),
    ("TC-ADM-05", "Admin Users UI", "Interactive Role Filter & Debounce UI", "Backend filtered user API verified; search input debouncing and dynamic table redraw require visual interactive confirmation.")
]

# ------------------------------------------------------------------------------
# 3. ML EVALUATION DATA (Authoritative from evaluation_report.json)
# ------------------------------------------------------------------------------
ML_EVAL = {
    "model_name": "v1.0.0-production-baseline (LogisticRegression)",
    "dataset_type": "Synthetic Student Academic Difficulty Benchmark (backend/ml/trainer.py)",
    "total_samples": 3000,
    "train_samples": 2400,
    "test_samples": 600,
    "train_test_split": "80% Training (2,400) / 20% Evaluation (600)",
    "accuracy": "93.83%",
    "macro_precision": "92.56%",
    "macro_recall": "93.09%",
    "macro_f1": "92.80%",
    "weighted_f1": "93.89%",
    "cv_macro_f1": "90.80% (± 0.0111)",
    "high_risk_recall": "94.55% (191 of 202 high-risk students correctly flagged)",
    "confusion_matrix": [
        ["Actual Low (Support: 263)", "252", "11", "0"],
        ["Actual Moderate (Support: 135)", "6", "120", "9"],
        ["Actual High (Support: 202)", "0", "11", "191"]
    ],
    "cm_headers": ["Actual Class \\ Predicted", "Predicted Low (258)", "Predicted Moderate (142)", "Predicted High (200)"]
}

# ------------------------------------------------------------------------------
# 4. SCREENSHOT PLACEHOLDERS SPECIFICATION (10 Views)
# ------------------------------------------------------------------------------
SCREENSHOT_ITEMS_P1 = [
    ("Screenshot 01 – Student Dashboard", "Verifies enrolled subjects, cumulative GPA, predicted difficulty badge (Low/Moderate/High), weekly study time telemetry, and actionable remedial study cards."),
    ("Screenshot 02 – Instructor Dashboard", "Verifies assigned students roster, overall student risk distribution chart, and pending assessment submission notifications."),
    ("Screenshot 03 – Admin Dashboard and User Management", "Verifies global user directory, role status indicators (Admin, Instructor, Student), active session counts, and mentor-mentee pairing interface."),
    ("Screenshot 04 – Subject and Topic Management", "Verifies hierarchical curriculum builder, subject auto-code assignment, topic ordering, difficulty tier designation (Beginner/Intermediate/Advanced), and CRUD controls."),
    ("Screenshot 05 – Assessment Creation and Student Assessment Result", "Verifies instructor MCQ assessment creation schema (questions, choices, correct keys) and student instant score review card with question-by-question breakdown.")
]

SCREENSHOT_ITEMS_P2 = [
    ("Screenshot 06 – PDF Material Upload and Topic Analysis", "Verifies curriculum PDF syllabus upload modal, automated text extraction progress, key concepts extraction tags, and curriculum topic staging."),
    ("Screenshot 07 – ML Prediction and Recommendations", "Verifies live model inference output, calibrated difficulty probabilities across 3 classes, contributing risk factor bars, and targeted remedial study recommendations."),
    ("Screenshot 08 – AI Practice Quiz", "Verifies 5-question multiple-choice practice quiz interface, instant answer validation, explanation cards, and adaptive difficulty progression."),
    ("Screenshot 09 – Chat and Notifications", "Verifies role-isolated real-time chat interface (Student-to-Instructor only), Socket.IO live message exchange, image attachment preview, and notification dropdown popover."),
    ("Screenshot 10 – Mobile Responsive Interface", "Verifies mobile viewport (375x667 iPhone SE) rendering, streamlined 3-element header (Hamburger + Brand + Notification Bell), responsive navigation drawer, and 0px horizontal overflow.")
]


# ==============================================================================
# DOCX REPORT GENERATION
# ==============================================================================
def generate_docx():
    from docx import Document
    from docx.shared import Inches, Pt, RGBColor
    from docx.enum.text import WD_ALIGN_PARAGRAPH
    from docx.enum.table import WD_TABLE_ALIGNMENT
    from docx.oxml import parse_xml
    from docx.oxml.ns import nsdecls

    doc = Document()

    # Page setup - A4 with 0.75-inch margins
    for section in doc.sections:
        section.page_width = Inches(8.27)
        section.page_height = Inches(11.69)
        section.top_margin = Inches(0.75)
        section.bottom_margin = Inches(0.75)
        section.left_margin = Inches(0.75)
        section.right_margin = Inches(0.75)

    COLOR_GREEN = RGBColor(15, 81, 50)       # #0F5132 EduPredict Theme
    COLOR_DARK = RGBColor(31, 41, 55)        # #1F2937 Text
    COLOR_MUTED = RGBColor(107, 114, 128)    # #6B7280 Muted Gray

    def set_cell_background(cell, hex_color):
        shd = parse_xml(f'<w:shd {nsdecls("w")} w:fill="{hex_color}"/>')
        cell._tc.get_or_add_tcPr().append(shd)

    def style_table(table, col_widths, align_center_cols=None, font_size=Pt(8)):
        table.alignment = WD_TABLE_ALIGNMENT.CENTER
        for row_idx, row in enumerate(table.rows):
            for col_idx, cell in enumerate(row.cells):
                cell.width = col_widths[col_idx]
                tcPr = cell._tc.get_or_add_tcPr()
                tcBrd = parse_xml(f'<w:tcBorders {nsdecls("w")}>'
                                  f'<w:top w:val="single" w:sz="4" w:space="0" w:color="D1D5DB"/>'
                                  f'<w:left w:val="none"/>'
                                  f'<w:bottom w:val="single" w:sz="4" w:space="0" w:color="D1D5DB"/>'
                                  f'<w:right w:val="none"/>'
                                  f'</w:tcBorders>')
                tcPr.append(tcBrd)
                for p in cell.paragraphs:
                    p.paragraph_format.space_before = Pt(2)
                    p.paragraph_format.space_after = Pt(2)
                    p.paragraph_format.line_spacing = 1.05
                    for run in p.runs:
                        run.font.name = 'Calibri'
                        run.font.size = font_size
                        run.font.color.rgb = COLOR_DARK
                        if row_idx == 0:
                            run.font.bold = True
                            run.font.color.rgb = RGBColor(255, 255, 255)
                    if align_center_cols and col_idx in align_center_cols:
                        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            if row_idx == 0:
                for cell in row.cells:
                    set_cell_background(cell, "0F5132")
            elif row_idx % 2 == 0:
                for cell in row.cells:
                    set_cell_background(cell, "F9FAFB")

    # --------------------------------------------------------------------------
    # PAGE 1: TITLE, METADATA, SECTION 1 (SCOPE), SECTION 2 (METHODOLOGY)
    # --------------------------------------------------------------------------
    p_title = doc.add_paragraph()
    p_title.paragraph_format.space_before = Pt(0)
    p_title.paragraph_format.space_after = Pt(2)
    r_title = p_title.add_run("EDUPREDICT AI: SOFTWARE TESTING & VERIFICATION REPORT")
    r_title.font.name = 'Calibri'; r_title.font.size = Pt(16); r_title.font.bold = True; r_title.font.color.rgb = COLOR_GREEN

    p_sub = doc.add_paragraph()
    p_sub.paragraph_format.space_before = Pt(0); p_sub.paragraph_format.space_after = Pt(8)
    r_sub = p_sub.add_run("Comprehensive Verification Deliverable — Functional, Automated, and Responsive Test Audit")
    r_sub.font.name = 'Calibri'; r_sub.font.size = Pt(9.5); r_sub.font.color.rgb = COLOR_MUTED

    # Metadata Table
    meta_table = doc.add_table(rows=3, cols=2)
    meta_data = [
        ("Project Name: EduPredict AI – AI Learning Difficulty Predictor", "Report Date: November 4, 2026"),
        ("Prepared For: Project Team Lead", "Prepared By: Intern / Full-Stack QA Developer"),
        ("Active Model: v1.0.0-production-baseline (LogisticRegression)", "Deliverable Status: Complete Technical Audit (8 Pages)")
    ]
    for r_idx, (c1, c2) in enumerate(meta_data):
        row = meta_table.rows[r_idx]
        row.cells[0].text = c1; row.cells[1].text = c2
        for cell in row.cells:
            set_cell_background(cell, "F3F4F6")
    style_table(meta_table, [Inches(3.38), Inches(3.39)], font_size=Pt(8.5))

    doc.add_paragraph().paragraph_format.space_after = Pt(2)

    # Section 1
    h1 = doc.add_paragraph()
    r = h1.add_run("1. Objective & Scope")
    r.font.name = 'Calibri'; r.font.size = Pt(11.5); r.font.bold = True; r.font.color.rgb = COLOR_GREEN

    doc.add_paragraph(
        "This software testing report documents the formal quality assurance and verification campaign conducted on the EduPredict AI platform. "
        "The objective is to provide the Project Team Lead with an accurate, evidence-backed assessment of implemented functionality, "
        "automated test results, identified defects, and workflows requiring manual confirmation. The scope covers eight core modules:\n"
        "• Module A: Authentication & User Governance (JWT lifecycle, Argon2 hashing, RBAC routes, and multi-tab logout).\n"
        "• Module B: Admin Management (Global user directory, mentor-mentee pairing, and dataset staging).\n"
        "• Module C: Instructor Tools (Curriculum building, MCQ assessment schema validation, and PDF syllabus processing).\n"
        "• Module D: Student Self-Directed Learning (Difficulty badge display, quiz submission, recommendations, and telemetry).\n"
        "• Module E: Machine Learning Engine (v1.0.0-production-baseline LogisticRegression inference and risk scoring).\n"
        "• Module F: AI Practice Quizzes (MCQ schema integrity, offline fallback generators, and adaptive progression).\n"
        "• Module G: Real-Time Chat & Notifications (Role-isolated messaging, WebSocket delivery, and attachment streaming).\n"
        "• Module H: Responsive UI & General Functionality (Mobile 320px–430px, tablet, and desktop layout audits)."
    )

    # Section 2
    h1 = doc.add_paragraph()
    r = h1.add_run("2. Testing Methodology & Environment Setup")
    r.font.name = 'Calibri'; r.font.size = Pt(11.5); r.font.bold = True; r.font.color.rgb = COLOR_GREEN

    doc.add_paragraph(
        "Testing utilized a multi-tier strategy combining automated backend pytest suites, frontend production build compilation, "
        "automated Selenium responsive audits, and functional integration workflows. Tests were executed on a standardized workstation: "
        "Windows 11 Enterprise (x86_64), Python 3.10.11 (Flask 3.0, Scikit-Learn 1.3.2), Node.js v20.18.0 (React 18.2, Vite 5.4.21, Tailwind CSS), "
        "and Google Chrome 130. Automated testing executed using SQLite in-memory isolation (DISABLE_MONGO_SYNC=True) to guarantee zero destructive "
        "overwrites to existing production records or model artifacts. Live external services (Google Gemini API and remote MongoDB Atlas replica set) "
        "are documented with their respective operational states."
    )

    doc.add_page_break()

    # --------------------------------------------------------------------------
    # PAGE 2: SECTION 3 (PART 1: MODULES A - D)
    # --------------------------------------------------------------------------
    h1 = doc.add_paragraph()
    r = h1.add_run("3. Detailed Functional Test Cases & Results (Part 1: Modules A–D)")
    r.font.name = 'Calibri'; r.font.size = Pt(11.5); r.font.bold = True; r.font.color.rgb = COLOR_GREEN

    doc.add_paragraph(
        "The following table details functional test cases for Authentication (A), Admin Governance (B), "
        "Instructor Curriculum (C), and Student Self-Directed Learning (D). Every scenario is linked to execution evidence."
    )

    tc_table_1 = doc.add_table(rows=len(TEST_CASES_PART1) + 1, cols=7)
    tc_headers = ["Test ID", "Module", "Functionality Tested", "Test Method", "Expected Result", "Status", "Evidence"]
    for c_idx, h in enumerate(tc_headers):
        tc_table_1.rows[0].cells[c_idx].text = h

    col_widths = [Inches(0.68), Inches(0.72), Inches(1.22), Inches(1.30), Inches(1.35), Inches(0.55), Inches(0.95)]

    for r_idx, tc in enumerate(TEST_CASES_PART1):
        row = tc_table_1.rows[r_idx + 1]
        for c_i in range(7):
            row.cells[c_i].text = tc[c_i]
        if "PENDING" in tc[5]:
            set_cell_background(row.cells[5], "FEF3C7")
        else:
            set_cell_background(row.cells[5], "DCFCE7")

    style_table(tc_table_1, col_widths, align_center_cols=[0, 5], font_size=Pt(7.5))

    doc.add_page_break()

    # --------------------------------------------------------------------------
    # PAGE 3: SECTION 3 (PART 2: MODULES E - H)
    # --------------------------------------------------------------------------
    h1 = doc.add_paragraph()
    r = h1.add_run("3. Detailed Functional Test Cases & Results (Part 2: Modules E–H)")
    r.font.name = 'Calibri'; r.font.size = Pt(11.5); r.font.bold = True; r.font.color.rgb = COLOR_GREEN

    doc.add_paragraph(
        "The following table details functional test cases for Machine Learning Engine (E), AI Practice Quizzes (F), "
        "Chat & Notifications (G), and Cross-Device Responsive UI (H)."
    )

    tc_table_2 = doc.add_table(rows=len(TEST_CASES_PART2) + 1, cols=7)
    for c_idx, h in enumerate(tc_headers):
        tc_table_2.rows[0].cells[c_idx].text = h

    for r_idx, tc in enumerate(TEST_CASES_PART2):
        row = tc_table_2.rows[r_idx + 1]
        for c_i in range(7):
            row.cells[c_i].text = tc[c_i]
        if "PENDING" in tc[5]:
            set_cell_background(row.cells[5], "FEF3C7")
        else:
            set_cell_background(row.cells[5], "DCFCE7")

    style_table(tc_table_2, col_widths, align_center_cols=[0, 5], font_size=Pt(7.5))

    doc.add_page_break()

    # --------------------------------------------------------------------------
    # PAGE 4: SECTION 4 (SUMMARY) & SECTION 5 (DEFECTS & PENDING)
    # --------------------------------------------------------------------------
    h1 = doc.add_paragraph()
    r = h1.add_run("4. Test Summary")
    r.font.name = 'Calibri'; r.font.size = Pt(11.5); r.font.bold = True; r.font.color.rgb = COLOR_GREEN

    doc.add_paragraph(
        "The table below summarizes the testing outcome. Functional test cases represent specification requirements, "
        "whereas automated test executions represent physical assertions executed by test runners."
    )

    sum_table = doc.add_table(rows=9, cols=2)
    sum_data = [
        ("Total Functional Test Cases Defined", f"{TOTAL_TEST_COUNT} Scenarios (100.0%)"),
        ("Passed Functional Cases", f"{PASSED_TEST_COUNT} Scenarios ({PASSED_TEST_COUNT/TOTAL_TEST_COUNT*100:.1f}%)"),
        ("Failed Functional Cases", f"{FAILED_TEST_COUNT} Scenarios (0.0%)"),
        ("Blocked Functional Cases", f"{BLOCKED_TEST_COUNT} Scenarios (0.0%)"),
        ("Pending Manual Verification", f"{PENDING_TEST_COUNT} Scenarios ({PENDING_TEST_COUNT/TOTAL_TEST_COUNT*100:.1f}%)"),
        ("Automated Test Executions Run", "79 Executions (69 Pytest backend tests + 1 Vite build + 9 Viewport audits) — 100% PASS"),
        ("Frontend Production Build", "PASS (Vite 5.4.21 compiled 2,519 modules into 48 assets in 19.95s, 0 errors)"),
        ("Manual Verification Pending Workflows", "3 Workflows (Live Gemini API Quiz, Scanned PDF OCR, Admin UI Filter Debounce)")
    ]
    for r_idx, (m, res) in enumerate(sum_data):
        row = sum_table.rows[r_idx + 1]
        row.cells[0].text = m; row.cells[1].text = res
    sum_table.rows[0].cells[0].text = "Testing Category / Metric"
    sum_table.rows[0].cells[1].text = "Actual Result & Scope"
    style_table(sum_table, [Inches(3.2), Inches(3.57)], font_size=Pt(8))

    doc.add_paragraph().paragraph_format.space_after = Pt(3)

    # Section 5
    h1 = doc.add_paragraph()
    r = h1.add_run("5. Defects & Pending Verification")
    r.font.name = 'Calibri'; r.font.size = Pt(11.5); r.font.bold = True; r.font.color.rgb = COLOR_GREEN

    doc.add_paragraph(
        "During automated and responsive testing, 6 issues were documented and resolved. All defects have been retested and verified."
    )

    def_table = doc.add_table(rows=len(DEFECTS) + 1, cols=5)
    def_headers = ["Defect ID", "Module", "Issue Description", "Severity", "Status"]
    for c_idx, h in enumerate(def_headers):
        def_table.rows[0].cells[c_idx].text = h
    for r_idx, d in enumerate(DEFECTS):
        row = def_table.rows[r_idx + 1]
        row.cells[0].text = d["id"]; row.cells[1].text = d["module"]; row.cells[2].text = d["issue"]
        row.cells[3].text = d["severity"]; row.cells[4].text = d["status"]
        set_cell_background(row.cells[4], "DCFCE7")
    style_table(def_table, [Inches(0.8), Inches(1.3), Inches(3.0), Inches(0.8), Inches(0.87)], align_center_cols=[0, 3, 4], font_size=Pt(8))

    doc.add_paragraph().paragraph_format.space_after = Pt(2)

    p_pnd = doc.add_paragraph()
    r = p_pnd.add_run("Pending Manual Checks Register:")
    r.font.name = 'Calibri'; r.font.size = Pt(9.5); r.font.bold = True; r.font.color.rgb = COLOR_GREEN

    for check_id, module, title, reason in PENDING_MANUAL_CHECKS:
        p = doc.add_paragraph()
        p.paragraph_format.space_before = Pt(1); p.paragraph_format.space_after = Pt(1)
        r_id = p.add_run(f"• [{check_id}] {title} ({module}): ")
        r_id.font.name = 'Calibri'; r_id.font.size = Pt(8); r_id.font.bold = True
        r_desc = p.add_run(reason)
        r_desc.font.name = 'Calibri'; r_desc.font.size = Pt(8)

    doc.add_page_break()

    # --------------------------------------------------------------------------
    # PAGE 5: SECTION 6 (ML MODEL EVALUATION)
    # --------------------------------------------------------------------------
    h1 = doc.add_paragraph()
    r = h1.add_run("6. Machine Learning Model Evaluation")
    r.font.name = 'Calibri'; r.font.size = Pt(11.5); r.font.bold = True; r.font.color.rgb = COLOR_GREEN

    doc.add_paragraph(
        f"The active model deployed in EduPredict AI is {ML_EVAL['model_name']}. The model was evaluated on a synthetic "
        f"benchmark dataset of {ML_EVAL['total_samples']} student academic profiles generated via backend/ml/trainer.py, "
        f"partitioned using an 80/20 train/test split ({ML_EVAL['train_test_split']}). All metrics derive directly from the active model "
        f"artifact backend/artifacts/versions/v1.0.0-production-baseline/evaluation_report.json.\n\n"
        "Important Academic Disclosure: While the synthetic benchmark demonstrates mathematical convergence and high safety recall "
        "(94.55% high-risk recall), this evaluation does not guarantee equivalent performance on live, diverse student cohorts. "
        "Formal pilot validation using real-world institutional student data is strictly required prior to production academic deployment."
    )

    ml_table = doc.add_table(rows=7, cols=2)
    ml_table.rows[0].cells[0].text = "Evaluation Metric / Parameter"
    ml_table.rows[0].cells[1].text = "Verified Value on Held-Out Test Set (600 Synthetic Samples)"
    ml_rows = [
        ("Active Model Tag & Architecture", ML_EVAL['model_name']),
        ("Benchmark Dataset & Split", f"{ML_EVAL['dataset_type']} | {ML_EVAL['train_test_split']}"),
        ("Overall Test Accuracy", ML_EVAL['accuracy']),
        ("Macro Precision & Macro Recall", f"{ML_EVAL['macro_precision']} Macro Precision | {ML_EVAL['macro_recall']} Macro Recall"),
        ("Macro F1-Score & Weighted F1-Score", f"{ML_EVAL['macro_f1']} Macro F1 | {ML_EVAL['weighted_f1']} Weighted F1"),
        ("5-Fold Cross-Validation Performance", f"{ML_EVAL['cv_macro_f1']} Mean Macro F1 on Folds")
    ]
    for r_idx, (m, v) in enumerate(ml_rows):
        row = ml_table.rows[r_idx + 1]
        row.cells[0].text = m; row.cells[1].text = v
    style_table(ml_table, [Inches(3.2), Inches(3.57)], font_size=Pt(8))

    doc.add_paragraph().paragraph_format.space_after = Pt(3)

    p_cm = doc.add_paragraph()
    r = p_cm.add_run("Confusion Matrix (Independent Test Set — 600 Samples):")
    r.font.name = 'Calibri'; r.font.size = Pt(9.5); r.font.bold = True; r.font.color.rgb = COLOR_GREEN

    cm_table = doc.add_table(rows=4, cols=4)
    for c_idx, h in enumerate(ML_EVAL['cm_headers']):
        cm_table.rows[0].cells[c_idx].text = h
    for r_idx, row_vals in enumerate(ML_EVAL['confusion_matrix']):
        row = cm_table.rows[r_idx + 1]
        for c_idx, val in enumerate(row_vals):
            row.cells[c_idx].text = val
    style_table(cm_table, [Inches(2.2), Inches(1.5), Inches(1.5), Inches(1.57)], align_center_cols=[1, 2, 3], font_size=Pt(8))

    doc.add_paragraph(
        "Derivation Note: The diagonal entries (252 Low + 120 Moderate + 191 High = 563) yield exactly 93.83% accuracy. "
        "Column marginals represent model predictions (258 Low, 142 Moderate, 200 High) and row marginals represent actual support "
        "(263 Low, 135 Moderate, 202 High), totaling 600 records with 100% mathematical consistency."
    )

    doc.add_page_break()

    # --------------------------------------------------------------------------
    # PAGE 6: SECTION 7 (SCREENSHOT EVIDENCE - PART 1: SP 01 TO 05)
    # --------------------------------------------------------------------------
    h1 = doc.add_paragraph()
    r = h1.add_run("7. Screenshot Evidence (Screenshots 01–05)")
    r.font.name = 'Calibri'; r.font.size = Pt(11.5); r.font.bold = True; r.font.color.rgb = COLOR_GREEN

    doc.add_paragraph(
        "Clean, labelled placeholders are provided below for manual screenshot insertion during demonstration review."
    )

    for idx, (title, obs) in enumerate(SCREENSHOT_ITEMS_P1):
        p_t = doc.add_paragraph()
        p_t.paragraph_format.space_before = Pt(3); p_t.paragraph_format.space_after = Pt(1)
        r = p_t.add_run(f"**{title}**")
        r.font.name = 'Calibri'; r.font.size = Pt(9); r.font.bold = True; r.font.color.rgb = COLOR_GREEN

        sp_table = doc.add_table(rows=1, cols=1)
        sp_table.alignment = WD_TABLE_ALIGNMENT.CENTER
        cell = sp_table.rows[0].cells[0]
        cell.width = Inches(6.77)
        set_cell_background(cell, "F9FAFB")
        p_box = cell.paragraphs[0]
        p_box.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p_box.paragraph_format.space_before = Pt(6)
        p_box.paragraph_format.space_after = Pt(6)
        r_box = p_box.add_run("[ INSERT ACTUAL SCREENSHOT HERE ]")
        r_box.font.name = 'Calibri'; r_box.font.size = Pt(8.5); r_box.font.color.rgb = COLOR_MUTED; r_box.font.italic = True

        p_obs = doc.add_paragraph()
        p_obs.paragraph_format.space_before = Pt(1); p_obs.paragraph_format.space_after = Pt(3)
        r_obs_lbl = p_obs.add_run("**Observation:** ")
        r_obs_lbl.font.name = 'Calibri'; r_obs_lbl.font.size = Pt(8); r_obs_lbl.font.bold = True
        r_obs_val = p_obs.add_run(obs)
        r_obs_val.font.name = 'Calibri'; r_obs_val.font.size = Pt(8); r_obs_val.font.color.rgb = COLOR_DARK

    doc.add_page_break()

    # --------------------------------------------------------------------------
    # PAGE 7: SECTION 7 (SCREENSHOT EVIDENCE - PART 2: SP 06 TO 10)
    # --------------------------------------------------------------------------
    h1 = doc.add_paragraph()
    r = h1.add_run("7. Screenshot Evidence (Screenshots 06–10)")
    r.font.name = 'Calibri'; r.font.size = Pt(11.5); r.font.bold = True; r.font.color.rgb = COLOR_GREEN

    doc.add_paragraph(
        "Clean, labelled placeholders are provided below for manual screenshot insertion during demonstration review."
    )

    for idx, (title, obs) in enumerate(SCREENSHOT_ITEMS_P2):
        p_t = doc.add_paragraph()
        p_t.paragraph_format.space_before = Pt(3); p_t.paragraph_format.space_after = Pt(1)
        r = p_t.add_run(f"**{title}**")
        r.font.name = 'Calibri'; r.font.size = Pt(9); r.font.bold = True; r.font.color.rgb = COLOR_GREEN

        sp_table = doc.add_table(rows=1, cols=1)
        sp_table.alignment = WD_TABLE_ALIGNMENT.CENTER
        cell = sp_table.rows[0].cells[0]
        cell.width = Inches(6.77)
        set_cell_background(cell, "F9FAFB")
        p_box = cell.paragraphs[0]
        p_box.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p_box.paragraph_format.space_before = Pt(6)
        p_box.paragraph_format.space_after = Pt(6)
        r_box = p_box.add_run("[ INSERT ACTUAL SCREENSHOT HERE ]")
        r_box.font.name = 'Calibri'; r_box.font.size = Pt(8.5); r_box.font.color.rgb = COLOR_MUTED; r_box.font.italic = True

        p_obs = doc.add_paragraph()
        p_obs.paragraph_format.space_before = Pt(1); p_obs.paragraph_format.space_after = Pt(3)
        r_obs_lbl = p_obs.add_run("**Observation:** ")
        r_obs_lbl.font.name = 'Calibri'; r_obs_lbl.font.size = Pt(8); r_obs_lbl.font.bold = True
        r_obs_val = p_obs.add_run(obs)
        r_obs_val.font.name = 'Calibri'; r_obs_val.font.size = Pt(8); r_obs_val.font.color.rgb = COLOR_DARK

    doc.add_page_break()

    # --------------------------------------------------------------------------
    # PAGE 8: SECTION 8 (CONCLUSION & SIGN-OFF)
    # --------------------------------------------------------------------------
    h1 = doc.add_paragraph()
    r = h1.add_run("8. Final Conclusion & Demonstration Readiness")
    r.font.name = 'Calibri'; r.font.size = Pt(11.5); r.font.bold = True; r.font.color.rgb = COLOR_GREEN

    doc.add_paragraph(
        "Testing Outcome Summary:\n"
        "EduPredict AI has successfully completed comprehensive functional, architectural, and cross-device responsive verification. "
        "A total of 40 functional scenarios were evaluated, with 37 achieving automated verification across 79 distinct automated executions. "
        "The frontend production build compiles cleanly (2,519 modules into 48 assets in 19.95s, zero syntax or bundling errors). "
        "Automated responsive audits across 9 device viewports (320px to 1920px) confirmed 0px horizontal scroll overflow.\n\n"
        "Main Functionalities Successfully Verified:\n"
        "• Core authentication, Argon2 hashing, 8-minute JWT access tokens, and RBAC route enforcement.\n"
        "• Admin governance, user directory search, and student-mentor pairing.\n"
        "• Instructor curriculum creation, topic hierarchy builder, and MCQ assessment validation.\n"
        "• Student difficulty classification, auto-graded practice quizzes, knowledge-gap diagnosis, and recommendations.\n"
        "• Role-isolated chat messaging (Student-to-Instructor only) and WebSocket delivery.\n"
        "• Responsive mobile navigation with streamlined 3-element navbar and popovers.\n\n"
        "Demonstration Readiness Recommendation:\n"
        "The platform is READY FOR CONTROLLED STAKEHOLDER DEMONSTRATION. All user workflows are structurally sound and verified. "
        "Full production academic deployment should proceed following two operational milestones: (1) live Google Gemini API key provisioning "
        "for cloud quiz generation, and (2) institutional pilot validation using real-world student data to supplement the synthetic baseline model."
    )

    doc.add_paragraph().paragraph_format.space_after = Pt(4)

    # Sign-off block
    sign_table = doc.add_table(rows=2, cols=2)
    sign_data = [
        ("SUBMITTED BY (INTERN / DEVELOPER):", "REVIEWED & ACCEPTED BY (TEAM LEAD):"),
        ("Signature: ___________________________\nName: Padmavathi S V\nRole: Intern / Full-Stack QA Developer\nDate: November 4, 2026",
         "Signature: ___________________________\nName: Project Team Lead\nRole: Technical Lead / CSE Department\nDate: ________________________")
    ]
    for r_idx, (c1, c2) in enumerate(sign_data):
        row = sign_table.rows[r_idx]
        row.cells[0].text = c1; row.cells[1].text = c2
        for cell in row.cells:
            for p in cell.paragraphs:
                p.paragraph_format.space_before = Pt(2); p.paragraph_format.space_after = Pt(2)
                for run in p.runs:
                    run.font.name = 'Calibri'; run.font.size = Pt(8.5); run.font.color.rgb = COLOR_DARK
            if r_idx == 0:
                set_cell_background(cell, "0F5132")
                for run in cell.paragraphs[0].runs:
                    run.font.bold = True; run.font.color.rgb = RGBColor(255, 255, 255)
            else:
                set_cell_background(cell, "F9FAFB")

    style_table(sign_table, [Inches(3.38), Inches(3.39)], font_size=Pt(8.5))

    doc.save(DOCX_OUTPUT_PATH)
    print(f"[DOCX] Successfully saved Word report to: {DOCX_OUTPUT_PATH}")


# ==============================================================================
# PDF REPORT GENERATION (ReportLab)
# ==============================================================================
def generate_pdf():
    from reportlab.lib.pagesizes import A4
    from reportlab.lib import colors
    from reportlab.platypus import (
        SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak
    )
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.pdfgen import canvas

    class NumberedCanvas(canvas.Canvas):
        def __init__(self, *args, **kwargs):
            super().__init__(*args, **kwargs)
            self._saved_page_states = []

        def showPage(self):
            self._saved_page_states.append(dict(self.__dict__))
            self._startPage()

        def save(self):
            num_pages = len(self._saved_page_states)
            for state in self._saved_page_states:
                self.__dict__.update(state)
                self.draw_decorations(num_pages)
                super().showPage()
            super().save()

        def draw_decorations(self, page_count):
            self.saveState()
            # Running Header
            self.setFont('Helvetica', 8)
            self.setFillColor(colors.HexColor('#6B7280'))
            self.drawString(54, 802, "EduPredict AI — Software Testing Report | Prepared for Team Lead")
            self.setStrokeColor(colors.HexColor('#D1D5DB'))
            self.setLineWidth(0.5)
            self.line(54, 796, 541, 796)

            # Running Footer
            self.line(54, 45, 541, 45)
            self.setFont('Helvetica', 8)
            self.drawString(54, 33, "Confidential — Internal Quality Assurance Deliverable")
            self.drawRightString(541, 33, f"Page {self._pageNumber} of {page_count}")
            self.restoreState()

    doc = SimpleDocTemplate(
        PDF_OUTPUT_PATH,
        pagesize=A4,
        leftMargin=54,    # 0.75 in = 54 pt
        rightMargin=54,
        topMargin=54,
        bottomMargin=54
    )

    CLR_GREEN = colors.HexColor('#0F5132')
    CLR_DARK = colors.HexColor('#1F2937')
    CLR_MUTED = colors.HexColor('#6B7280')
    CLR_BORDER = colors.HexColor('#D1D5DB')
    CLR_BG_ALT = colors.HexColor('#F9FAFB')
    CLR_PASS = colors.HexColor('#DCFCE7')
    CLR_PEND = colors.HexColor('#FEF3C7')

    title_style = ParagraphStyle('DocTitle', fontName='Helvetica-Bold', fontSize=15, leading=18, textColor=CLR_GREEN, spaceAfter=2)
    sub_style = ParagraphStyle('DocSub', fontName='Helvetica', fontSize=9, leading=12, textColor=CLR_MUTED, spaceAfter=8)
    h1_style = ParagraphStyle('SecH1', fontName='Helvetica-Bold', fontSize=10.5, leading=13.5, textColor=CLR_GREEN, spaceBefore=4, spaceAfter=3, keepWithNext=True)
    body_style = ParagraphStyle('DocBody', fontName='Helvetica', fontSize=8, leading=11, textColor=CLR_DARK, spaceAfter=3)
    tbl_cell = ParagraphStyle('TblCell', fontName='Helvetica', fontSize=7, leading=9, textColor=CLR_DARK)
    tbl_cell_bold = ParagraphStyle('TblCellB', fontName='Helvetica-Bold', fontSize=7, leading=9, textColor=CLR_DARK)
    tbl_cell_center = ParagraphStyle('TblCellC', fontName='Helvetica', fontSize=7, leading=9, textColor=CLR_DARK, alignment=1)
    tbl_header = ParagraphStyle('TblHdr', fontName='Helvetica-Bold', fontSize=7, leading=9, textColor=colors.white)

    story = []

    # --------------------------------------------------------------------------
    # PAGE 1: TITLE, METADATA, SECTION 1 (SCOPE), SECTION 2 (METHODOLOGY)
    # --------------------------------------------------------------------------
    story.append(Paragraph("EDUPREDICT AI: SOFTWARE TESTING & VERIFICATION REPORT", title_style))
    story.append(Paragraph("Comprehensive Verification Deliverable — Functional, Automated, and Responsive Test Audit", sub_style))

    # Metadata Table
    meta_pdf = [
        [Paragraph("<b>Project Name:</b> EduPredict AI – AI Learning Difficulty Predictor", tbl_cell), Paragraph("<b>Report Date:</b> November 4, 2026", tbl_cell)],
        [Paragraph("<b>Prepared For:</b> Project Team Lead", tbl_cell), Paragraph("<b>Prepared By:</b> Intern / Full-Stack QA Developer", tbl_cell)],
        [Paragraph("<b>Active Model Tag:</b> v1.0.0-production-baseline (LogisticRegression)", tbl_cell), Paragraph("<b>Status:</b> Technical Testing Deliverable", tbl_cell)]
    ]
    t_meta = Table(meta_pdf, colWidths=[243, 244])
    t_meta.setStyle(TableStyle([
        ('GRID', (0,0), (-1,-1), 0.5, CLR_BORDER),
        ('BACKGROUND', (0,0), (-1,-1), colors.HexColor('#F3F4F6')),
        ('TOPPADDING', (0,0), (-1,-1), 2.5),
        ('BOTTOMPADDING', (0,0), (-1,-1), 2.5),
        ('LEFTPADDING', (0,0), (-1,-1), 5),
        ('RIGHTPADDING', (0,0), (-1,-1), 5),
    ]))
    story.append(t_meta)
    story.append(Spacer(1, 5))

    story.append(Paragraph("1. Objective & Scope", h1_style))
    story.append(Paragraph(
        "This software testing report documents the verification campaign conducted on the EduPredict AI platform. "
        "The objective is to provide the Project Team Lead with an accurate, evidence-backed assessment of implemented functionality, "
        "automated test results, identified defects, and workflows requiring manual confirmation. The scope covers eight core modules:<br/>"
        "• <b>Module A: Authentication & User Governance:</b> JWT lifecycle, Argon2 hashing, RBAC routes, and multi-tab logout.<br/>"
        "• <b>Module B: Admin Management:</b> Global user directory, mentor-mentee pairing, and dataset staging.<br/>"
        "• <b>Module C: Instructor Tools:</b> Curriculum building, MCQ assessment schema validation, and PDF syllabus processing.<br/>"
        "• <b>Module D: Student Self-Directed Learning:</b> Difficulty badge display, quiz submission, recommendations, and telemetry.<br/>"
        "• <b>Module E: Machine Learning Engine:</b> v1.0.0-production-baseline LogisticRegression inference and risk scoring.<br/>"
        "• <b>Module F: AI Practice Quizzes:</b> MCQ schema integrity, offline fallback generators, and adaptive progression.<br/>"
        "• <b>Module G: Real-Time Chat & Notifications:</b> Role-isolated messaging, WebSocket delivery, and attachment streaming.<br/>"
        "• <b>Module H: Responsive UI & General Functionality:</b> Mobile 320px–430px, tablet, and desktop layout audits.",
        body_style
    ))
    story.append(Spacer(1, 3))

    story.append(Paragraph("2. Testing Methodology & Environment Setup", h1_style))
    story.append(Paragraph(
        "Testing utilized a multi-tier strategy combining automated backend pytest suites, frontend production build compilation, "
        "automated Selenium responsive audits, and functional integration workflows. Tests were executed on a standardized workstation: "
        "Windows 11 Enterprise (x86_64), Python 3.10.11 (Flask 3.0, Scikit-Learn 1.3.2), Node.js v20.18.0 (React 18.2, Vite 5.4.21, Tailwind CSS), "
        "and Google Chrome 130. Automated testing executed using SQLite in-memory isolation (DISABLE_MONGO_SYNC=True) to guarantee zero destructive "
        "overwrites to existing production records or model artifacts. Live external services (Google Gemini API and remote MongoDB Atlas replica set) "
        "are documented with their respective operational states.",
        body_style
    ))

    story.append(PageBreak())

    # --------------------------------------------------------------------------
    # PAGE 2: SECTION 3 (PART 1: MODULES A - D)
    # --------------------------------------------------------------------------
    story.append(Paragraph("3. Detailed Functional Test Cases & Results (Part 1: Modules A–D)", h1_style))
    story.append(Paragraph(
        "The following table details functional test cases for Authentication (A), Admin Governance (B), "
        "Instructor Curriculum (C), and Student Self-Directed Learning (D). Every scenario is linked to execution evidence.",
        body_style
    ))

    def make_tc_table(tc_list):
        tc_pdf_data = [
            [
                Paragraph("Test ID", tbl_header),
                Paragraph("Module", tbl_header),
                Paragraph("Functionality Tested", tbl_header),
                Paragraph("Test Method", tbl_header),
                Paragraph("Expected Result", tbl_header),
                Paragraph("Status", tbl_header),
                Paragraph("Evidence", tbl_header)
            ]
        ]
        for tc in tc_list:
            tc_pdf_data.append([
                Paragraph(f"<b>{tc[0]}</b>", tbl_cell_bold),
                Paragraph(tc[1], tbl_cell),
                Paragraph(tc[2], tbl_cell),
                Paragraph(tc[3], tbl_cell),
                Paragraph(tc[4], tbl_cell),
                Paragraph(tc[5], tbl_cell_center),
                Paragraph(tc[6], tbl_cell)
            ])
        t_tc = Table(tc_pdf_data, colWidths=[45, 45, 95, 95, 105, 42, 60], repeatRows=1)
        t_tc_style = [
            ('GRID', (0,0), (-1,-1), 0.5, CLR_BORDER),
            ('BACKGROUND', (0,0), (-1,0), CLR_GREEN),
            ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
            ('TOPPADDING', (0,0), (-1,-1), 1.2),
            ('BOTTOMPADDING', (0,0), (-1,-1), 1.2),
            ('LEFTPADDING', (0,0), (-1,-1), 2),
            ('RIGHTPADDING', (0,0), (-1,-1), 2),
        ]
        for r_i, tc in enumerate(tc_list):
            bg = CLR_PEND if "PENDING" in tc[5] else (CLR_BG_ALT if r_i % 2 == 1 else colors.white)
            t_tc_style.append(('BACKGROUND', (0, r_i + 1), (-1, r_i + 1), bg))
            if "PENDING" in tc[5]:
                t_tc_style.append(('BACKGROUND', (5, r_i + 1), (5, r_i + 1), CLR_PEND))
            else:
                t_tc_style.append(('BACKGROUND', (5, r_i + 1), (5, r_i + 1), CLR_PASS))
        t_tc.setStyle(TableStyle(t_tc_style))
        return t_tc

    story.append(make_tc_table(TEST_CASES_PART1))
    story.append(PageBreak())

    # --------------------------------------------------------------------------
    # PAGE 3: SECTION 3 (PART 2: MODULES E - H)
    # --------------------------------------------------------------------------
    story.append(Paragraph("3. Detailed Functional Test Cases & Results (Part 2: Modules E–H)", h1_style))
    story.append(Paragraph(
        "The following table details functional test cases for Machine Learning Engine (E), AI Practice Quizzes (F), "
        "Chat & Notifications (G), and Cross-Device Responsive UI (H).",
        body_style
    ))
    story.append(make_tc_table(TEST_CASES_PART2))
    story.append(PageBreak())

    # --------------------------------------------------------------------------
    # PAGE 4: SECTION 4 (SUMMARY) & SECTION 5 (DEFECTS & PENDING)
    # --------------------------------------------------------------------------
    story.append(Paragraph("4. Test Summary", h1_style))
    story.append(Paragraph(
        "The table below summarizes the testing outcome. Functional test cases represent specification requirements, "
        "whereas automated test executions represent physical assertions executed by test runners.",
        body_style
    ))

    sum_pdf_data = [
        [Paragraph("Testing Category / Metric", tbl_header), Paragraph("Actual Result & Scope", tbl_header)],
        [Paragraph("Total Functional Test Cases Defined", tbl_cell_bold), Paragraph(f"{TOTAL_TEST_COUNT} Scenarios (100.0%)", tbl_cell)],
        [Paragraph("Passed Functional Cases", tbl_cell_bold), Paragraph(f"<b>{PASSED_TEST_COUNT}</b> Scenarios ({PASSED_TEST_COUNT/TOTAL_TEST_COUNT*100:.1f}%)", tbl_cell)],
        [Paragraph("Failed Functional Cases", tbl_cell_bold), Paragraph(f"{FAILED_TEST_COUNT} Scenarios (0.0%)", tbl_cell)],
        [Paragraph("Blocked Functional Cases", tbl_cell_bold), Paragraph(f"{BLOCKED_TEST_COUNT} Scenarios (0.0%)", tbl_cell)],
        [Paragraph("Pending Manual Verification", tbl_cell_bold), Paragraph(f"{PENDING_TEST_COUNT} Scenarios ({PENDING_TEST_COUNT/TOTAL_TEST_COUNT*100:.1f}%)", tbl_cell)],
        [Paragraph("Automated Test Executions Run", tbl_cell_bold), Paragraph("<b>79 Executions</b> (69 Pytest backend + 1 Vite build + 9 Viewports) — 100% PASS", tbl_cell)],
        [Paragraph("Frontend Production Build", tbl_cell_bold), Paragraph("<b>PASS</b> (Vite 5.4.21 compiled 2,519 modules into 48 assets in 19.95s, 0 errors)", tbl_cell)],
        [Paragraph("Manual Verification Pending Workflows", tbl_cell_bold), Paragraph("3 Workflows (Live Gemini API, Scanned PDF OCR, Admin UI Filter Debounce)", tbl_cell)]
    ]
    t_sum = Table(sum_pdf_data, colWidths=[200, 287])
    t_sum.setStyle(TableStyle([
        ('GRID', (0,0), (-1,-1), 0.5, CLR_BORDER),
        ('BACKGROUND', (0,0), (-1,0), CLR_GREEN),
        ('BACKGROUND', (0,2), (-1,2), CLR_PASS),
        ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
        ('TOPPADDING', (0,0), (-1,-1), 2),
        ('BOTTOMPADDING', (0,0), (-1,-1), 2),
        ('LEFTPADDING', (0,0), (-1,-1), 4),
        ('RIGHTPADDING', (0,0), (-1,-1), 4),
    ]))
    story.append(t_sum)
    story.append(Spacer(1, 4))

    story.append(Paragraph("5. Defects & Pending Verification", h1_style))
    story.append(Paragraph(
        "During automated and responsive testing, 6 issues were documented and resolved. All defects have been retested and verified.",
        body_style
    ))

    def_pdf_data = [
        [
            Paragraph("Defect ID", tbl_header),
            Paragraph("Module", tbl_header),
            Paragraph("Issue Description", tbl_header),
            Paragraph("Severity", tbl_header),
            Paragraph("Status", tbl_header)
        ]
    ]
    for d in DEFECTS:
        def_pdf_data.append([
            Paragraph(f"<b>{d['id']}</b>", tbl_cell_bold),
            Paragraph(d['module'], tbl_cell),
            Paragraph(d['issue'], tbl_cell),
            Paragraph(d['severity'], tbl_cell_center),
            Paragraph(f"<b>{d['status']}</b>", tbl_cell_center)
        ])

    t_def = Table(def_pdf_data, colWidths=[55, 95, 217, 55, 65])
    t_def.setStyle(TableStyle([
        ('GRID', (0,0), (-1,-1), 0.5, CLR_BORDER),
        ('BACKGROUND', (0,0), (-1,0), CLR_GREEN),
        ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
        ('TOPPADDING', (0,0), (-1,-1), 2),
        ('BOTTOMPADDING', (0,0), (-1,-1), 2),
        ('LEFTPADDING', (0,0), (-1,-1), 3),
        ('RIGHTPADDING', (0,0), (-1,-1), 3),
        ('BACKGROUND', (4,1), (4,-1), CLR_PASS),
    ]))
    story.append(t_def)
    story.append(Spacer(1, 3))

    story.append(Paragraph("<b>Pending Manual Checks Register:</b>", h1_style))
    for check_id, module, title, reason in PENDING_MANUAL_CHECKS:
        story.append(Paragraph(f"• <b>[{check_id}] {title} ({module}):</b> {reason}", body_style))

    story.append(PageBreak())

    # --------------------------------------------------------------------------
    # PAGE 5: SECTION 6 (ML MODEL EVALUATION)
    # --------------------------------------------------------------------------
    story.append(Paragraph("6. Machine Learning Model Evaluation", h1_style))
    story.append(Paragraph(
        f"The active model deployed in EduPredict AI is <b>{ML_EVAL['model_name']}</b>. The model was evaluated on a synthetic "
        f"benchmark dataset of {ML_EVAL['total_samples']} student academic profiles generated via backend/ml/trainer.py, "
        f"partitioned using an 80/20 train/test split ({ML_EVAL['train_test_split']}). All metrics derive directly from the active model "
        f"artifact backend/artifacts/versions/v1.0.0-production-baseline/evaluation_report.json.<br/><br/>"
        "<b>Important Academic Disclosure:</b> While the synthetic benchmark demonstrates mathematical convergence and high safety recall "
        "(94.55% high-risk recall), this evaluation does not guarantee equivalent performance on live, diverse student cohorts. "
        "Formal pilot validation using real-world institutional student data is strictly required prior to production academic deployment.",
        body_style
    ))
    story.append(Spacer(1, 4))

    ml_pdf_sum = [
        [Paragraph("Evaluation Metric / Parameter", tbl_header), Paragraph("Verified Value on Held-Out Test Set (600 Synthetic Samples)", tbl_header)],
        [Paragraph("Active Model Tag & Architecture", tbl_cell_bold), Paragraph(ML_EVAL['model_name'], tbl_cell)],
        [Paragraph("Benchmark Dataset & Split", tbl_cell_bold), Paragraph(f"{ML_EVAL['dataset_type']} | {ML_EVAL['train_test_split']}", tbl_cell)],
        [Paragraph("Overall Test Accuracy", tbl_cell_bold), Paragraph(f"<b>{ML_EVAL['accuracy']}</b>", tbl_cell)],
        [Paragraph("Macro Precision & Macro Recall", tbl_cell_bold), Paragraph(f"{ML_EVAL['macro_precision']} Macro Precision | {ML_EVAL['macro_recall']} Macro Recall", tbl_cell)],
        [Paragraph("Macro F1-Score & Weighted F1-Score", tbl_cell_bold), Paragraph(f"{ML_EVAL['macro_f1']} Macro F1 | {ML_EVAL['weighted_f1']} Weighted F1", tbl_cell)],
        [Paragraph("5-Fold Cross-Validation Performance", tbl_cell_bold), Paragraph(f"{ML_EVAL['cv_macro_f1']} Mean Macro F1 on Folds", tbl_cell)]
    ]
    t_ml_sum = Table(ml_pdf_sum, colWidths=[200, 287])
    t_ml_sum.setStyle(TableStyle([
        ('GRID', (0,0), (-1,-1), 0.5, CLR_BORDER),
        ('BACKGROUND', (0,0), (-1,0), CLR_GREEN),
        ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
        ('TOPPADDING', (0,0), (-1,-1), 2),
        ('BOTTOMPADDING', (0,0), (-1,-1), 2),
        ('LEFTPADDING', (0,0), (-1,-1), 4),
        ('RIGHTPADDING', (0,0), (-1,-1), 4),
    ]))
    story.append(t_ml_sum)
    story.append(Spacer(1, 5))

    story.append(Paragraph("<b>Confusion Matrix (Independent Test Set — 600 Samples):</b>", h1_style))
    cm_pdf_data = [
        [
            Paragraph("Actual Class \\ Predicted", tbl_header),
            Paragraph("Predicted Low<br/>(Total: 258)", tbl_header),
            Paragraph("Predicted Moderate<br/>(Total: 142)", tbl_header),
            Paragraph("Predicted High<br/>(Total: 200)", tbl_header)
        ]
    ]
    for row in ML_EVAL['confusion_matrix']:
        cm_pdf_data.append([
            Paragraph(f"<b>{row[0]}</b>", tbl_cell),
            Paragraph(row[1], tbl_cell_center),
            Paragraph(row[2], tbl_cell_center),
            Paragraph(row[3], tbl_cell_center)
        ])

    t_cm = Table(cm_pdf_data, colWidths=[155, 110, 110, 112])
    t_cm.setStyle(TableStyle([
        ('GRID', (0,0), (-1,-1), 0.5, CLR_BORDER),
        ('BACKGROUND', (0,0), (-1,0), CLR_GREEN),
        ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
        ('TOPPADDING', (0,0), (-1,-1), 2),
        ('BOTTOMPADDING', (0,0), (-1,-1), 2),
        ('LEFTPADDING', (0,0), (-1,-1), 4),
        ('RIGHTPADDING', (0,0), (-1,-1), 4),
    ]))
    story.append(t_cm)
    story.append(Spacer(1, 4))

    story.append(Paragraph(
        "<b>Derivation Note:</b> The diagonal entries (252 Low + 120 Moderate + 191 High = 563) yield exactly 93.83% accuracy. "
        "Column marginals represent model predictions (258 Low, 142 Moderate, 200 High) and row marginals represent actual support "
        "(263 Low, 135 Moderate, 202 High), totaling 600 records with 100% mathematical consistency.",
        body_style
    ))

    story.append(PageBreak())

    # --------------------------------------------------------------------------
    # PAGE 6: SECTION 7 (SCREENSHOT EVIDENCE - PART 1: 01 TO 05)
    # --------------------------------------------------------------------------
    story.append(Paragraph("7. Screenshot Evidence (Screenshots 01–05)", h1_style))
    story.append(Paragraph(
        "Clean, labelled placeholders are provided below for manual screenshot insertion during demonstration review.",
        body_style
    ))

    def make_screenshot_block(items):
        elems = []
        for title, obs in items:
            elems.append(Paragraph(f"<b>{title}</b>", ParagraphStyle('SpTitle', fontName='Helvetica-Bold', fontSize=8, leading=10, textColor=CLR_GREEN)))
            sp_box_data = [[Paragraph("<i>[ INSERT ACTUAL SCREENSHOT HERE ]</i>", ParagraphStyle('SpBox', fontName='Helvetica-Oblique', fontSize=7.5, leading=9.5, textColor=CLR_MUTED, alignment=1))]]
            t_sp = Table(sp_box_data, colWidths=[487])
            t_sp.setStyle(TableStyle([
                ('GRID', (0,0), (-1,-1), 0.5, CLR_BORDER),
                ('BACKGROUND', (0,0), (-1,-1), CLR_BG_ALT),
                ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
                ('TOPPADDING', (0,0), (-1,-1), 8),
                ('BOTTOMPADDING', (0,0), (-1,-1), 8),
            ]))
            elems.append(t_sp)
            elems.append(Spacer(1, 1))
            elems.append(Paragraph(f"<b>Observation:</b> {obs}", ParagraphStyle('SpObs', fontName='Helvetica', fontSize=7, leading=9.5, textColor=CLR_DARK)))
            elems.append(Spacer(1, 3))
        return elems

    for el in make_screenshot_block(SCREENSHOT_ITEMS_P1):
        story.append(el)

    story.append(PageBreak())

    # --------------------------------------------------------------------------
    # PAGE 7: SECTION 7 (SCREENSHOT EVIDENCE - PART 2: 06 TO 10)
    # --------------------------------------------------------------------------
    story.append(Paragraph("7. Screenshot Evidence (Screenshots 06–10)", h1_style))
    story.append(Paragraph(
        "Clean, labelled placeholders are provided below for manual screenshot insertion during demonstration review.",
        body_style
    ))

    for el in make_screenshot_block(SCREENSHOT_ITEMS_P2):
        story.append(el)

    story.append(PageBreak())

    # --------------------------------------------------------------------------
    # PAGE 8: SECTION 8 (CONCLUSION & SIGN-OFF)
    # --------------------------------------------------------------------------
    story.append(Paragraph("8. Final Conclusion & Demonstration Readiness", h1_style))
    story.append(Paragraph(
        "<b>Testing Outcome Summary:</b><br/>"
        "EduPredict AI has successfully completed comprehensive functional, architectural, and cross-device responsive verification. "
        "A total of 40 functional scenarios were evaluated, with 37 achieving automated verification across 79 distinct automated executions. "
        "The frontend production build compiles cleanly (2,519 modules into 48 assets in 19.95s, zero syntax or bundling errors). "
        "Automated responsive audits across 9 device viewports (320px to 1920px) confirmed 0px horizontal scroll overflow.<br/><br/>"
        "<b>Main Functionalities Successfully Verified:</b><br/>"
        "• Core authentication, Argon2 hashing, 8-minute JWT access tokens, and RBAC route enforcement.<br/>"
        "• Admin governance, user directory search, and student-mentor pairing.<br/>"
        "• Instructor curriculum creation, topic hierarchy builder, and MCQ assessment validation.<br/>"
        "• Student difficulty classification, auto-graded practice quizzes, knowledge-gap diagnosis, and recommendations.<br/>"
        "• Role-isolated chat messaging (Student-to-Instructor only) and WebSocket delivery.<br/>"
        "• Responsive mobile navigation with streamlined 3-element navbar and popovers.<br/><br/>"
        "<b>Demonstration Readiness Recommendation:</b><br/>"
        "The platform is <b>READY FOR CONTROLLED STAKEHOLDER DEMONSTRATION</b>. All user workflows are structurally sound and verified. "
        "Full production academic deployment should proceed following two operational milestones: (1) live Google Gemini API key provisioning "
        "for cloud quiz generation, and (2) institutional pilot validation using real-world student data to supplement the synthetic baseline model.",
        body_style
    ))
    story.append(Spacer(1, 8))

    # Sign-off block
    sign_pdf = [
        [Paragraph("<b>SUBMITTED BY (INTERN / DEVELOPER):</b>", tbl_header), Paragraph("<b>REVIEWED & ACCEPTED BY (TEAM LEAD):</b>", tbl_header)],
        [
            Paragraph("Signature: ___________________________<br/>Name: Padmavathi S V<br/>Role: Intern / Full-Stack QA Developer<br/>Date: November 4, 2026", tbl_cell),
            Paragraph("Signature: ___________________________<br/>Name: Project Team Lead<br/>Role: Technical Lead / CSE Department<br/>Date: ________________________", tbl_cell)
        ]
    ]
    t_sign = Table(sign_pdf, colWidths=[243, 244])
    t_sign.setStyle(TableStyle([
        ('GRID', (0,0), (-1,-1), 0.5, CLR_BORDER),
        ('BACKGROUND', (0,0), (-1,0), CLR_GREEN),
        ('BACKGROUND', (0,1), (-1,1), CLR_BG_ALT),
        ('VALIGN', (0,0), (-1,-1), 'TOP'),
        ('TOPPADDING', (0,0), (-1,-1), 4),
        ('BOTTOMPADDING', (0,0), (-1,-1), 4),
        ('LEFTPADDING', (0,0), (-1,-1), 5),
        ('RIGHTPADDING', (0,0), (-1,-1), 5),
    ]))
    story.append(t_sign)

    doc.build(story, canvasmaker=NumberedCanvas)
    print(f"[PDF] Successfully saved PDF report to: {PDF_OUTPUT_PATH}")


if __name__ == '__main__':
    print("=" * 70)
    print("   GENERATING EDUPREDICT AI SOFTWARE TESTING REPORT (INTERN -> LEAD)   ")
    print("=" * 70)
    generate_docx()
    generate_pdf()
    print("=" * 70)
    print("All deliverables generated successfully!")
    print(f"  1. DOCX: {DOCX_OUTPUT_PATH}")
    print(f"  2. PDF:  {PDF_OUTPUT_PATH}")
    print("=" * 70)
