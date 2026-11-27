import os
from backend.app import create_app
app = create_app()

with app.app_context():
    from backend.models.ml_records import DatasetRecord
    datasets = DatasetRecord.query.all()
    print("Total DatasetRecords:", len(datasets))
    for d in datasets:
        print(f"ID: {d.id} | Name: {d.original_name} | Filename: {d.filename}")
        p1 = os.path.join(app.config['UPLOAD_FOLDER'], d.filename)
        p2 = os.path.join(app.config['DATA_FOLDER'], d.filename)
        p3 = os.path.join(app.config['DATA_FOLDER'], d.original_name)
        print("  in UPLOAD_FOLDER:", os.path.exists(p1))
        print("  in DATA_FOLDER (filename):", os.path.exists(p2))
        print("  in DATA_FOLDER (original_name):", os.path.exists(p3))

