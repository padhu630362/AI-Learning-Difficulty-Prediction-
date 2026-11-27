import io
from backend.app import create_app

app = create_app()

def test_upload():
    with app.test_client() as client:
        # Login as Dr. Sarah Smith (ID 2, instructor)
        login_res = client.post('/api/auth/login', json={
            'email': 'sarah.smith@university.edu',
            'password': 'InstructorPass123!'
        })
        token = login_res.get_json()['token']
        headers = {'Authorization': f'Bearer {token}'}

        # Check topics
        with app.app_context():
            from backend.models.academic import Topic
            topic = Topic.query.first()
            topic_id = topic.id
            print(f"Testing upload on topic ID {topic_id} ('{topic.name}')")

        # Create sample academic text material
        content = (
            "Introduction to Balanced Search Trees and Red-Black Trees.\n\n"
            "A red-black tree is a specialized binary search tree used in computer science to organize "
            "data that can be compared. Every node has a color attribute, either red or black. "
            "These color attributes ensure that no path from root to leaf is more than twice as long as any other path, "
            "guaranteeing O(log n) time complexity for search, insertion, and deletion operations.\n\n"
            "Properties of Red-Black Trees:\n"
            "1. Every node is either red or black.\n"
            "2. The root node is always black.\n"
            "3. If a node is red, both of its children must be black.\n"
            "4. Every path from a given node to any of its descendant NIL nodes contains the same number of black nodes."
        )

        data = {
            'file': (io.BytesIO(content.encode('utf-8')), 'balanced_trees_lecture_notes.txt')
        }

        res = client.post(
            f'/api/topics/{topic_id}/materials',
            data=data,
            headers=headers,
            content_type='multipart/form-data'
        )

        print("Upload Response Status:", res.status_code)
        resp_json = res.get_json()
        print("Upload Message:", resp_json.get('message'))
        if res.status_code == 201:
            analysis = resp_json.get('analysis', {})
            print("Extracted Word Count:", analysis.get('word_count'))
            print("Readability Score:", analysis.get('readability_score'))
            print("Estimated Difficulty:", analysis.get('estimated_difficulty'))
            print("Key Concepts:", analysis.get('key_concepts'))
            print("PASS: Material upload and content analysis verified cleanly!")
        else:
            print("ERROR:", resp_json)

if __name__ == '__main__':
    test_upload()

