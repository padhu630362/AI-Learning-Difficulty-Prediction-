from backend.app import create_app
app = create_app()

with app.app_context():
    from backend.models.ml_records import ModelVersion
    models = ModelVersion.query.all()
    print("Total ModelVersion records in MongoDB:", len(models))
    for m in models:
        print(f"ID: {m.id} | tag: {m.version_tag} | algo: {m.algorithm} | active: {m.is_active} | created_at: {m.created_at} | samples: {m.training_sample_count}")
        print("   has cm:", bool(m.confusion_matrix), "has cr:", bool(m.classification_report))

