import sys
import os
from datetime import datetime, timedelta
import jwt

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')))
from backend.app import create_app
from backend.models.user import User

app = create_app()

def make_token(user):
    payload = {
        'user_id': user.id,
        'role': user.role,
        'email': user.email,
        'full_name': user.full_name,
        'exp': datetime.utcnow() + timedelta(days=7)
    }
    return jwt.encode(payload, app.config['JWT_SECRET_KEY'], algorithm='HS256')

with app.test_client() as client:
    with app.app_context():
        u4 = User.query.get(4)
        u8 = User.query.get(8)
        
    print("=== TESTING AS ALEX MILLER (ID: 4) ===")
    token4 = make_token(u4)
    headers4 = {"Authorization": f"Bearer {token4}"}
    
    r_avail = client.get('/api/assessments/student-available', headers=headers4)
    print("GET /api/assessments/student-available status:", r_avail.status_code)
    ass_list = r_avail.json.get('assessments', [])
    print(f"Available assessments count: {len(ass_list)}")
    for a in ass_list:
        print(f"  Ass #{a['id']}: {a['title']}, status={a['status']}, sub_id={a['subject_id']}")
        
    r_prog = client.get('/api/progress/my-progress', headers=headers4)
    print("\nGET /api/progress/my-progress status:", r_prog.status_code)
    prog = r_prog.json.get('progress', {})
    print("  Timeline count:", len(prog.get('timeline', [])))
    print("  Recommendation progress:", prog.get('recommendation_progress'))
    print("  Difficulty breakdown:", prog.get('difficulty_breakdown'))
    print("  Practice quiz progress:", prog.get('practice_quiz_progress'))
    
    if u8:
        print("\n=== TESTING AS PADMAVATHI 2005 (ID: 8) ===")
        token8 = make_token(u8)
        headers8 = {"Authorization": f"Bearer {token8}"}
        r8_avail = client.get('/api/assessments/student-available', headers=headers8)
        print("GET /api/assessments/student-available status:", r8_avail.status_code)
        ass8_list = r8_avail.json.get('assessments', [])
        print(f"Available assessments count: {len(ass8_list)}")
        
        r8_prog = client.get('/api/progress/my-progress', headers=headers8)
        print("GET /api/progress/my-progress status:", r8_prog.status_code)
        prog8 = r8_prog.json.get('progress', {})
        print("  Timeline count:", len(prog8.get('timeline', [])))
        print("  Recommendation progress:", prog8.get('recommendation_progress'))
        print("  Difficulty breakdown:", prog8.get('difficulty_breakdown'))
        print("  Practice quiz progress:", prog8.get('practice_quiz_progress'))
