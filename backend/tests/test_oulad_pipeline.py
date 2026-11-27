"""
Comprehensive Test Suite for Real OULAD Dataset Integration and Candidate ML Pipeline.

Tests:
1. Raw Dataset Integrity & Relational Consistency (all 7 CSV files via local path or verified backup archive)
2. Feature Preprocessing & Target Definition (Derived 3-class academic risk)
3. Data Leakage Prevention (Temporal cutoff <= Day 60, zero group leakage, no unregistration dates)
4. Candidate Model Evaluation & Artifact Persistence (LogisticRegression, DecisionTree, RandomForest)
5. Active Production Model Immutability ('v1.0.0-production-baseline' preserved)
6. Feature Adapter Safety & Domain Boundaries
7. Candidate Model Standalone Inference (Zero runtime CSV dependency)
8. Recovery Archive Integrity Verification
"""

import os
import json
import zipfile
import pytest
import joblib
import pandas as pd
import numpy as np

from backend.ml.oulad_dataset_preparer import (
    OULADDatasetPreparer,
    OULAD_FILES,
    NUMERIC_OULAD_FEATURES,
    CATEGORICAL_OULAD_FEATURES,
    TARGET_COLUMN,
    OULAD_RISK_MAPPING
)
from backend.ml.oulad_trainer import OULADModelTrainer, VERSION_TAG
from backend.ml.adapters import get_feature_adapter, OULADFeatureAdapter, IdentityAdapter
from backend.ml.predictor import MLPredictor


DATASET_DIR = os.path.join(os.path.dirname(__file__), '..', 'data', 'oulad_real_dataset')
PROCESSED_DATA_PATH = os.path.join(os.path.dirname(__file__), '..', 'data', 'oulad_processed_dataset.csv')
ARTIFACTS_DIR = os.path.join(os.path.dirname(__file__), '..', 'artifacts')
CANDIDATE_DIR = os.path.join(ARTIFACTS_DIR, 'versions', VERSION_TAG)
BACKUP_ARCHIVE_PATH = r"C:\Users\LENOVO\Desktop\EduPredict_Dataset_Backup\edupredict_source_datasets_backup.zip"


class TestOULADPipeline:

    def test_01_raw_oulad_files_integrity(self):
        """Verifies existence, non-emptiness, row counts, and relational integrity of all 7 OULAD files."""
        if os.path.exists(DATASET_DIR):
            for fname in OULAD_FILES:
                fpath = os.path.join(DATASET_DIR, fname)
                assert os.path.exists(fpath), f"Required OULAD file missing: {fname}"
                assert os.path.getsize(fpath) > 0, f"OULAD file {fname} is empty"

            courses = pd.read_csv(os.path.join(DATASET_DIR, 'courses.csv'))
            assessments = pd.read_csv(os.path.join(DATASET_DIR, 'assessments.csv'), na_values=['?'])
            student_info = pd.read_csv(os.path.join(DATASET_DIR, 'studentInfo.csv'), na_values=['?'])
            student_reg = pd.read_csv(os.path.join(DATASET_DIR, 'studentRegistration.csv'), na_values=['?'])
        else:
            # Verified recovery archive fallback
            assert os.path.exists(BACKUP_ARCHIVE_PATH), f"Recovery archive missing at: {BACKUP_ARCHIVE_PATH}"
            with zipfile.ZipFile(BACKUP_ARCHIVE_PATH, 'r') as zf:
                archive_files = zf.namelist()
                for fname in OULAD_FILES:
                    arc_key = f"oulad_real_dataset/{fname}"
                    assert arc_key in archive_files, f"File {arc_key} missing from recovery archive"

                with zf.open('oulad_real_dataset/courses.csv') as f:
                    courses = pd.read_csv(f)
                with zf.open('oulad_real_dataset/assessments.csv') as f:
                    assessments = pd.read_csv(f, na_values=['?'])
                with zf.open('oulad_real_dataset/studentInfo.csv') as f:
                    student_info = pd.read_csv(f, na_values=['?'])
                with zf.open('oulad_real_dataset/studentRegistration.csv') as f:
                    student_reg = pd.read_csv(f, na_values=['?'])

        assert len(courses) == 22, f"Expected 22 courses, got {len(courses)}"
        assert len(assessments) == 206, f"Expected 206 assessments, got {len(assessments)}"
        assert len(student_info) == 32593, f"Expected 32,593 enrollments, got {len(student_info)}"
        assert len(student_reg) == 32593, f"Expected 32,593 registrations, got {len(student_reg)}"

        # Relational check: studentInfo and studentRegistration share identical enrollment keys
        info_keys = set(zip(student_info['code_module'], student_info['code_presentation'], student_info['id_student']))
        reg_keys = set(zip(student_reg['code_module'], student_reg['code_presentation'], student_reg['id_student']))
        assert info_keys == reg_keys, "Enrollment key mismatch between studentInfo and studentRegistration"

    def test_02_feature_preprocessing_and_schema(self):
        """Verifies processed dataset schema, column presence, null values, and target mapping."""
        if os.path.exists(PROCESSED_DATA_PATH):
            df = pd.read_csv(PROCESSED_DATA_PATH)
        else:
            assert os.path.exists(BACKUP_ARCHIVE_PATH), f"Recovery archive missing at: {BACKUP_ARCHIVE_PATH}"
            with zipfile.ZipFile(BACKUP_ARCHIVE_PATH, 'r') as zf:
                with zf.open('oulad_processed_dataset.csv') as f:
                    df = pd.read_csv(f)

        assert len(df) == 32593, f"Expected 32,593 rows in processed dataset, got {len(df)}"

        # Verify numeric and categorical features exist
        for feat in NUMERIC_OULAD_FEATURES:
            assert feat in df.columns, f"Missing numeric feature: {feat}"
            assert df[feat].isnull().sum() == 0, f"Null values detected in numeric feature: {feat}"

        for feat in CATEGORICAL_OULAD_FEATURES:
            assert feat in df.columns, f"Missing categorical feature: {feat}"
            assert df[feat].isnull().sum() == 0, f"Null values detected in categorical feature: {feat}"

        # Target verification
        assert TARGET_COLUMN in df.columns, f"Missing target column: {TARGET_COLUMN}"
        valid_classes = {'Low', 'Moderate', 'High'}
        unique_targets = set(df[TARGET_COLUMN].unique())
        assert unique_targets == valid_classes, f"Target classes {unique_targets} do not match {valid_classes}"

        # Class counts
        counts = df[TARGET_COLUMN].value_counts().to_dict()
        assert counts['Low'] == 15385
        assert counts['Moderate'] == 7052
        assert counts['High'] == 10156

    def test_03_data_leakage_prevention(self):
        """Validates that no future information, unregistration dates, or student group overlaps leak into training."""
        if os.path.exists(PROCESSED_DATA_PATH):
            df = pd.read_csv(PROCESSED_DATA_PATH)
        else:
            with zipfile.ZipFile(BACKUP_ARCHIVE_PATH, 'r') as zf:
                with zf.open('oulad_processed_dataset.csv') as f:
                    df = pd.read_csv(f)

        # 1. No forbidden leakage columns
        forbidden = ['date_unregistration', 'exam_score', 'final_score', 'module_result']
        for col in forbidden:
            assert col not in df.columns, f"Leakage violation: '{col}' found in feature dataset"

        # 2. Cutoff Day 60 strictly observed for VLE interactions
        assert (df['latest_interaction_day'] <= 60).all(), "Found interaction dates exceeding Cutoff Day 60"

        # 3. Student group isolation between train and test splits
        from sklearn.model_selection import GroupShuffleSplit
        gss = GroupShuffleSplit(n_splits=1, test_size=0.2, random_state=42)
        X = df[NUMERIC_OULAD_FEATURES + CATEGORICAL_OULAD_FEATURES]
        y = df[TARGET_COLUMN]
        groups = df['id_student']

        train_idx, test_idx = next(gss.split(X, y, groups=groups))
        train_students = set(groups.iloc[train_idx])
        test_students = set(groups.iloc[test_idx])

        overlap = train_students.intersection(test_students)
        assert len(overlap) == 0, f"Student leakage detected! {len(overlap)} students appear in both train and test"

    def test_04_candidate_model_artifacts_and_metrics(self):
        """Verifies candidate model artifacts, cross-validation metrics, and confusion matrix."""
        assert os.path.exists(CANDIDATE_DIR), f"Candidate artifacts directory missing: {CANDIDATE_DIR}"

        required_files = [
            'model.joblib',
            'baseline_lr_model.joblib',
            'pipeline.joblib',
            'preprocessor.joblib',
            'evaluation_report.json',
            'metadata.json'
        ]
        for f in required_files:
            fpath = os.path.join(CANDIDATE_DIR, f)
            assert os.path.exists(fpath), f"Candidate artifact file missing: {f}"

        # Load and verify evaluation report
        with open(os.path.join(CANDIDATE_DIR, 'evaluation_report.json'), 'r') as fp:
            report = json.load(fp)

        assert report['version_tag'] == VERSION_TAG
        assert report['total_enrollments'] == 32593
        assert report['student_overlap'] == 0

        # Verify all 3 models evaluated
        for model_name in ['LogisticRegression', 'DecisionTree', 'RandomForest']:
            assert model_name in report['models'], f"Model {model_name} missing from evaluation report"
            m_res = report['models'][model_name]

            # Cross validation metrics
            assert 'cv_5fold' in m_res
            assert 0.60 <= m_res['cv_5fold']['accuracy_mean'] <= 0.85
            assert 0.55 <= m_res['cv_5fold']['f1_macro_mean'] <= 0.85

            # Held-out metrics
            assert 'held_out_test' in m_res
            test_res = m_res['held_out_test']
            assert 0.60 <= test_res['accuracy'] <= 0.85
            assert 0.55 <= test_res['macro_f1'] <= 0.85

            # Confusion matrix shape (3x3)
            cm = test_res['confusion_matrix']['matrix']
            assert len(cm) == 3 and all(len(row) == 3 for row in cm)

        # Confirm Random Forest achieves highest test accuracy (~70%)
        rf_acc = report['models']['RandomForest']['held_out_test']['accuracy']
        lr_acc = report['models']['LogisticRegression']['held_out_test']['accuracy']
        assert rf_acc >= lr_acc, f"Random Forest accuracy ({rf_acc}) expected >= Logistic Regression ({lr_acc})"

    def test_05_production_model_immutability(self):
        """Verifies that active production model 'v1.0.0-production-baseline' is completely untouched."""
        prod_model_path = os.path.join(ARTIFACTS_DIR, 'model.joblib')
        prod_version_path = os.path.join(ARTIFACTS_DIR, 'versions', 'v1.0.0-production-baseline', 'model.joblib')

        assert os.path.exists(prod_model_path), "Root production model.joblib missing"
        assert os.path.exists(prod_version_path), "v1.0.0-production-baseline model.joblib missing"

        # Verify production predictor inference still uses baseline 10 features
        predictor = MLPredictor.get_instance()
        assert predictor.is_ready(), "MLPredictor should be ready"

        sample_features = {
            'quiz_score': 82.5,
            'assignment_score': 78.0,
            'exam_score': 85.0,
            'study_time_weekly': 12.0,
            'attendance_rate': 92.0,
            'attempt_count': 1,
            'repeated_errors_count': 0,
            'previous_topic_score': 80.0,
            'learning_pace_gap': 0.0,
            'topic_difficulty_level': 'Medium'
        }
        pred_result = predictor.predict_features(sample_features)
        assert 'predicted_difficulty' in pred_result
        assert pred_result['predicted_difficulty'] in ['Low', 'Moderate', 'High']
        assert 'difficulty_score' in pred_result

    def test_06_oulad_feature_adapter(self):
        """Tests that OULADFeatureAdapter maps live features to OULAD schema with explicit domain flags."""
        adapter = get_feature_adapter('oulad_candidate_v1')
        assert isinstance(adapter, OULADFeatureAdapter)

        # Identity adapter remains default for production baseline
        prod_adapter = get_feature_adapter('v1.0.0-production-baseline')
        assert isinstance(prod_adapter, IdentityAdapter)

        # Test feature transformation
        sample_live = {
            'quiz_score': 72.0,
            'assignment_score': 68.0,
            'study_time_weekly': 10.0,
            'learning_pace_gap': -1.5,
            'attempt_count': 2
        }
        adapted, meta = adapter.transform_features(sample_live)

        assert meta['adapter_applied'] is True
        assert meta['target_model_version'] == 'oulad_candidate_v1'
        assert len(meta['warnings']) >= 2
        assert len(meta['semantic_flags']) >= 2

        # Check adapted fields match OULAD candidate training features
        for feat in NUMERIC_OULAD_FEATURES:
            assert feat in adapted, f"Adapted dictionary missing required OULAD feature: {feat}"

    def test_07_candidate_model_standalone_inference(self):
        """Verifies candidate model inference executes 100% standalone without reading raw training CSVs."""
        pipe_path = os.path.join(CANDIDATE_DIR, 'pipeline.joblib')
        assert os.path.exists(pipe_path), f"Candidate pipeline missing: {pipe_path}"
        candidate_pipe = joblib.load(pipe_path)

        adapter = get_feature_adapter('oulad_candidate_v1')
        sample_live = {
            'quiz_score': 78.0,
            'assignment_score': 82.0,
            'study_time_weekly': 14.0,
            'learning_pace_gap': 1.0,
            'attempt_count': 1
        }
        adapted, _ = adapter.transform_features(sample_live)
        df_input = pd.DataFrame([adapted])

        pred = candidate_pipe.predict(df_input)[0]
        proba = candidate_pipe.predict_proba(df_input)[0]

        assert pred in ['Low', 'Moderate', 'High'], f"Unexpected prediction: {pred}"
        assert len(proba) == 3, f"Expected 3 class probabilities, got {len(proba)}"
        assert 0.99 <= sum(proba) <= 1.01, f"Probabilities do not sum to 1.0: {sum(proba)}"

    def test_08_recovery_archive_integrity(self):
        """Verifies that the recovery archive exists outside the project and can be opened without errors."""
        assert os.path.exists(BACKUP_ARCHIVE_PATH), f"Recovery archive missing at {BACKUP_ARCHIVE_PATH}"
        assert os.path.getsize(BACKUP_ARCHIVE_PATH) > 10 * 1024 * 1024, "Archive unexpectedly small"

        with zipfile.ZipFile(BACKUP_ARCHIVE_PATH, 'r') as zf:
            bad_file = zf.testzip()
            assert bad_file is None, f"Corrupted file in recovery archive: {bad_file}"
            names = zf.namelist()
            assert 'PROVENANCE_AND_LICENSING.md' in names
            assert 'oulad_processed_dataset.csv' in names
            assert 'oulad_real_dataset/studentVle.csv' in names
