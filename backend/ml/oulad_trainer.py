"""
OULAD Model Trainer for EduPredict AI.

Trains candidate Machine Learning models on the genuine Open University
Learning Analytics Dataset (OULAD) for early academic risk prediction (Cutoff Day 60).

Models Evaluated:
1. Logistic Regression (Baseline with balanced class weights)
2. Decision Tree Classifier (Interpretable baseline)
3. Random Forest Classifier (Non-linear ensemble)

Validation Protocol:
- Group-aware validation on 'id_student' ensures zero student leakage between folds.
- 5-Fold GroupKFold cross-validation + 20% GroupShuffleSplit held-out test evaluation.
- Metrics: Accuracy, Precision, Recall, Macro F1, Weighted F1, Confusion Matrix.
- Evaluation level: Enrollment-level (32,593 enrollments) grouped by individual student.

Artifact Storage:
- Saved to isolated version directory: backend/artifacts/versions/oulad_candidate_v1/
- Active production model ('v1.0.0-production-baseline') remains 100% UNCHANGED.
"""

import os
import json
import logging
import joblib
import numpy as np
import pandas as pd
from typing import Dict, Any, Tuple

from sklearn.model_selection import GroupShuffleSplit, GroupKFold, cross_validate
from sklearn.compose import ColumnTransformer
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler, OneHotEncoder
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.tree import DecisionTreeClassifier
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import classification_report, confusion_matrix, accuracy_score, f1_score, precision_score, recall_score

logger = logging.getLogger(__name__)

VERSION_TAG = 'oulad_candidate_v1'

NUMERIC_FEATURES = [
    'num_of_prev_attempts',
    'studied_credits',
    'date_registration',
    'early_assessments_count',
    'early_avg_score',
    'early_weighted_score',
    'early_submission_lag',
    'pre_course_clicks',
    'early_vle_clicks',
    'latest_interaction_day',
    'early_active_days',
    'has_submitted_early',
    'has_vle_interaction'
]

CATEGORICAL_FEATURES = [
    'code_module',
    'gender',
    'region',
    'highest_education',
    'imd_band',
    'age_band',
    'disability'
]

TARGET_COLUMN = 'academic_risk'
TARGET_CLASSES = ['Low', 'Moderate', 'High']


class OULADModelTrainer:
    def __init__(self, data_path: str = None, output_dir: str = None):
        base_dir = os.path.dirname(__file__)
        if data_path is None:
            self.data_path = os.path.join(base_dir, '..', 'data', 'oulad_processed_dataset.csv')
        else:
            self.data_path = data_path

        if output_dir is None:
            self.output_dir = os.path.join(base_dir, '..', 'artifacts', 'versions', VERSION_TAG)
        else:
            self.output_dir = output_dir

        self.df = None
        self.preprocessor = None
        self.models = {}
        self.results = {}

    def load_data(self) -> pd.DataFrame:
        if not os.path.exists(self.data_path):
            from backend.ml.oulad_dataset_preparer import OULADDatasetPreparer
            logger.info("Processed dataset not found. Generating from raw OULAD files...")
            preparer = OULADDatasetPreparer()
            self.df = preparer.extract_features(cutoff_day=60)
            preparer.save_processed_dataset(self.df, self.data_path)
        else:
            self.df = pd.read_csv(self.data_path)
        return self.df

    def build_preprocessor(self) -> ColumnTransformer:
        """Constructs scikit-learn preprocessing pipeline for tabular features."""
        num_transformer = Pipeline([
            ('imputer', SimpleImputer(strategy='median')),
            ('scaler', StandardScaler())
        ])

        cat_transformer = Pipeline([
            ('imputer', SimpleImputer(strategy='constant', fill_value='Missing')),
            ('onehot', OneHotEncoder(handle_unknown='ignore', sparse_output=False))
        ])

        self.preprocessor = ColumnTransformer(
            transformers=[
                ('num', num_transformer, NUMERIC_FEATURES),
                ('cat', cat_transformer, CATEGORICAL_FEATURES)
            ]
        )
        return self.preprocessor

    def train_and_evaluate(self) -> Dict[str, Any]:
        """
        Runs GroupKFold cross-validation and held-out test evaluation
        across Logistic Regression, Decision Tree, and Random Forest.
        """
        if self.df is None:
            self.load_data()

        X = self.df[NUMERIC_FEATURES + CATEGORICAL_FEATURES]
        y = self.df[TARGET_COLUMN]
        groups = self.df['id_student']

        # 1. Held-out Group-aware Split (80% train, 20% test, grouped by student)
        gss = GroupShuffleSplit(n_splits=1, test_size=0.2, random_state=42)
        train_idx, test_idx = next(gss.split(X, y, groups=groups))

        X_train, X_test = X.iloc[train_idx], X.iloc[test_idx]
        y_train, y_test = y.iloc[train_idx], y.iloc[test_idx]
        groups_train = groups.iloc[train_idx]

        train_students = set(groups.iloc[train_idx])
        test_students = set(groups.iloc[test_idx])
        student_leakage_count = len(train_students.intersection(test_students))
        assert student_leakage_count == 0, f"Student leakage detected! {student_leakage_count} overlapping students."

        # Model Definitions
        candidate_specs = {
            'LogisticRegression': LogisticRegression(
                max_iter=1000,
                random_state=42,
                class_weight='balanced'
            ),
            'DecisionTree': DecisionTreeClassifier(
                max_depth=8,
                random_state=42,
                class_weight='balanced'
            ),
            'RandomForest': RandomForestClassifier(
                n_estimators=100,
                max_depth=12,
                random_state=42,
                class_weight='balanced',
                n_jobs=-1
            )
        }

        eval_summary = {
            'version_tag': VERSION_TAG,
            'dataset': 'Open University Learning Analytics Dataset (OULAD)',
            'evaluation_level': 'Enrollment-level (grouped by unique student)',
            'total_enrollments': int(len(self.df)),
            'train_enrollments': int(len(X_train)),
            'test_enrollments': int(len(X_test)),
            'train_students': len(train_students),
            'test_students': len(test_students),
            'student_overlap': student_leakage_count,
            'class_distribution': {
                'overall': {k: int(v) for k, v in y.value_counts().items()},
                'test': {k: int(v) for k, v in y_test.value_counts().items()}
            },
            'models': {}
        }

        # 2. Cross-Validation and Held-out Evaluation per model
        gkf = GroupKFold(n_splits=5)
        fitted_pipelines = {}

        for name, clf in candidate_specs.items():
            logger.info(f"Evaluating {name}...")
            preproc = self.build_preprocessor()
            pipe = Pipeline([
                ('prep', preproc),
                ('clf', clf)
            ])

            # 5-Fold GroupKFold Cross Validation on Train Split
            cv_results = cross_validate(
                pipe,
                X_train,
                y_train,
                groups=groups_train,
                cv=gkf,
                scoring=['accuracy', 'f1_macro'],
                n_jobs=-1
            )
            cv_acc_mean = float(np.mean(cv_results['test_accuracy']))
            cv_acc_std = float(np.std(cv_results['test_accuracy']))
            cv_f1_mean = float(np.mean(cv_results['test_f1_macro']))
            cv_f1_std = float(np.std(cv_results['test_f1_macro']))

            # Fit on full training split
            pipe.fit(X_train, y_train)
            fitted_pipelines[name] = pipe

            # Held-out Test Evaluation
            y_pred = pipe.predict(X_test)
            test_acc = float(accuracy_score(y_test, y_pred))
            test_f1_macro = float(f1_score(y_test, y_pred, average='macro'))
            test_f1_weighted = float(f1_score(y_test, y_pred, average='weighted'))
            test_prec_macro = float(precision_score(y_test, y_pred, average='macro'))
            test_rec_macro = float(recall_score(y_test, y_pred, average='macro'))

            cm = confusion_matrix(y_test, y_pred, labels=TARGET_CLASSES)
            report_dict = classification_report(y_test, y_pred, labels=TARGET_CLASSES, output_dict=True)

            eval_summary['models'][name] = {
                'cv_5fold': {
                    'accuracy_mean': round(cv_acc_mean, 4),
                    'accuracy_std': round(cv_acc_std, 4),
                    'f1_macro_mean': round(cv_f1_mean, 4),
                    'f1_macro_std': round(cv_f1_std, 4)
                },
                'held_out_test': {
                    'accuracy': round(test_acc, 4),
                    'macro_f1': round(test_f1_macro, 4),
                    'weighted_f1': round(test_f1_weighted, 4),
                    'macro_precision': round(test_prec_macro, 4),
                    'macro_recall': round(test_rec_macro, 4),
                    'confusion_matrix': {
                        'labels': TARGET_CLASSES,
                        'matrix': cm.tolist()
                    },
                    'per_class_metrics': {
                        cls: {
                            'precision': round(report_dict[cls]['precision'], 4),
                            'recall': round(report_dict[cls]['recall'], 4),
                            'f1': round(report_dict[cls]['f1-score'], 4),
                            'support': int(report_dict[cls]['support'])
                        } for cls in TARGET_CLASSES
                    }
                }
            }

        self.results = eval_summary
        self.fitted_pipelines = fitted_pipelines
        return eval_summary

    def save_artifacts(self) -> str:
        """
        Persists candidate model artifacts to isolated version directory:
        backend/artifacts/versions/oulad_candidate_v1/
        """
        os.makedirs(self.output_dir, exist_ok=True)

        # Select best candidate model (Random Forest)
        best_model_name = 'RandomForest'
        best_pipe = self.fitted_pipelines[best_model_name]

        # Extract transformer and estimator
        preprocessor = best_pipe.named_steps['prep']
        model = best_pipe.named_steps['clf']

        joblib.dump(best_pipe, os.path.join(self.output_dir, 'pipeline.joblib'))
        joblib.dump(model, os.path.join(self.output_dir, 'model.joblib'))
        joblib.dump(preprocessor, os.path.join(self.output_dir, 'preprocessor.joblib'))

        # Also save baseline Logistic Regression for comparative inspection
        baseline_pipe = self.fitted_pipelines['LogisticRegression']
        joblib.dump(baseline_pipe.named_steps['clf'], os.path.join(self.output_dir, 'baseline_lr_model.joblib'))

        # Save comprehensive evaluation report
        report_path = os.path.join(self.output_dir, 'evaluation_report.json')
        with open(report_path, 'w') as f:
            json.dump(self.results, f, indent=2)

        # Save metadata
        metadata = {
            'version_tag': VERSION_TAG,
            'dataset_source': 'Open University Learning Analytics Dataset (OULAD)',
            'created_at': pd.Timestamp.utcnow().isoformat(),
            'best_candidate_architecture': best_model_name,
            'baseline_architecture': 'LogisticRegression',
            'temporal_cutoff_day': 60,
            'target_definition': '3-Class Derived Academic Risk (Low, Moderate, High)',
            'leakage_safe': True,
            'group_aware_split_column': 'id_student',
            'production_active': False,
            'notice': 'Candidate model ONLY. Active production baseline v1.0.0-production-baseline is untouched.'
        }
        with open(os.path.join(self.output_dir, 'metadata.json'), 'w') as f:
            json.dump(metadata, f, indent=2)

        logger.info(f"Saved candidate model artifacts to {self.output_dir}")
        return self.output_dir


if __name__ == '__main__':
    trainer = OULADModelTrainer()
    print("Training and evaluating OULAD candidate models...")
    summary = trainer.train_and_evaluate()
    print(json.dumps(summary, indent=2))
    saved_dir = trainer.save_artifacts()
    print(f"\nArtifacts securely saved to: {saved_dir}")

