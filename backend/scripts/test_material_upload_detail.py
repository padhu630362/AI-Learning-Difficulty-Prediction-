import os
import sys
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '../..')))

import io
import jwt
from datetime import datetime, timedelta
from backend.app import create_app
from backend.database.mongo import MongoManager

app = create_app()
with app.app_context():
    mdb = MongoManager.get_instance().db
    client = app.test_client()

    payload = {
        'sub': '26',
        'user_id': 26,
        'username': 's.v.jayabharathi1979@gmail.com',
        'role': 'instructor',
        'exp': datetime.utcnow() + timedelta(hours=1),
        'iat': datetime.utcnow()
    }
    tok = jwt.encode(payload, app.config['JWT_SECRET_KEY'], algorithm='HS256')

    print("Checking Topic 31 (DES):")
    res_get = client.get('/api/topics/31/materials', headers={'Authorization': f'Bearer {tok}'})
    print("GET status:", res_get.status_code, res_get.get_json())

    # Test PDF creation
    from reportlab.pdfgen import canvas
    pdf_buffer = io.BytesIO()
    c = canvas.Canvas(pdf_buffer)
    c.drawString(100, 750, "Data Encryption Standard (DES) Overview.")
    c.drawString(100, 730, "DES is a symmetric-key block cipher published by NIST in 1977.")
    c.drawString(100, 710, "It operates on 64-bit plaintext blocks using a 56-bit effective key.")
    c.drawString(100, 690, "The Feistel structure consists of 16 identical rounds of substitution and permutation.")
    c.drawString(100, 670, "Each round incorporates eight non-linear S-boxes for confusion.")
    c.save()
    pdf_bytes = pdf_buffer.getvalue()

    print(f"Generated test PDF of size: {len(pdf_bytes)} bytes")

    data = {
        'file': (io.BytesIO(pdf_bytes), 'des_lecture_notes.pdf')
    }

    res_post = client.post('/api/topics/31/materials', data=data, content_type='multipart/form-data', headers={'Authorization': f'Bearer {tok}'})
    print("POST status:", res_post.status_code)
    try:
        print("POST response:", res_post.get_json())
    except Exception as e:
        print("Failed to decode json:", res_post.data)

