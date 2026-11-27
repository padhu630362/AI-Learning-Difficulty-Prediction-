import os
import json
import shutil
from datetime import datetime
import joblib
import pandas as pd
from sklearn.model_selection import train_test_split, StratifiedKFold, GroupShuffleSplit, StratifiedGroupKFold, cross_val_score
from sklearn.pipeline import Pipeline
from sklearn.linear_model import LogisticRegression
from sklearn.tree import DecisionTreeClassifier
from sklearn.ensemble import RandomForestClassifier

from backend.ml.preprocessor import MLDataPreprocessor, REQUIRED_FEATURES, TARGET_COLUMN, NUMERIC_FEATURES, CATEGORICAL_FEATURES
from backend.ml.evaluator import evaluate_model_performance

CANDIDATE_MODELS = {
    'RandomForest': {
        'class': RandomForestClassifier,
        'params': {'n_estimators': 120, 'max_depth': 8, 'min_samples_split': 8, 'random_state': 42}
    },
    'LogisticRegression': {
        'class': LogisticRegression,
        'params': {'max_iter': 1000, 'random_state': 42}
    },
    'DecisionTree': {
        'class': DecisionTreeClassifier,
        'params': {'max_depth': 6, 'min_samples_split': 10, 'random_state': 42}
    }
}

class MLTrainingPipeline:
    def __init__(self, artifacts_dir=None):
        if artifacts_dir is None:
            self.artifacts_dir = os.path.join(os.path.dirname(__file__), '..', 'artifacts')
        else:
            self.artifacts_dir = artifacts_dir
        os.makedirs(self.artifacts_dir, exist_ok=True)
        self.preprocessor = MLDataPreprocessor()

    def run_training_pipeline(self, dataset_path, version_tag=None, activate=True):
        """
        Executes full training pipeline on given CSV dataset.
        Evaluates candidate models, selects the best performing model based on test F1-macro score,
        and saves versioned artifacts. When activate=True, updates active artifacts at root.
        When activate=False, only saves versioned artifacts for evaluation and optional activation.
        """
        if not os.path.exists(dataset_path):
            raise FileNotFoundError(f"Dataset file not found at {dataset_path}")

        df = pd.read_csv(dataset_path)
        is_valid, errors, summary = self.preprocessor.validate_schema(df, require_target=True)
        if not is_valid:
            raise ValueError(f"Dataset validation failed: {', '.join(errors)}")

        X = df[REQUIRED_FEATURES]
        y = df[TARGET_COLUMN]

        # Check for student group grouping to eliminate leakage
        has_students = 'student_id' in df.columns
        if has_students:
            groups = df['student_id']
            gss = GroupShuffleSplit(n_splits=1, test_size=0.20, random_state=42)
            train_idx, test_idx = next(gss.split(X, y, groups=groups))
            X_train_raw, X_test_raw = X.iloc[train_idx], X.iloc[test_idx]
            y_train, y_test = y.iloc[train_idx], y.iloc[test_idx]
            groups_train = groups.iloc[train_idx]
            cv = StratifiedGroupKFold(n_splits=5, shuffle=True, random_state=42)
        else:
            X_train_raw, X_test_raw, y_train, y_test = train_test_split(
                X, y, test_size=0.20, random_state=42, stratify=y
            )
            groups_train = None
            cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)

        candidate_results = {}
        best_model_name = None
        best_f1 = -1.0
        best_model_obj = None
        best_pipeline_obj = None

        for model_name, config in CANDIDATE_MODELS.items():
            estimator = config['class'](**config['params'])

            # Preprocessing encapsulated inside Pipeline for leakage-free CV
            transformer = self.preprocessor.build_transformer()
            pipeline = Pipeline([
                ('preprocessor', transformer),
                ('classifier', estimator)
            ])

            # Cross-validation strictly inside training folds
            if has_students:
                cv_scores = cross_val_score(pipeline, X_train_raw, y_train, cv=cv, groups=groups_train, scoring='f1_macro')
            else:
                cv_scores = cross_val_score(pipeline, X_train_raw, y_train, cv=cv, scoring='f1_macro')

            # Fit on full training data
            pipeline.fit(X_train_raw, y_train)

            # Extract fitted feature names
            fitted_transformer = pipeline.named_steps['preprocessor']
            cat_encoder = fitted_transformer.named_transformers_['cat'].named_steps['encoder']
            cat_names = cat_encoder.get_feature_names_out(CATEGORICAL_FEATURES).tolist()
            feature_names = NUMERIC_FEATURES + cat_names

            # Evaluate on held-out test data
            X_test_trans = fitted_transformer.transform(X_test_raw)
            eval_metrics = evaluate_model_performance(
                pipeline.named_steps['classifier'],
                X_test_trans,
                y_test,
                class_labels=self.preprocessor.target_classes,
                feature_names=feature_names
            )
            eval_metrics['cv_f1_macro_mean'] = float(round(cv_scores.mean(), 4))
            eval_metrics['cv_f1_macro_std'] = float(round(cv_scores.std(), 4))
            eval_metrics['hyperparameters'] = config['params']

            candidate_results[model_name] = eval_metrics

            if eval_metrics['f1_macro'] > best_f1:
                best_f1 = eval_metrics['f1_macro']
                best_model_name = model_name
                best_model_obj = pipeline.named_steps['classifier']
                best_pipeline_obj = pipeline

        # Set preprocessor state from winning model
        winning_transformer = best_pipeline_obj.named_steps['preprocessor']
        cat_encoder = winning_transformer.named_transformers_['cat'].named_steps['encoder']
        cat_names = cat_encoder.get_feature_names_out(CATEGORICAL_FEATURES).tolist()
        self.preprocessor.transformer = winning_transformer
        self.preprocessor.feature_names = NUMERIC_FEATURES + cat_names

        # Generate version tag if not provided
        if not version_tag:
            version_tag = f"model_v{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}"

        final_report = {
            'version_tag': version_tag,
            'trained_at': datetime.utcnow().isoformat(),
            'best_model': best_model_name,
            'dataset_summary': summary,
            'training_sample_count': len(X_train_raw),
            'test_sample_count': len(X_test_raw),
            'majority_class_baseline': float(round(y_test.value_counts().max() / len(y_test), 4)),
            'best_metrics': candidate_results[best_model_name],
            'candidate_comparison': candidate_results,
            'feature_names': self.preprocessor.feature_names
        }

        # 1. Save versioned artifacts (for rollback & history)
        version_dir = os.path.join(self.artifacts_dir, 'versions', version_tag)
        os.makedirs(version_dir, exist_ok=True)
        joblib.dump(best_model_obj, os.path.join(version_dir, 'model.joblib'))
        joblib.dump(best_pipeline_obj, os.path.join(version_dir, 'pipeline.joblib'))
        self.preprocessor.save(os.path.join(version_dir, 'preprocessor.joblib'))
        with open(os.path.join(version_dir, 'evaluation_report.json'), 'w') as f:
            json.dump(final_report, f, indent=2)

        # 2. Update active artifacts at root only if activate=True
        if activate:
            model_artifact_path = os.path.join(self.artifacts_dir, 'model.joblib')
            preprocessor_artifact_path = os.path.join(self.artifacts_dir, 'preprocessor.joblib')
            report_path = os.path.join(self.artifacts_dir, 'evaluation_report.json')

            joblib.dump(best_model_obj, model_artifact_path)
            self.preprocessor.save(preprocessor_artifact_path)
            with open(report_path, 'w') as f:
                json.dump(final_report, f, indent=2)

        return final_report

if __name__ == '__main__':
    backend_dir = os.path.dirname(os.path.dirname(__file__))
    dataset_file = os.path.join(backend_dir, 'data', 'learning_difficulty_dataset.csv')
    if not os.path.exists(dataset_file):
        from backend.ml.dataset_generator import generate_educational_dataset
        generate_educational_dataset(3000, 42, dataset_file)
    
    pipeline = MLTrainingPipeline()
    report = pipeline.run_training_pipeline(dataset_file, version_tag='v1.0.0-initial')
    print("Training finished! Best model:", report['best_model'])
    print("F1-macro:", report['best_metrics']['f1_macro'])
    print("Accuracy:", report['best_metrics']['accuracy'])
