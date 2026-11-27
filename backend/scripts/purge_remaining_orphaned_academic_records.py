import os
import sys

# Ensure project root is in sys.path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '../..')))

from backend.app import create_app
from backend.database.mongo import MongoManager

PROTECTED_IDS = {8, 26, 35}

def purge_orphans():
    app = create_app()
    with app.app_context():
        mdb = MongoManager.get_instance().db
        print("\n" + "="*80)
        print("PURGING DANGLING ORPHANED ACADEMIC RECORDS")
        print("="*80)

        # Find any subjects where instructor_id not in PROTECTED_IDS and student_id not in PROTECTED_IDS
        all_subjects = list(mdb.subjects.find({}))
        orphan_subjects = []
        for s in all_subjects:
            inst_id = s.get('instructor_id')
            stud_id = s.get('student_id')
            # If both are absent or not in protected IDs
            valid_inst = inst_id in PROTECTED_IDS if inst_id else False
            valid_stud = stud_id in PROTECTED_IDS if stud_id else False
            if not valid_inst and not valid_stud:
                orphan_subjects.append(s)
            elif (inst_id and inst_id not in PROTECTED_IDS) or (stud_id and stud_id not in PROTECTED_IDS):
                orphan_subjects.append(s)

        orphan_subj_ids = [s['id'] for s in orphan_subjects]
        print(f"Found {len(orphan_subjects)} orphaned subjects to delete: {orphan_subj_ids}")
        for s in orphan_subjects:
            print(f"  Subject ID {s.get('id')}: code={s.get('code')}, instructor_id={s.get('instructor_id')}, student_id={s.get('student_id')}")

        if orphan_subj_ids:
            res_s = mdb.subjects.delete_many({'id': {'$in': orphan_subj_ids}})
            print(f"  Deleted subjects: {res_s.deleted_count}")

            res_t = mdb.topics.delete_many({'subject_id': {'$in': orphan_subj_ids}})
            print(f"  Deleted topics under deleted subjects: {res_t.deleted_count}")

            res_m = mdb.topic_materials.delete_many({'subject_id': {'$in': orphan_subj_ids}})
            print(f"  Deleted topic materials under deleted subjects: {res_m.deleted_count}")

            res_a = mdb.assessments.delete_many({'subject_id': {'$in': orphan_subj_ids}})
            print(f"  Deleted assessments under deleted subjects: {res_a.deleted_count}")

        # Re-check subjects remaining
        remaining_subjects = list(mdb.subjects.find({}))
        print(f"\nRemaining subjects count: {len(remaining_subjects)}")
        for s in remaining_subjects:
            print(f"  Subject ID {s.get('id')}: code={s.get('code')}, name='{s.get('name')}', instructor_id={s.get('instructor_id')}, student_id={s.get('student_id')}")

if __name__ == '__main__':
    purge_orphans()

