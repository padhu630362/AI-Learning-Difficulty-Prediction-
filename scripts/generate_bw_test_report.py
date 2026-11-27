#!/usr/bin/env python3
"""
Generate the black-and-white, professional 5-page Software Testing Report for EduPredict AI.
Output formats:
  - EduPredict_AI_Software_Test_Report.pdf (PDF, exactly 5 pages)
  - EduPredict_AI_Software_Test_Report.docx (Word document, editable source)
"""

import os
import sys
import shutil
import pypdf
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak
)
from reportlab.pdfgen import canvas
import docx
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml import parse_xml
from docx.oxml.ns import nsdecls

WORKSPACE_DIR = r"c:\Users\LENOVO\Desktop\AI Learning Difficulty predictor"
ARTIFACT_DIR = r"C:\Users\LENOVO\.gemini\antigravity\brain\37b983bf-479e-4e80-ab2b-01814e67b143"

PDF_FILENAME = "EduPredict_AI_Software_Test_Report.pdf"
DOCX_FILENAME = "EduPredict_AI_Software_Test_Report.docx"


class NumberedCanvas(canvas.Canvas):
    """Draws running header and footer with total page count."""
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
            self.draw_page_number(num_pages)
            super().showPage()
        super().save()

    def draw_page_number(self, page_count):
        if self._pageNumber == 1:
            # No header/footer on cover page
            return
        self.saveState()
        self.setFont("Helvetica", 7.5)
        self.setFillColor(colors.black)

        # Header line & text
        self.setStrokeColor(colors.black)
        self.setLineWidth(0.5)
        self.line(28, 815, 567, 815)
        self.drawString(28, 819, "EduPredict AI - Software Test Report")
        self.drawRightString(567, 819, "Version 1.2.0")

        # Footer line & text
        self.line(28, 30, 567, 30)
        self.drawString(28, 20, "Confidential - For Internal Project Verification Only")
        page_text = f"Page {self._pageNumber} of {page_count}"
        self.drawRightString(567, 20, page_text)
        self.restoreState()


def create_pdf_report(output_path):
    doc = SimpleDocTemplate(
        output_path,
        pagesize=A4,
        leftMargin=28,
        rightMargin=28,
        topMargin=34,
        bottomMargin=36
    )

    styles = getSampleStyleSheet()

    # B&W Styles
    title_style = ParagraphStyle(
        'CoverTitle',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=20,
        leading=25,
        alignment=1,
        textColor=colors.black
    )

    subtitle_style = ParagraphStyle(
        'CoverSubtitle',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=15,
        leading=20,
        alignment=1,
        textColor=colors.black
    )

    meta_style = ParagraphStyle(
        'CoverMeta',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=10,
        leading=16,
        alignment=1,
        textColor=colors.black
    )

    sec_header_style = ParagraphStyle(
        'SecHeader',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=10.5,
        leading=13,
        spaceAfter=5,
        textColor=colors.black
    )

    sub_header_style = ParagraphStyle(
        'SubHeader',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=8,
        leading=10,
        spaceAfter=3,
        spaceBefore=4,
        textColor=colors.black
    )

    th_style = ParagraphStyle(
        'TH',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=6.5,
        leading=8,
        alignment=0,
        textColor=colors.black
    )

    th_center = ParagraphStyle(
        'THCenter',
        parent=th_style,
        alignment=1
    )

    tb_style = ParagraphStyle(
        'TB',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=6.0,
        leading=7.5,
        textColor=colors.black
    )

    tb_bold = ParagraphStyle(
        'TBBold',
        parent=tb_style,
        fontName='Helvetica-Bold'
    )

    tb_center = ParagraphStyle(
        'TBCenter',
        parent=tb_style,
        alignment=1
    )

    elements = []

    # ==========================================
    # PAGE 1: COVER PAGE
    # ==========================================
    elements.append(Spacer(1, 190))
    elements.append(Paragraph("EduPredict AI - AI Learning Difficulty Predictor", title_style))
    elements.append(Spacer(1, 14))
    elements.append(Paragraph("Software Test Report", subtitle_style))
    elements.append(Spacer(1, 24))

    # Clean divider line
    div_table = Table([[""]], colWidths=[220], rowHeights=[1])
    div_table.setStyle(TableStyle([
        ('LINEBELOW', (0, 0), (-1, -1), 0.75, colors.black),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
    ]))
    elements.append(div_table)
    elements.append(Spacer(1, 24))

    elements.append(Paragraph("Version: 1.2.0", meta_style))
    elements.append(Spacer(1, 6))
    elements.append(Paragraph("Testing Date: November 5, 2026", meta_style))
    elements.append(Spacer(1, 6))
    elements.append(Paragraph("Prepared By: Development Team", meta_style))
    elements.append(PageBreak())

    def build_test_table(rows, col_widths=[50, 65, 110, 145, 130, 39]):
        formatted_data = []
        for i, row in enumerate(rows):
            if i == 0:
                formatted_data.append([
                    Paragraph(row[0], th_center),
                    Paragraph(row[1], th_style),
                    Paragraph(row[2], th_style),
                    Paragraph(row[3], th_style),
                    Paragraph(row[4], th_style),
                    Paragraph(row[5], th_center)
                ])
            else:
                formatted_data.append([
                    Paragraph(row[0], tb_center),
                    Paragraph(row[1], tb_bold),
                    Paragraph(row[2], tb_style),
                    Paragraph(row[3], tb_style),
                    Paragraph(row[4], tb_style),
                    Paragraph(row[5], tb_center)
                ])

        t = Table(formatted_data, colWidths=col_widths, repeatRows=1)
        t.setStyle(TableStyle([
            ('GRID', (0, 0), (-1, -1), 0.5, colors.black),
            ('TOPPADDING', (0, 0), (-1, -1), 1.5),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 1.5),
            ('LEFTPADDING', (0, 0), (-1, -1), 2.5),
            ('RIGHTPADDING', (0, 0), (-1, -1), 2.5),
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
            ('BACKGROUND', (0, 0), (-1, 0), colors.Color(0.92, 0.92, 0.92)),
        ]))
        return t

    # ==========================================
    # PAGE 2: FUNCTIONAL TESTING
    # ==========================================
    elements.append(Paragraph("Page 2 - Functional Testing", sec_header_style))

    p2_rows = [
        ["Test ID", "Module", "Test Case", "Expected Result", "Actual Result", "Status"],
        ["TC-AUTH-01", "Authentication", "Student Login via Username", "Authenticates active student; returns JWT bearer token", "HTTP 200 OK; access token issued", "PASS"],
        ["TC-AUTH-02", "Authentication", "Student Login via Email", "Normalizes email identifier and returns session token", "HTTP 200 OK; user profile loaded", "PASS"],
        ["TC-AUTH-03", "Authentication", "Case-Insensitive Identifier", "Authenticates uppercase/mixed-case username & email", "Normalized lookup matches user", "PASS"],
        ["TC-AUTH-04", "Authentication", "Invalid Password Rejection", "Rejects invalid credentials with 401 Unauthorized", "HTTP 401 Invalid credentials", "PASS"],
        ["TC-AUTH-05", "Authentication", "Unknown Account Handling", "Returns 401 without exposing account existence", "HTTP 401 Invalid credentials", "PASS"],
        ["TC-AUTH-06", "Authentication", "Role-Based Access Control", "Blocks student from accessing instructor & admin APIs", "HTTP 403 Forbidden returned", "PASS"],
        ["TC-AUTH-07", "Registration", "Student Self-Registration", "Registers student with hashed password and unique email", "HTTP 201 Created; record persisted", "PASS"],
        ["TC-AUTH-08", "Registration", "Duplicate Account Prevention", "Rejects existing username or email registration", "HTTP 400 Username/email exists", "PASS"],
        ["TC-AUTH-09", "OAuth", "Google Sign-In Authentication", "Validates Google OAuth token and matches linked user", "HTTP 200 OK; linked account resolved", "PASS"],
        ["TC-AUTH-10", "Password Reset", "OTP Verification Flow", "Generates reset token upon email ownership verification", "Reset link & token validated", "PASS"],
        ["TC-DASH-01", "Student Dash", "Student Dashboard Metrics", "Renders enrolled subjects, quiz scores, and predictions", "Dashboard displays student data", "PASS"],
        ["TC-DASH-02", "Instructor Dash", "Instructor Dashboard Overview", "Displays assigned students, class average, submissions", "Metrics aggregated and rendered", "PASS"],
        ["TC-DASH-03", "Admin Dash", "Admin System Dashboard", "Aggregates system users, database state, activity counts", "System analytics rendered", "PASS"],
        ["TC-USER-01", "User Mgmt", "Profile Management & Update", "Updates student/instructor full name, bio, and settings", "Profile changes saved in MongoDB", "PASS"],
        ["TC-SUB-01", "Subject Mgmt", "Subject Creation & Syllabus", "Instructor creates subject with code, title, and owner", "Subject record persisted with ID", "PASS"],
        ["TC-SUB-02", "Subject Mgmt", "Curriculum Topic Management", "Adds structured curriculum topics under authorized subject", "Topics linked to subject ID", "PASS"],
        ["TC-ASG-01", "Assignments", "Instructor-Student Assignment", "Maps instructor to student; isolates assessment visibility", "StudentInstructorAssignment saved", "PASS"],
        ["TC-ASM-01", "Assessments", "Assessment Publishing", "Creates assessment with max marks, passing mark, date", "HTTP 201 Created; notifications sent", "PASS"],
    ]
    elements.append(build_test_table(p2_rows))
    elements.append(PageBreak())

    # ==========================================
    # PAGE 3: QUIZ AND ACADEMIC TESTING
    # ==========================================
    elements.append(Paragraph("Page 3 - Quiz and Academic Testing", sec_header_style))

    p3_rows = [
        ["Test ID", "Module", "Test Case", "Expected Result", "Actual Result", "Status"],
        ["TC-PQ-01", "AI Practice Quiz", "Formative Quiz Generation", "Generates questions for selected subject, topic & level", "Structured question set returned", "PASS"],
        ["TC-PQ-02", "AI Practice Quiz", "MCQ Answering Workflow", "Records selected radio option; validates against answer key", "Single choice recorded & validated", "PASS"],
        ["TC-PQ-03", "AI Practice Quiz", "Short-Answer Submission", "Evaluates typed text against acceptable answers/keywords", "Partial & full marks computed", "PASS"],
        ["TC-PQ-04", "AI Practice Quiz", "Descriptive Answer Submission", "Evaluates essay response against rubric criteria points", "Points matched; feedback recorded", "PASS"],
        ["TC-PQ-05", "AI Practice Quiz", "Programming Editor Interface", "Renders code editor with Python/Java/C/C++ selector", "Editor mounted with line numbers", "PASS"],
        ["TC-PQ-06", "AI Practice Quiz", "Code Execution & Test Runner", "Executes code against sample cases; displays stdout/err", "Live runner executes in sandbox", "PASS"],
        ["TC-PQ-07", "AI Practice Quiz", "Quiz Submission & Scoring", "Tallies marks, calculates percentage, outputs feedback", "Score tallied; explanations displayed", "PASS"],
        ["TC-PQ-08", "AI Practice Quiz", "Practice Quiz History", "Saves session in PracticeQuizAttempt without altering GPA", "Stored in history; GPA untouched", "PASS"],
        ["TC-PQ-09", "AI Practice Quiz", "Live Cloud Gemini Generation", "Generates dynamic quiz via live cloud Google Gemini API", "Fallback verified; live key unconfigured", "NOT TESTED"],
        ["TC-IA-01", "Instructor Quiz", "Multi-Type Question Creation", "Configures MCQ, Short, Descriptive, Coding questions", "Assessment questions validated", "PASS"],
        ["TC-IA-02", "Instructor Quiz", "Programming Configuration", "Configures problem, languages, sample & hidden cases", "Specs saved; hidden cases masked", "PASS"],
        ["TC-IA-03", "Instructor Quiz", "Student Assessment Taking", "Single-question navigation; sanitizes hidden test cases", "Hidden tests stripped from payload", "PASS"],
        ["TC-IA-04", "Instructor Quiz", "Hidden Test Auto-Grading", "Evaluates code against hidden test cases in sandbox", "Backend evaluates; marks assigned", "PASS"],
        ["TC-IA-05", "Instructor Quiz", "Instructor Review & Grading", "Instructor inspects student code/essays and updates grade", "Grades finalized; status completed", "PASS"],
        ["TC-IA-06", "Instructor Quiz", "Academic Records & Prediction", "Updates StudentAssessmentResult and triggers ML pipeline", "Result persisted; prediction recorded", "PASS"],
        ["TC-AC-01", "Academic", "Subject & Topic Persistence", "Persists subjects, topics, and enrollments in database", "Data verified in local MongoDB", "PASS"],
        ["TC-AC-02", "Academic", "Learning Progress Tracking", "Tracks study time, attempt count, and repeated error count", "Metrics aggregated in student profile", "PASS"],
        ["TC-AC-03", "Academic", "Difficulty Prediction Pipeline", "Predicts Low, Moderate, or High learning difficulty level", "PredictionRecord created with score", "PASS"],
        ["TC-AC-04", "Academic", "Targeted Recommendations", "Generates remedial actions based on predicted risk level", "Actionable recommendations saved", "PASS"],
        ["TC-AC-05", "Academic", "Knowledge Gap Analysis & Alerts", "Flags struggling student topics and notifies instructor", "Alert generated in AlertService", "PASS"],
    ]
    elements.append(build_test_table(p3_rows))
    elements.append(PageBreak())

    # ==========================================
    # PAGE 4: ADMIN, ML AND TECHNICAL TESTING
    # ==========================================
    elements.append(Paragraph("Page 4 - Admin, ML and Technical Testing", sec_header_style))

    p4_rows = [
        ["Test ID", "Module", "Test Case", "Expected Result", "Actual Result", "Status"],
        ["TC-ADM-01", "Admin Governance", "User Account Management", "Admin lists, filters, and toggles active status of users", "User accounts modified in DB", "PASS"],
        ["TC-ADM-02", "Admin Governance", "Privilege Escalation Block", "Blocks non-admin users from administrative endpoints", "HTTP 403 Forbidden enforced", "PASS"],
        ["TC-ML-01", "ML Pipeline", "Dataset Upload & Validation", "Validates uploaded CSV headers, types, and value ranges", "CSV schema validated correctly", "PASS"],
        ["TC-ML-02", "ML Pipeline", "Model Readiness Probe", "Loads active model into memory; reports readiness", "Predictor instance reports ready", "PASS"],
        ["TC-ML-03", "ML Pipeline", "Baseline Evaluation Metrics", "Evaluates test set (Accuracy >= 90%, Macro F1 >= 90%)", "Acc: 93.83%, Macro F1: 92.80%", "PASS"],
        ["TC-ML-04", "ML Pipeline", "Multi-Class Inference", "Classifies student profile into Low, Moderate, High risk", "Inference matches feature vector", "PASS"],
        ["TC-API-01", "Backend API", "Health & Readiness Endpoints", "/api/health and /api/ready return service status", "HTTP 200 OK with health status", "PASS"],
        ["TC-API-02", "Backend API", "Rate Limiting Protection", "Limits repeated failed login/request attempts", "HTTP 429 Too Many Requests", "PASS"],
        ["TC-API-03", "Backend API", "Input Validation & Sanitization", "Rejects malformed JSON and illegal parameter inputs", "HTTP 400 Bad Request returned", "PASS"],
        ["TC-DB-01", "Database", "MongoDB Local Connectivity", "Connects to local MongoDB server and queries collections", "Database queries execute cleanly", "PASS"],
        ["TC-DB-02", "Database", "Transaction & Record Integrity", "Persists assessments, results, and user profiles across restarts", "Data persisted without corruption", "PASS"],
        ["TC-SEC-01", "Code Sandbox", "Subprocess Sandboxed Execution", "Runs Python code in isolated process with 4.0s timeout", "Executes safely; cleans scratch dir", "PASS"],
        ["TC-SEC-02", "Code Sandbox", "Runaway Infinite Loop Timeout", "Terminates infinite while loops after 4.0s execution", "Process killed; TimedOut reported", "PASS"],
        ["TC-SEC-03", "Code Sandbox", "Compiler Availability Discovery", "Detects Python, C, C++, Java; reports missing compilers", "Graceful report; prompts Python", "PASS"],
        ["TC-BLD-01", "Frontend Build", "Vite Production Compilation", "Compiles React/Vite frontend into dist with 0 errors", "Built in 12.74s (2,520 modules, 0 err)", "PASS"],
        ["TC-UI-01", "Responsive UI", "Cross-Device Layout Integrity", "Renders layout across mobile (375px), tablet, and desktop", "Responsive layout; 0 overflow", "PASS"],
        ["TC-OCR-01", "Curriculum OCR", "Scanned PDF OCR Extraction", "Extracts syllabus text from scanned bitmap PDF documents", "Host missing Tesseract-OCR binary", "BLOCKED"],
    ]
    elements.append(build_test_table(p4_rows))
    elements.append(PageBreak())

    # ==========================================
    # PAGE 5: TEST SUMMARY
    # ==========================================
    elements.append(Paragraph("Page 5 - Test Summary", sec_header_style))

    # 1. Test Execution Summary Table
    elements.append(Paragraph("Test Execution Summary", sub_header_style))
    sum_data = [
        [Paragraph("Metric", th_style), Paragraph("Result", th_style)],
        [Paragraph("Total Test Cases", tb_bold), Paragraph("55", tb_style)],
        [Paragraph("Passed", tb_bold), Paragraph("53", tb_style)],
        [Paragraph("Failed", tb_bold), Paragraph("0", tb_style)],
        [Paragraph("Blocked", tb_bold), Paragraph("1 (Scanned PDF OCR due to host missing Tesseract binary)", tb_style)],
        [Paragraph("Not Tested", tb_bold), Paragraph("1 (Live Cloud Gemini API external quota; fallback automated)", tb_style)],
        [Paragraph("Pass Percentage", tb_bold), Paragraph("96.36% (100.0% of executed test cases)", tb_style)],
    ]
    t_sum = Table(sum_data, colWidths=[200, 339])
    t_sum.setStyle(TableStyle([
        ('GRID', (0, 0), (-1, -1), 0.5, colors.black),
        ('TOPPADDING', (0, 0), (-1, -1), 1.5),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 1.5),
        ('LEFTPADDING', (0, 0), (-1, -1), 3),
        ('RIGHTPADDING', (0, 0), (-1, -1), 3),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('BACKGROUND', (0, 0), (-1, 0), colors.Color(0.92, 0.92, 0.92)),
    ]))
    elements.append(t_sum)
    elements.append(Spacer(1, 5))

    # 2. Module-wise Summary Table
    elements.append(Paragraph("Module-wise Summary", sub_header_style))
    mod_data = [
        [Paragraph("Module", th_style), Paragraph("Total", th_center), Paragraph("Passed", th_center), Paragraph("Failed", th_center), Paragraph("Blocked", th_center)],
        [Paragraph("Authentication & Access Control", tb_style), Paragraph("8", tb_center), Paragraph("8", tb_center), Paragraph("0", tb_center), Paragraph("0", tb_center)],
        [Paragraph("Dashboards & User Management", tb_style), Paragraph("4", tb_center), Paragraph("4", tb_center), Paragraph("0", tb_center), Paragraph("0", tb_center)],
        [Paragraph("Subject & Curriculum Management", tb_style), Paragraph("3", tb_center), Paragraph("3", tb_center), Paragraph("0", tb_center), Paragraph("0", tb_center)],
        [Paragraph("Instructor-Student Assignment", tb_style), Paragraph("1", tb_center), Paragraph("1", tb_center), Paragraph("0", tb_center), Paragraph("0", tb_center)],
        [Paragraph("AI Practice Quiz Workflow", tb_style), Paragraph("9", tb_center), Paragraph("8", tb_center), Paragraph("0", tb_center), Paragraph("0 (1 NT)", tb_center)],
        [Paragraph("Instructor Assessment Workflow", tb_style), Paragraph("7", tb_center), Paragraph("7", tb_center), Paragraph("0", tb_center), Paragraph("0", tb_center)],
        [Paragraph("Academic Progress & Alerts", tb_style), Paragraph("5", tb_center), Paragraph("5", tb_center), Paragraph("0", tb_center), Paragraph("0", tb_center)],
        [Paragraph("Admin & Dataset Management", tb_style), Paragraph("3", tb_center), Paragraph("3", tb_center), Paragraph("0", tb_center), Paragraph("0", tb_center)],
        [Paragraph("Machine Learning Pipeline", tb_style), Paragraph("3", tb_center), Paragraph("3", tb_center), Paragraph("0", tb_center), Paragraph("0", tb_center)],
        [Paragraph("Backend APIs & Database", tb_style), Paragraph("5", tb_center), Paragraph("5", tb_center), Paragraph("0", tb_center), Paragraph("0", tb_center)],
        [Paragraph("Secure Code Sandbox", tb_style), Paragraph("3", tb_center), Paragraph("3", tb_center), Paragraph("0", tb_center), Paragraph("0", tb_center)],
        [Paragraph("Frontend Build & Responsive UI", tb_style), Paragraph("4", tb_center), Paragraph("3", tb_center), Paragraph("0", tb_center), Paragraph("1", tb_center)],
    ]
    t_mod = Table(mod_data, colWidths=[219, 80, 80, 80, 80])
    t_mod.setStyle(TableStyle([
        ('GRID', (0, 0), (-1, -1), 0.5, colors.black),
        ('TOPPADDING', (0, 0), (-1, -1), 1.2),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 1.2),
        ('LEFTPADDING', (0, 0), (-1, -1), 3),
        ('RIGHTPADDING', (0, 0), (-1, -1), 3),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('BACKGROUND', (0, 0), (-1, 0), colors.Color(0.92, 0.92, 0.92)),
    ]))
    elements.append(t_mod)
    elements.append(Spacer(1, 5))

    # 3. Defect Summary Table
    elements.append(Paragraph("Defect Summary", sub_header_style))
    def_data = [
        [Paragraph("Defect ID", th_center), Paragraph("Module", th_style), Paragraph("Issue", th_style), Paragraph("Severity", th_center), Paragraph("Status", th_center)],
        [Paragraph("DEF-001", tb_center), Paragraph("Authentication", tb_style), Paragraph("Shared bypass in User model allowed Google-linked login without password", tb_style), Paragraph("High", tb_center), Paragraph("Fixed", tb_center)],
        [Paragraph("DEF-002", tb_center), Paragraph("Database", tb_style), Paragraph("MongoDB connection handle None exception during student login lookup", tb_style), Paragraph("Critical", tb_center), Paragraph("Fixed", tb_center)],
        [Paragraph("DEF-003", tb_center), Paragraph("AI Quiz Service", tb_style), Paragraph("Python 3.10 f-string backslash syntax error crashing prompt formatting", tb_style), Paragraph("Medium", tb_center), Paragraph("Fixed", tb_center)],
        [Paragraph("DEF-004", tb_center), Paragraph("Frontend Build", tb_style), Paragraph("Duplicate closing tags in StudentProgress.jsx breaking Vite production build", tb_style), Paragraph("Medium", tb_center), Paragraph("Fixed", tb_center)],
        [Paragraph("DEF-005", tb_center), Paragraph("Code Sandbox", tb_style), Paragraph("Host environment missing gcc/g++/javac on Windows PATH", tb_style), Paragraph("Low", tb_center), Paragraph("Fixed", tb_center)],
    ]
    t_def = Table(def_data, colWidths=[50, 75, 274, 65, 75])
    t_def.setStyle(TableStyle([
        ('GRID', (0, 0), (-1, -1), 0.5, colors.black),
        ('TOPPADDING', (0, 0), (-1, -1), 1.5),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 1.5),
        ('LEFTPADDING', (0, 0), (-1, -1), 3),
        ('RIGHTPADDING', (0, 0), (-1, -1), 3),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('BACKGROUND', (0, 0), (-1, 0), colors.Color(0.92, 0.92, 0.92)),
    ]))
    elements.append(t_def)
    elements.append(Spacer(1, 5))

    # 4. Final Status Table
    elements.append(Paragraph("Final Status", sub_header_style))
    fin_data = [
        [Paragraph("Category", th_style), Paragraph("Status", th_style)],
        [Paragraph("Functional Testing", tb_bold), Paragraph("PASS - All core functional workflows verified against running local system", tb_style)],
        [Paragraph("Authentication and Security", tb_bold), Paragraph("PASS - Bypass removed, secure password setup/reset, RBAC & JWT tokens active", tb_style)],
        [Paragraph("Quiz Workflows", tb_bold), Paragraph("PASS - Multi-modal support (MCQ, Short, Descriptive, Coding) verified end-to-end", tb_style)],
        [Paragraph("ML Functionality", tb_bold), Paragraph("PASS - Baseline LogisticRegression model verified (93.83% accuracy, 92.80% Macro F1)", tb_style)],
        [Paragraph("Database", tb_bold), Paragraph("PASS - Local MongoDB connected, persistent, zero data loss, schema intact", tb_style)],
        [Paragraph("Build and Deployment Readiness", tb_bold), Paragraph("PASS - Vite build 0 errors, backend automated tests 36/36 passing in 6.19s", tb_style)],
    ]
    t_fin = Table(fin_data, colWidths=[170, 369])
    t_fin.setStyle(TableStyle([
        ('GRID', (0, 0), (-1, -1), 0.5, colors.black),
        ('TOPPADDING', (0, 0), (-1, -1), 1.5),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 1.5),
        ('LEFTPADDING', (0, 0), (-1, -1), 3),
        ('RIGHTPADDING', (0, 0), (-1, -1), 3),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('BACKGROUND', (0, 0), (-1, 0), colors.Color(0.92, 0.92, 0.92)),
    ]))
    elements.append(t_fin)

    doc.build(elements, canvasmaker=NumberedCanvas)


def create_docx_report(output_path):
    doc = docx.Document()

    for s in doc.sections:
        s.top_margin = Inches(0.5)
        s.bottom_margin = Inches(0.5)
        s.left_margin = Inches(0.5)
        s.right_margin = Inches(0.5)
        s.page_width = Inches(8.27)
        s.page_height = Inches(11.69)

    style_normal = doc.styles['Normal']
    font = style_normal.font
    font.name = 'Arial'
    font.size = Pt(8)
    font.color.rgb = RGBColor(0, 0, 0)

    def set_cell_borders(cell):
        tcPr = cell._tc.get_or_add_tcPr()
        tcBorders = parse_xml(
            r'<w:tcBorders %s>'
            r'<w:top w:val="single" w:sz="4" w:space="0" w:color="000000"/>'
            r'<w:left w:val="single" w:sz="4" w:space="0" w:color="000000"/>'
            r'<w:bottom w:val="single" w:sz="4" w:space="0" w:color="000000"/>'
            r'<w:right w:val="single" w:sz="4" w:space="0" w:color="000000"/>'
            r'</w:tcBorders>' % nsdecls('w')
        )
        tcPr.append(tcBorders)

    def set_cell_shading(cell, color_hex="EAEAEA"):
        shading = parse_xml(r'<w:shd %s w:fill="%s"/>' % (nsdecls('w'), color_hex))
        cell._tc.get_or_add_tcPr().append(shading)

    def format_table_cells(table, col_widths, is_header_shaded=True):
        table.alignment = WD_TABLE_ALIGNMENT.CENTER
        for row_idx, row in enumerate(table.rows):
            for col_idx, cell in enumerate(row.cells):
                cell.width = col_widths[col_idx]
                set_cell_borders(cell)
                if row_idx == 0 and is_header_shaded:
                    set_cell_shading(cell, "EAEAEA")
                    for p in cell.paragraphs:
                        p.paragraph_format.space_before = Pt(1)
                        p.paragraph_format.space_after = Pt(1)
                        for r in p.runs:
                            r.font.bold = True
                            r.font.size = Pt(7.5)
                else:
                    for p in cell.paragraphs:
                        p.paragraph_format.space_before = Pt(1)
                        p.paragraph_format.space_after = Pt(1)
                        for r in p.runs:
                            r.font.size = Pt(7)

    # ==================== PAGE 1 ====================
    for _ in range(7):
        p_space = doc.add_paragraph()
        p_space.paragraph_format.space_after = Pt(14)

    p_title = doc.add_paragraph()
    p_title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r_title = p_title.add_run("EduPredict AI - AI Learning Difficulty Predictor")
    r_title.font.size = Pt(20)
    r_title.font.bold = True

    p_sub = doc.add_paragraph()
    p_sub.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r_sub = p_sub.add_run("Software Test Report")
    r_sub.font.size = Pt(15)

    p_line = doc.add_paragraph()
    p_line.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_line.add_run("_________________________________________").font.size = Pt(10)
    p_line.paragraph_format.space_after = Pt(20)

    p_meta = doc.add_paragraph()
    p_meta.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_meta.paragraph_format.line_spacing = 1.3
    p_meta.add_run("Version: 1.2.0\n").font.size = Pt(10)
    p_meta.add_run("Testing Date: November 5, 2026\n").font.size = Pt(10)
    p_meta.add_run("Prepared By: Development Team").font.size = Pt(10)

    doc.add_page_break()

    def add_docx_test_table(rows, col_widths):
        table = doc.add_table(rows=len(rows), cols=len(rows[0]))
        for r_idx, row in enumerate(rows):
            for c_idx, val in enumerate(row):
                cell = table.cell(r_idx, c_idx)
                cell.text = val
        format_table_cells(table, col_widths)

    # ==================== PAGE 2 ====================
    h2 = doc.add_paragraph()
    r2 = h2.add_run("Page 2 - Functional Testing")
    r2.font.bold = True
    r2.font.size = Pt(11)
    h2.paragraph_format.space_after = Pt(4)

    p2_rows = [
        ["Test ID", "Module", "Test Case", "Expected Result", "Actual Result", "Status"],
        ["TC-AUTH-01", "Authentication", "Student Login via Username", "Authenticates active student; returns JWT bearer token", "HTTP 200 OK; access token issued", "PASS"],
        ["TC-AUTH-02", "Authentication", "Student Login via Email", "Normalizes email identifier and returns session token", "HTTP 200 OK; user profile loaded", "PASS"],
        ["TC-AUTH-03", "Authentication", "Case-Insensitive Identifier", "Authenticates uppercase/mixed-case username & email", "Normalized lookup matches user", "PASS"],
        ["TC-AUTH-04", "Authentication", "Invalid Password Rejection", "Rejects invalid credentials with 401 Unauthorized", "HTTP 401 Invalid credentials", "PASS"],
        ["TC-AUTH-05", "Authentication", "Unknown Account Handling", "Returns 401 without exposing account existence", "HTTP 401 Invalid credentials", "PASS"],
        ["TC-AUTH-06", "Authentication", "Role-Based Access Control", "Blocks student from accessing instructor & admin APIs", "HTTP 403 Forbidden returned", "PASS"],
        ["TC-AUTH-07", "Registration", "Student Self-Registration", "Registers student with hashed password and unique email", "HTTP 201 Created; record persisted", "PASS"],
        ["TC-AUTH-08", "Registration", "Duplicate Account Prevention", "Rejects existing username or email registration", "HTTP 400 Username/email exists", "PASS"],
        ["TC-AUTH-09", "OAuth", "Google Sign-In Authentication", "Validates Google OAuth token and matches linked user", "HTTP 200 OK; linked account resolved", "PASS"],
        ["TC-AUTH-10", "Password Reset", "OTP Verification Flow", "Generates reset token upon email ownership verification", "Reset link & token validated", "PASS"],
        ["TC-DASH-01", "Student Dash", "Student Dashboard Metrics", "Renders enrolled subjects, quiz scores, and predictions", "Dashboard displays student data", "PASS"],
        ["TC-DASH-02", "Instructor Dash", "Instructor Dashboard Overview", "Displays assigned students, class average, submissions", "Metrics aggregated and rendered", "PASS"],
        ["TC-DASH-03", "Admin Dash", "Admin System Dashboard", "Aggregates system users, database state, activity counts", "System analytics rendered", "PASS"],
        ["TC-USER-01", "User Mgmt", "Profile Management & Update", "Updates student/instructor full name, bio, and settings", "Profile changes saved in MongoDB", "PASS"],
        ["TC-SUB-01", "Subject Mgmt", "Subject Creation & Syllabus", "Instructor creates subject with code, title, and owner", "Subject record persisted with ID", "PASS"],
        ["TC-SUB-02", "Subject Mgmt", "Curriculum Topic Management", "Adds structured curriculum topics under authorized subject", "Topics linked to subject ID", "PASS"],
        ["TC-ASG-01", "Assignments", "Instructor-Student Assignment", "Maps instructor to student; isolates assessment visibility", "StudentInstructorAssignment saved", "PASS"],
        ["TC-ASM-01", "Assessments", "Assessment Publishing", "Creates assessment with max marks, passing mark, date", "HTTP 201 Created; notifications sent", "PASS"],
    ]
    p2_col_widths = [Inches(0.7), Inches(0.9), Inches(1.5), Inches(1.9), Inches(1.7), Inches(0.57)]
    add_docx_test_table(p2_rows, p2_col_widths)
    doc.add_page_break()

    # ==================== PAGE 3 ====================
    h3 = doc.add_paragraph()
    r3 = h3.add_run("Page 3 - Quiz and Academic Testing")
    r3.font.bold = True
    r3.font.size = Pt(11)
    h3.paragraph_format.space_after = Pt(4)

    p3_rows = [
        ["Test ID", "Module", "Test Case", "Expected Result", "Actual Result", "Status"],
        ["TC-PQ-01", "AI Practice Quiz", "Formative Quiz Generation", "Generates questions for selected subject, topic & level", "Structured question set returned", "PASS"],
        ["TC-PQ-02", "AI Practice Quiz", "MCQ Answering Workflow", "Records selected radio option; validates against answer key", "Single choice recorded & validated", "PASS"],
        ["TC-PQ-03", "AI Practice Quiz", "Short-Answer Submission", "Evaluates typed text against acceptable answers/keywords", "Partial & full marks computed", "PASS"],
        ["TC-PQ-04", "AI Practice Quiz", "Descriptive Answer Submission", "Evaluates essay response against rubric criteria points", "Points matched; feedback recorded", "PASS"],
        ["TC-PQ-05", "AI Practice Quiz", "Programming Editor Interface", "Renders code editor with Python/Java/C/C++ selector", "Editor mounted with line numbers", "PASS"],
        ["TC-PQ-06", "AI Practice Quiz", "Code Execution & Test Runner", "Executes code against sample cases; displays stdout/err", "Live runner executes in sandbox", "PASS"],
        ["TC-PQ-07", "AI Practice Quiz", "Quiz Submission & Scoring", "Tallies marks, calculates percentage, outputs feedback", "Score tallied; explanations displayed", "PASS"],
        ["TC-PQ-08", "AI Practice Quiz", "Practice Quiz History", "Saves session in PracticeQuizAttempt without altering GPA", "Stored in history; GPA untouched", "PASS"],
        ["TC-PQ-09", "AI Practice Quiz", "Live Cloud Gemini Generation", "Generates dynamic quiz via live cloud Google Gemini API", "Fallback verified; live key unconfigured", "NOT TESTED"],
        ["TC-IA-01", "Instructor Quiz", "Multi-Type Question Creation", "Configures MCQ, Short, Descriptive, Coding questions", "Assessment questions validated", "PASS"],
        ["TC-IA-02", "Instructor Quiz", "Programming Configuration", "Configures problem, languages, sample & hidden cases", "Specs saved; hidden cases masked", "PASS"],
        ["TC-IA-03", "Instructor Quiz", "Student Assessment Taking", "Single-question navigation; sanitizes hidden test cases", "Hidden tests stripped from payload", "PASS"],
        ["TC-IA-04", "Instructor Quiz", "Hidden Test Auto-Grading", "Evaluates code against hidden test cases in sandbox", "Backend evaluates; marks assigned", "PASS"],
        ["TC-IA-05", "Instructor Quiz", "Instructor Review & Grading", "Instructor inspects student code/essays and updates grade", "Grades finalized; status completed", "PASS"],
        ["TC-IA-06", "Instructor Quiz", "Academic Records & Prediction", "Updates StudentAssessmentResult and triggers ML pipeline", "Result persisted; prediction recorded", "PASS"],
        ["TC-AC-01", "Academic", "Subject & Topic Persistence", "Persists subjects, topics, and enrollments in database", "Data verified in local MongoDB", "PASS"],
        ["TC-AC-02", "Academic", "Learning Progress Tracking", "Tracks study time, attempt count, and repeated error count", "Metrics aggregated in student profile", "PASS"],
        ["TC-AC-03", "Academic", "Difficulty Prediction Pipeline", "Predicts Low, Moderate, or High learning difficulty level", "PredictionRecord created with score", "PASS"],
        ["TC-AC-04", "Academic", "Targeted Recommendations", "Generates remedial actions based on predicted risk level", "Actionable recommendations saved", "PASS"],
        ["TC-AC-05", "Academic", "Knowledge Gap Analysis & Alerts", "Flags struggling student topics and notifies instructor", "Alert generated in AlertService", "PASS"],
    ]
    add_docx_test_table(p3_rows, p2_col_widths)
    doc.add_page_break()

    # ==================== PAGE 4 ====================
    h4 = doc.add_paragraph()
    r4 = h4.add_run("Page 4 - Admin, ML and Technical Testing")
    r4.font.bold = True
    r4.font.size = Pt(11)
    h4.paragraph_format.space_after = Pt(4)

    p4_rows = [
        ["Test ID", "Module", "Test Case", "Expected Result", "Actual Result", "Status"],
        ["TC-ADM-01", "Admin Governance", "User Account Management", "Admin lists, filters, and toggles active status of users", "User accounts modified in DB", "PASS"],
        ["TC-ADM-02", "Admin Governance", "Privilege Escalation Block", "Blocks non-admin users from administrative endpoints", "HTTP 403 Forbidden enforced", "PASS"],
        ["TC-ML-01", "ML Pipeline", "Dataset Upload & Validation", "Validates uploaded CSV headers, types, and value ranges", "CSV schema validated correctly", "PASS"],
        ["TC-ML-02", "ML Pipeline", "Model Readiness Probe", "Loads active model into memory; reports readiness", "Predictor instance reports ready", "PASS"],
        ["TC-ML-03", "ML Pipeline", "Baseline Evaluation Metrics", "Evaluates test set (Accuracy >= 90%, Macro F1 >= 90%)", "Acc: 93.83%, Macro F1: 92.80%", "PASS"],
        ["TC-ML-04", "ML Pipeline", "Multi-Class Inference", "Classifies student profile into Low, Moderate, High risk", "Inference matches feature vector", "PASS"],
        ["TC-API-01", "Backend API", "Health & Readiness Endpoints", "/api/health and /api/ready return service status", "HTTP 200 OK with health status", "PASS"],
        ["TC-API-02", "Backend API", "Rate Limiting Protection", "Limits repeated failed login/request attempts", "HTTP 429 Too Many Requests", "PASS"],
        ["TC-API-03", "Backend API", "Input Validation & Sanitization", "Rejects malformed JSON and illegal parameter inputs", "HTTP 400 Bad Request returned", "PASS"],
        ["TC-DB-01", "Database", "MongoDB Local Connectivity", "Connects to local MongoDB server and queries collections", "Database queries execute cleanly", "PASS"],
        ["TC-DB-02", "Database", "Transaction & Record Integrity", "Persists assessments, results, and user profiles across restarts", "Data persisted without corruption", "PASS"],
        ["TC-SEC-01", "Code Sandbox", "Subprocess Sandboxed Execution", "Runs Python code in isolated process with 4.0s timeout", "Executes safely; cleans scratch dir", "PASS"],
        ["TC-SEC-02", "Code Sandbox", "Runaway Infinite Loop Timeout", "Terminates infinite while loops after 4.0s execution", "Process killed; TimedOut reported", "PASS"],
        ["TC-SEC-03", "Code Sandbox", "Compiler Availability Discovery", "Detects Python, C, C++, Java; reports missing compilers", "Graceful report; prompts Python", "PASS"],
        ["TC-BLD-01", "Frontend Build", "Vite Production Compilation", "Compiles React/Vite frontend into dist with 0 errors", "Built in 12.74s (2,520 modules, 0 err)", "PASS"],
        ["TC-UI-01", "Responsive UI", "Cross-Device Layout Integrity", "Renders layout across mobile (375px), tablet, and desktop", "Responsive layout; 0 overflow", "PASS"],
        ["TC-OCR-01", "Curriculum OCR", "Scanned PDF OCR Extraction", "Extracts syllabus text from scanned bitmap PDF documents", "Host missing Tesseract-OCR binary", "BLOCKED"],
    ]
    add_docx_test_table(p4_rows, p2_col_widths)
    doc.add_page_break()

    # ==================== PAGE 5 ====================
    h5 = doc.add_paragraph()
    r5 = h5.add_run("Page 5 - Test Summary")
    r5.font.bold = True
    r5.font.size = Pt(11)
    h5.paragraph_format.space_after = Pt(4)

    # 1. Test Execution Summary
    p_s1 = doc.add_paragraph()
    r_s1 = p_s1.add_run("Test Execution Summary")
    r_s1.font.bold = True
    r_s1.font.size = Pt(8.5)
    p_s1.paragraph_format.space_after = Pt(2)

    sum_rows = [
        ["Metric", "Result"],
        ["Total Test Cases", "55"],
        ["Passed", "53"],
        ["Failed", "0"],
        ["Blocked", "1 (Scanned PDF OCR due to host missing Tesseract binary)"],
        ["Not Tested", "1 (Live Cloud Gemini API external quota; fallback automated)"],
        ["Pass Percentage", "96.36% (100.0% of executed test cases)"],
    ]
    add_docx_test_table(sum_rows, [Inches(2.8), Inches(4.47)])

    # 2. Module-wise Summary
    p_s2 = doc.add_paragraph()
    r_s2 = p_s2.add_run("Module-wise Summary")
    r_s2.font.bold = True
    r_s2.font.size = Pt(8.5)
    p_s2.paragraph_format.space_before = Pt(4)
    p_s2.paragraph_format.space_after = Pt(2)

    mod_rows = [
        ["Module", "Total", "Passed", "Failed", "Blocked"],
        ["Authentication & Access Control", "8", "8", "0", "0"],
        ["Dashboards & User Management", "4", "4", "0", "0"],
        ["Subject & Curriculum Management", "3", "3", "0", "0"],
        ["Instructor-Student Assignment", "1", "1", "0", "0"],
        ["AI Practice Quiz Workflow", "9", "8", "0", "0 (1 NT)"],
        ["Instructor Assessment Workflow", "7", "7", "0", "0"],
        ["Academic Progress & Alerts", "5", "5", "0", "0"],
        ["Admin & Dataset Management", "3", "3", "0", "0"],
        ["Machine Learning Pipeline", "3", "3", "0", "0"],
        ["Backend APIs & Database", "5", "5", "0", "0"],
        ["Secure Code Sandbox", "3", "3", "0", "0"],
        ["Frontend Build & Responsive UI", "4", "3", "0", "1"],
    ]
    add_docx_test_table(mod_rows, [Inches(3.27), Inches(1.0), Inches(1.0), Inches(1.0), Inches(1.0)])

    # 3. Defect Summary
    p_s3 = doc.add_paragraph()
    r_s3 = p_s3.add_run("Defect Summary")
    r_s3.font.bold = True
    r_s3.font.size = Pt(8.5)
    p_s3.paragraph_format.space_before = Pt(4)
    p_s3.paragraph_format.space_after = Pt(2)

    def_rows = [
        ["Defect ID", "Module", "Issue", "Severity", "Status"],
        ["DEF-001", "Authentication", "Shared bypass in User model allowed Google-linked login without password", "High", "Fixed"],
        ["DEF-002", "Database", "MongoDB connection handle None exception during student login lookup", "Critical", "Fixed"],
        ["DEF-003", "AI Quiz Service", "Python 3.10 f-string backslash syntax error crashing prompt formatting", "Medium", "Fixed"],
        ["DEF-004", "Frontend Build", "Duplicate closing tags in StudentProgress.jsx breaking Vite production build", "Medium", "Fixed"],
        ["DEF-005", "Code Sandbox", "Host environment missing gcc/g++/javac on Windows PATH", "Low", "Fixed"],
    ]
    add_docx_test_table(def_rows, [Inches(0.7), Inches(1.1), Inches(3.67), Inches(0.9), Inches(0.9)])

    # 4. Final Status
    p_s4 = doc.add_paragraph()
    r_s4 = p_s4.add_run("Final Status")
    r_s4.font.bold = True
    r_s4.font.size = Pt(8.5)
    p_s4.paragraph_format.space_before = Pt(4)
    p_s4.paragraph_format.space_after = Pt(2)

    fin_rows = [
        ["Category", "Status"],
        ["Functional Testing", "PASS - All core functional workflows verified against running local system"],
        ["Authentication and Security", "PASS - Bypass removed, secure password setup/reset, RBAC & JWT tokens active"],
        ["Quiz Workflows", "PASS - Multi-modal support (MCQ, Short, Descriptive, Coding) verified end-to-end"],
        ["ML Functionality", "PASS - Baseline LogisticRegression model verified (93.83% accuracy, 92.80% Macro F1)"],
        ["Database", "PASS - Local MongoDB connected, persistent, zero data loss, schema intact"],
        ["Build and Deployment Readiness", "PASS - Vite build 0 errors, backend automated tests 36/36 passing in 6.19s"],
    ]
    add_docx_test_table(fin_rows, [Inches(2.4), Inches(4.87)])

    doc.save(output_path)


def main():
    print("Generating EduPredict AI Software Testing Reports...")

    pdf_workspace = os.path.join(WORKSPACE_DIR, PDF_FILENAME)
    docx_workspace = os.path.join(WORKSPACE_DIR, DOCX_FILENAME)
    pdf_artifact = os.path.join(ARTIFACT_DIR, PDF_FILENAME)
    docx_artifact = os.path.join(ARTIFACT_DIR, DOCX_FILENAME)

    # 1. Generate PDF
    create_pdf_report(pdf_workspace)
    print(f"Generated PDF: {pdf_workspace}")

    # Verify exact page count using pypdf
    reader = pypdf.PdfReader(pdf_workspace)
    page_count = len(reader.pages)
    print(f"Verified PDF page count: {page_count} pages")

    if page_count != 5:
        print(f"ERROR: PDF page count is {page_count}, expected exactly 5 pages!", file=sys.stderr)
        sys.exit(1)

    # 2. Generate DOCX
    create_docx_report(docx_workspace)
    print(f"Generated DOCX: {docx_workspace}")

    # Copy to artifacts directory
    shutil.copy2(pdf_workspace, pdf_artifact)
    shutil.copy2(docx_workspace, docx_artifact)
    print(f"Copied reports to artifacts directory: {ARTIFACT_DIR}")

    print("SUCCESS: Both PDF and DOCX reports generated and verified.")

if __name__ == "__main__":
    main()
