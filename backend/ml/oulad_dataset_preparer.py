"""
OULAD Dataset Preparer for EduPredict AI.

Inspects raw Open University Learning Analytics Dataset (OULAD) files,
validates relational integrity, and constructs a leakage-safe, group-aware
enrollment-level feature matrix for early academic risk prediction.

Safety & Rigor Rules:
- Original CSV files are strictly read-only and never modified.
- Strict temporal cutoff (e.g. Day 60) prevents future assessment/VLE leakage.
- Target is derived academic risk (Low, Moderate, High), NOT topic difficulty.
- date_unregistration is excluded from features to prevent target leakage.
- Student group IDs are preserved for GroupKFold / GroupShuffleSplit.
"""

import os
import time
import json
import logging
import pandas as pd
import numpy as np
from typing import Dict, Any, Tuple, Optional

logger = logging.getLogger(__name__)

# Canonical 3-class academic risk mapping
OULAD_RISK_MAPPING = {
    'Distinction': 'Low',
    'Pass': 'Low',
    'Fail': 'Moderate',
    'Withdrawn': 'High'
}

OULAD_FILES = [
    'courses.csv',
    'assessments.csv',
    'vle.csv',
    'studentRegistration.csv',
    'studentInfo.csv',
    'studentAssessment.csv',
    'studentVle.csv'
]

NUMERIC_OULAD_FEATURES = [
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

CATEGORICAL_OULAD_FEATURES = [
    'code_module',
    'gender',
    'region',
    'highest_education',
    'imd_band',
    'age_band',
    'disability'
]

METADATA_COLUMNS = [
    'id_student',
    'code_presentation',
    'final_result'
]

TARGET_COLUMN = 'academic_risk'

class OULADDatasetPreparer:
    def __init__(self, data_dir: Optional[str] = None):
        if data_dir is None:
            primary_path = os.path.join(os.path.dirname(__file__), '..', 'data', 'oulad_real_dataset')
            fallback_path = os.path.join(os.path.dirname(__file__), '..', 'data', 'open+university+learning+analytics+dataset')
            self.data_dir = primary_path if os.path.exists(primary_path) else fallback_path
        else:
            self.data_dir = data_dir

    def inspect_dataset(self) -> Dict[str, Any]:
        """
        Thoroughly inspects all 7 OULAD CSV files, checking counts, dtypes,
        null values (including '?' sentinel), duplicates, and relational keys.
        """
        report = {
            'timestamp': time.strftime('%Y-%m-%d %H:%M:%S'),
            'data_dir': self.data_dir,
            'files': {}
        }

        # 1. Individual file stats
        for fname in OULAD_FILES:
            fpath = os.path.join(self.data_dir, fname)
            if not os.path.exists(fpath):
                raise FileNotFoundError(f"Required OULAD file missing: {fpath}")

            file_size_bytes = os.path.getsize(fpath)
            
            if fname == 'studentVle.csv':
                # Large file (10.65M rows): stream in chunks for speed and memory safety
                row_count = 0
                cols = []
                dtypes = {}
                chunk_dups = 0
                missing_counts = {}
                for chunk in pd.read_csv(fpath, chunksize=2000000, na_values=['?']):
                    if not cols:
                        cols = list(chunk.columns)
                        dtypes = {c: str(t) for c, t in chunk.dtypes.items()}
                        for c in cols:
                            missing_counts[c] = 0
                    row_count += len(chunk)
                    chunk_dups += chunk.duplicated().sum()
                    for c in cols:
                        missing_counts[c] += int(chunk[c].isnull().sum())
                
                report['files'][fname] = {
                    'rows': row_count,
                    'cols': len(cols),
                    'columns': cols,
                    'dtypes': dtypes,
                    'size_mb': round(file_size_bytes / (1024 * 1024), 2),
                    'missing_counts': missing_counts,
                    'duplicate_rows': int(chunk_dups)
                }
            else:
                df = pd.read_csv(fpath, na_values=['?'])
                report['files'][fname] = {
                    'rows': len(df),
                    'cols': len(df.columns),
                    'columns': list(df.columns),
                    'dtypes': {c: str(t) for c, t in df.dtypes.items()},
                    'size_mb': round(file_size_bytes / (1024 * 1024), 2),
                    'missing_counts': {c: int(df[c].isnull().sum()) for c in df.columns},
                    'duplicate_rows': int(df.duplicated().sum())
                }

        # 2. Relational integrity verification
        courses = pd.read_csv(os.path.join(self.data_dir, 'courses.csv'))
        assessments = pd.read_csv(os.path.join(self.data_dir, 'assessments.csv'), na_values=['?'])
        student_info = pd.read_csv(os.path.join(self.data_dir, 'studentInfo.csv'), na_values=['?'])
        student_reg = pd.read_csv(os.path.join(self.data_dir, 'studentRegistration.csv'), na_values=['?'])
        student_assess = pd.read_csv(os.path.join(self.data_dir, 'studentAssessment.csv'), na_values=['?'])
        vle = pd.read_csv(os.path.join(self.data_dir, 'vle.csv'), na_values=['?'])

        info_keys = set(zip(student_info['code_module'], student_info['code_presentation'], student_info['id_student']))
        reg_keys = set(zip(student_reg['code_module'], student_reg['code_presentation'], student_reg['id_student']))
        
        report['relationships'] = {
            'student_info_vs_registration_key_parity': info_keys == reg_keys,
            'unique_students': student_info['id_student'].nunique(),
            'total_enrollments': len(student_info),
            'unique_modules': list(courses['code_module'].unique()),
            'unique_presentations': list(courses['code_presentation'].unique()),
            'assessments_in_courses': set(zip(assessments['code_module'], assessments['code_presentation'])).issubset(set(zip(courses['code_module'], courses['code_presentation']))),
            'assessment_submissions_in_catalog': set(student_assess['id_assessment']).issubset(set(assessments['id_assessment'])),
            'vle_sites_in_courses': set(zip(vle['code_module'], vle['code_presentation'])).issubset(set(zip(courses['code_module'], courses['code_presentation'])))
        }

        # 3. Target distribution
        report['target_distribution'] = {
            'raw_final_result': {k: int(v) for k, v in student_info['final_result'].value_counts().to_dict().items()},
            'derived_academic_risk': {
                'Low': int((student_info['final_result'].isin(['Pass', 'Distinction'])).sum()),
                'Moderate': int((student_info['final_result'] == 'Fail').sum()),
                'High': int((student_info['final_result'] == 'Withdrawn').sum())
            }
        }

        return report

    def extract_features(self, cutoff_day: int = 60) -> pd.DataFrame:
        """
        Extracts genuine academic performance, assessment, engagement, and
        demographic features up to a strict temporal cutoff_day (default: Day 60).
        Guarantees zero data leakage and returns the complete enrollment DataFrame.
        """
        logger.info(f"Extracting OULAD features with temporal cutoff Day <= {cutoff_day}...")
        
        # Load demographic and registration base
        info_path = os.path.join(self.data_dir, 'studentInfo.csv')
        reg_path = os.path.join(self.data_dir, 'studentRegistration.csv')
        assess_path = os.path.join(self.data_dir, 'assessments.csv')
        s_assess_path = os.path.join(self.data_dir, 'studentAssessment.csv')
        vle_path = os.path.join(self.data_dir, 'studentVle.csv')

        info = pd.read_csv(info_path, na_values=['?'])
        reg = pd.read_csv(reg_path, na_values=['?'])
        assess = pd.read_csv(assess_path, na_values=['?'])
        s_assess = pd.read_csv(s_assess_path, na_values=['?'])

        # Base enrollments (32,593 rows)
        base = info.merge(
            reg[['code_module', 'code_presentation', 'id_student', 'date_registration']],
            on=['code_module', 'code_presentation', 'id_student'],
            how='left'
        )

        # 1. Early Assessment Performance (cutoff <= cutoff_day)
        s_ass_merged = s_assess.merge(
            assess[['id_assessment', 'code_module', 'code_presentation', 'date', 'weight', 'assessment_type']],
            on='id_assessment',
            how='left'
        )
        # Filter for genuine submissions made ON OR BEFORE cutoff_day
        early_ass = s_ass_merged[s_ass_merged['date_submitted'] <= cutoff_day].copy()
        early_ass['score'] = early_ass['score'].fillna(0.0)
        early_ass['lag'] = early_ass['date_submitted'] - early_ass['date']
        early_ass['weighted_score'] = (early_ass['score'] * early_ass['weight']) / 100.0

        ass_agg = early_ass.groupby(
            ['code_module', 'code_presentation', 'id_student'],
            observed=True
        ).agg(
            early_assessments_count=('score', 'count'),
            early_avg_score=('score', 'mean'),
            early_weighted_score=('weighted_score', 'sum'),
            early_submission_lag=('lag', 'mean')
        ).reset_index()

        # 2. Early VLE Engagement (cutoff <= cutoff_day)
        # Stream studentVle.csv (10.65M rows) with memory-efficient dtypes
        vle_usecols = ['code_module', 'code_presentation', 'id_student', 'date', 'sum_click']
        vle_dtypes = {
            'code_module': 'category',
            'code_presentation': 'category',
            'id_student': 'int32',
            'date': 'int16',
            'sum_click': 'int16'
        }

        vle_chunks = []
        for chunk in pd.read_csv(vle_path, usecols=vle_usecols, dtype=vle_dtypes, chunksize=2000000):
            filtered = chunk[chunk['date'] <= cutoff_day].copy()
            if len(filtered) > 0:
                filtered['pre_course_clicks'] = filtered['sum_click'].where(filtered['date'] < 0, 0)
                filtered['early_clicks'] = filtered['sum_click'].where(filtered['date'] >= 0, 0)
                agg = filtered.groupby(['code_module', 'code_presentation', 'id_student'], observed=True).agg(
                    sum_pre_course=('pre_course_clicks', 'sum'),
                    sum_early=('early_clicks', 'sum'),
                    max_date=('date', 'max'),
                    count_days=('date', 'nunique')
                ).reset_index()
                vle_chunks.append(agg)

        df_vle_all = pd.concat(vle_chunks, ignore_index=True)
        vle_agg = df_vle_all.groupby(['code_module', 'code_presentation', 'id_student'], observed=True).agg(
            pre_course_clicks=('sum_pre_course', 'sum'),
            early_vle_clicks=('sum_early', 'sum'),
            latest_interaction_day=('max_date', 'max'),
            early_active_days=('count_days', 'sum')
        ).reset_index()

        # 3. Assemble complete feature matrix
        df = base.merge(ass_agg, on=['code_module', 'code_presentation', 'id_student'], how='left')
        df = df.merge(vle_agg, on=['code_module', 'code_presentation', 'id_student'], how='left')

        # Fill assessment nulls (students who did not submit any early assessments)
        df['has_submitted_early'] = df['early_assessments_count'].notnull().astype(int)
        df['early_assessments_count'] = df['early_assessments_count'].fillna(0.0)
        df['early_avg_score'] = df['early_avg_score'].fillna(0.0)
        df['early_weighted_score'] = df['early_weighted_score'].fillna(0.0)
        df['early_submission_lag'] = df['early_submission_lag'].fillna(0.0)

        # Fill VLE nulls (students with no VLE interactions recorded by cutoff)
        df['has_vle_interaction'] = df['early_vle_clicks'].notnull().astype(int)
        df['pre_course_clicks'] = df['pre_course_clicks'].fillna(0.0)
        df['early_vle_clicks'] = df['early_vle_clicks'].fillna(0.0)
        df['early_active_days'] = df['early_active_days'].fillna(0.0)
        df['latest_interaction_day'] = df['latest_interaction_day'].fillna(-30.0)

        # Fill demographic nulls
        df['date_registration'] = df['date_registration'].fillna(df['date_registration'].median())
        df['imd_band'] = df['imd_band'].fillna('Missing')

        # 4. Target variable: derived 3-class academic risk
        df[TARGET_COLUMN] = df['final_result'].map(OULAD_RISK_MAPPING)

        return df

    def save_processed_dataset(self, df: pd.DataFrame, output_path: Optional[str] = None) -> str:
        """Saves the extracted feature dataset to CSV."""
        if output_path is None:
            output_path = os.path.join(os.path.dirname(__file__), '..', 'data', 'oulad_processed_dataset.csv')
        os.makedirs(os.path.dirname(output_path), exist_ok=True)
        df.to_csv(output_path, index=False)
        logger.info(f"Saved processed OULAD dataset to {output_path} ({len(df)} rows)")
        return output_path

    @staticmethod
    def verify_no_data_leakage(df: pd.DataFrame, cutoff_day: int = 60) -> Tuple[bool, list]:
        """
        Validates that no future information or label leakage columns exist in the feature set.
        """
        violations = []
        forbidden_cols = ['date_unregistration', 'exam_score', 'final_score', 'module_result']
        for col in forbidden_cols:
            if col in df.columns:
                violations.append(f"Forbidden column '{col}' detected in features.")

        # Check latest_interaction_day does not exceed cutoff
        if 'latest_interaction_day' in df.columns:
            future_clicks = df[df['latest_interaction_day'] > cutoff_day]
            if len(future_clicks) > 0:
                violations.append(f"{len(future_clicks)} rows have interactions after cutoff Day {cutoff_day}.")

        return (len(violations) == 0), violations


if __name__ == '__main__':
    preparer = OULADDatasetPreparer()
    print("Inspecting OULAD dataset...")
    inspection = preparer.inspect_dataset()
    print(f"Total files: {len(inspection['files'])}")
    for f, stats in inspection['files'].items():
        print(f"  {f}: {stats['rows']:,} rows, {stats['cols']} cols, {stats['size_mb']} MB, {stats['duplicate_rows']} duplicates")
    print(f"Relational parity: {inspection['relationships']['student_info_vs_registration_key_parity']}")
    print(f"Target distribution: {inspection['target_distribution']}")

    print("\nExtracting features...")
    df = preparer.extract_features(cutoff_day=60)
    print(f"Feature dataset shape: {df.shape}")
    is_clean, violations = preparer.verify_no_data_leakage(df, cutoff_day=60)
    print(f"Data leakage check: Clean={is_clean}, Violations={violations}")
    out = preparer.save_processed_dataset(df)
    print(f"Processed dataset saved to: {out}")

