"""
EduPredict AI — Source Dataset Backup and Verification Script

Creates a compressed recovery archive outside the active project workspace,
including all raw datasets, provenance, licensing, and training metadata.
Verifies archive integrity using SHA256 cryptographic hashes.
"""

import os
import sys
import zipfile
import hashlib
import time

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
BACKUP_DIR = r"C:\Users\LENOVO\Desktop\EduPredict_Dataset_Backup"
ZIP_PATH = os.path.join(BACKUP_DIR, "edupredict_source_datasets_backup.zip")

PROVENANCE_DOC = """# EduPredict AI — Source Datasets Provenance & Licensing Archive

## 1. Open University Learning Analytics Dataset (OULAD)
- **Source:** Open University, UK (Martin Kuzilek, Martin Hlosta, Zdenek Zdrahal, 2017)
- **License:** Open Data Commons Attribution License (ODC-By)
- **Files Included:**
  - `courses.csv`: 22 module presentations (AAA to GGG)
  - `assessments.csv`: 206 assessment items
  - `vle.csv`: 6,364 educational resources
  - `studentRegistration.csv`: 32,593 registration events
  - `studentInfo.csv`: 32,593 student enrollment demographics & outcomes
  - `studentAssessment.csv`: 173,912 graded submissions
  - `studentVle.csv`: 10,655,280 VLE clickstream interactions
  - `OULAD.names`: Original documentation and column schema
  - `oulad_processed_dataset.csv`: 32,593-row 20-feature matrix with Cutoff Day 60
- **Purpose:** Used for offline training and evaluation of candidate model `oulad_candidate_v1`.

## 2. UCI Student Performance Benchmark Dataset
- **Source:** University of Minho, Portugal (Paulo Cortez & Alice Silva, 2008)
- **License:** Creative Commons Attribution 4.0 International (CC BY 4.0)
- **Files Included:**
  - `student-mat.csv`: 395 secondary school mathematics records
  - `student-por.csv`: 649 Portuguese language records
  - `student-merge.R`: Merging script
  - `student.txt`: Attribute documentation
  - `uci_student_difficulty_dataset.csv`: 649-row adapted benchmark dataset
- **Purpose:** Used for cross-institutional generalization benchmark `uci_student_perf_v1`.

## 3. LMS Canonical & Baseline Synthetic Datasets
- **Source:** EduPredict AI LMS Canonical Telemetry Generator
- **Files Included:**
  - `learning_difficulty_dataset.csv`: 1,000-row production training dataset for `v1.0.0-production-baseline`
  - `lms_canonical_training_dataset.csv`: 1,000-row canonical telemetry dataset
- **Purpose:** Preserves exact training distributions for active production model `v1.0.0-production-baseline`.

## 4. Reproducible Training Instructions
- To retrain OULAD candidate: `python backend/ml/oulad_trainer.py`
- To retrain baseline production model: `python backend/ml/trainer.py`
- To retrain UCI benchmark: `python backend/ml/uci_dataset_preparer.py`
"""

def compute_sha256(filepath: str) -> str:
    sha = hashlib.sha256()
    with open(filepath, 'rb') as f:
        while chunk := f.read(1024 * 1024):
            sha.update(chunk)
    return sha.hexdigest()

def create_and_verify_backup():
    os.makedirs(BACKUP_DIR, exist_ok=True)
    t0 = time.time()
    print(f"Creating source dataset backup at: {ZIP_PATH}...")

    # Files to archive
    data_dir = os.path.join(PROJECT_ROOT, 'backend', 'data')
    files_to_pack = {}

    # 1. OULAD raw files
    oulad_dir = os.path.join(data_dir, 'oulad_real_dataset')
    if os.path.exists(oulad_dir):
        for f in os.listdir(oulad_dir):
            fp = os.path.join(oulad_dir, f)
            if os.path.isfile(fp):
                files_to_pack[f"oulad_real_dataset/{f}"] = fp

    # 2. OULAD processed dataset
    proc_oulad = os.path.join(data_dir, 'oulad_processed_dataset.csv')
    if os.path.exists(proc_oulad):
        files_to_pack["oulad_processed_dataset.csv"] = proc_oulad

    # 3. UCI raw files
    uci_dir = os.path.join(data_dir, 'uci_raw')
    if os.path.exists(uci_dir):
        for f in os.listdir(uci_dir):
            fp = os.path.join(uci_dir, f)
            if os.path.isfile(fp):
                files_to_pack[f"uci_raw/{f}"] = fp

    # 4. Processed UCI
    proc_uci = os.path.join(data_dir, 'uci_student_difficulty_dataset.csv')
    if os.path.exists(proc_uci):
        files_to_pack["uci_student_difficulty_dataset.csv"] = proc_uci

    # 5. Synthetic baseline datasets
    syn1 = os.path.join(data_dir, 'learning_difficulty_dataset.csv')
    if os.path.exists(syn1):
        files_to_pack["learning_difficulty_dataset.csv"] = syn1

    syn2 = os.path.join(data_dir, 'lms_canonical_training_dataset.csv')
    if os.path.exists(syn2):
        files_to_pack["lms_canonical_training_dataset.csv"] = syn2

    print(f"Total files to compress: {len(files_to_pack)}")
    original_hashes = {}
    for arcname, fpath in files_to_pack.items():
        size_mb = os.path.getsize(fpath) / (1024 * 1024)
        print(f"  Adding {arcname} ({size_mb:.2f} MB)...")
        original_hashes[arcname] = compute_sha256(fpath)

    # Write Zip File
    with zipfile.ZipFile(ZIP_PATH, 'w', compression=zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
        # Add provenance documentation
        zf.writestr("PROVENANCE_AND_LICENSING.md", PROVENANCE_DOC)
        for arcname, fpath in files_to_pack.items():
            zf.write(fpath, arcname)

    zip_size_mb = os.path.getsize(ZIP_PATH) / (1024 * 1024)
    print(f"\nZip archive created in {time.time() - t0:.1f}s. Archive size: {zip_size_mb:.2f} MB")

    # VERIFICATION PHASE
    print("\n--- Verifying Archive Integrity ---")
    t1 = time.time()
    verified_count = 0
    with zipfile.ZipFile(ZIP_PATH, 'r') as zf:
        # Test zip format
        bad_file = zf.testzip()
        if bad_file:
            raise RuntimeError(f"Zip corrupted at file: {bad_file}")

        for arcname, orig_hash in original_hashes.items():
            with zf.open(arcname) as f:
                sha = hashlib.sha256()
                while chunk := f.read(1024 * 1024):
                    sha.update(chunk)
                extracted_hash = sha.hexdigest()

            assert extracted_hash == orig_hash, f"Hash mismatch for {arcname}!"
            verified_count += 1
            print(f"  [OK] {arcname} (SHA256 verified)")

    print(f"\nVERIFICATION SUCCESSFUL: {verified_count}/{len(files_to_pack)} files verified in {time.time() - t1:.1f}s.")
    return ZIP_PATH, zip_size_mb, len(files_to_pack)

if __name__ == '__main__':
    create_and_verify_backup()

