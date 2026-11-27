from backend.app import create_app

app = create_app()

def test_models_active():
    with app.test_client() as client:
        # Login as Admin (ID 1)
        login_res = client.post('/api/auth/login', json={
            'email': 'admin@university.edu',
            'password': 'AdminPass123!'
        })
        token = login_res.get_json()['token']
        headers = {'Authorization': f'Bearer {token}'}

        res = client.get('/api/models/active', headers=headers)
        print("GET /api/models/active Status:", res.status_code)
        data = res.get_json()
        active = data.get('active_model', {})
        print("Active Model Tag:", active.get('version_tag'))
        print("Active Model Algo:", active.get('algorithm'))
        print("Accuracy:", active.get('accuracy'))
        print("Macro F1:", active.get('f1_macro'))
        print("Training Samples:", active.get('training_sample_count'))
        print("Created At:", active.get('created_at'))
        print("Confusion Matrix present:", bool(active.get('confusion_matrix')))
        print("Classification Report present:", bool(active.get('classification_report')))
        comp = data.get('candidate_comparison', {})
        print("Candidate Comparison Algorithms:", list(comp.keys()))
        for algo, m in comp.items():
            print(f"  {algo}: CV Mean F1={m.get('cv_mean_f1')}, High Recall={m.get('high_difficulty_recall')}")

        # Also test GET /api/datasets/1 for preview rows
        ds_res = client.get('/api/datasets/1', headers=headers)
        print("\nGET /api/datasets/1 Status:", ds_res.status_code)
        ds_data = ds_res.get_json().get('dataset', {})
        preview = ds_data.get('preview', [])
        print(f"Dataset 1 Preview rows count: {len(preview)}")
        if preview:
            print("Sample row 1 keys:", list(preview[0].keys()))

if __name__ == '__main__':
    test_models_active()

