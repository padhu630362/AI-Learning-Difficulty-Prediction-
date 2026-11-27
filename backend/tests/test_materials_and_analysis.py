import io
import os
import pytest
from backend.extensions import db
from backend.models.academic import Subject, Topic, TopicMaterial
from backend.services.content_analyzer import (
    calculate_readability,
    count_syllables_in_word,
    extract_key_concepts,
    generate_extractive_summary,
    generate_study_recommendations,
    analyze_document_content,
    extract_text_from_file
)


@pytest.fixture
def sample_subject_and_topic(app, users):
    with app.app_context():
        # Create a test subject and topic owned by instructor
        subject = Subject.query.filter_by(code='TEST101').first()
        if not subject:
            subject = Subject(
                code='TEST101',
                name='Introduction to Test Algorithms',
                description='Algorithmic foundations and data structures test course.',
                instructor_id=users['instructor']['id']
            )
            db.session.add(subject)
            db.session.commit()
        else:
            subject.instructor_id = users['instructor']['id']
            db.session.commit()

        topic = Topic.query.filter_by(subject_id=subject.id, name='Algorithm Complexity').first()
        if not topic:
            topic = Topic(
                subject_id=subject.id,
                name='Algorithm Complexity',
                description='Big O notation, time complexity analysis, and asymptotic bounds.',
                learning_objectives='Understand asymptotic bounds and evaluate iterative loops.',
                difficulty_level='intermediate',
                order_index=1
            )
            db.session.add(topic)
            db.session.commit()

        return {'subject_id': subject.id, 'topic_id': topic.id}


class TestContentAnalyzerAlgorithms:
    """Direct verification of content analysis algorithms."""

    def test_syllable_counting(self):
        assert count_syllables_in_word("cat") == 1
        assert count_syllables_in_word("program") == 2
        assert count_syllables_in_word("algorithm") >= 3
        assert count_syllables_in_word("computational") >= 4

    def test_readability_metrics(self):
        sample_text = (
            "Binary search is an efficient algorithm for finding an item from a sorted list of items. "
            "It works by repeatedly dividing in half the portion of the list that could contain the item. "
            "If the search key is less than the middle element, the algorithm narrows the interval to the lower half. "
            "Otherwise, it narrows it to the upper half. Repeatedly check until the value is found or interval is empty."
        )
        word_count, reading_time, flesch_score, difficulty = calculate_readability(sample_text)
        assert word_count > 40
        assert reading_time > 0
        assert 0.0 <= flesch_score <= 100.0
        assert difficulty in ['Low', 'Moderate', 'High']

    def test_key_concepts_extraction(self):
        sample_text = (
            "In Machine Learning, Neural Networks utilize Backpropagation to optimize Gradient Descent. "
            "The Artificial Intelligence model minimizes Loss Function through iterative weight updates. "
            "Neural Networks also require proper activation functions like ReLU."
        )
        concepts = extract_key_concepts(sample_text, max_concepts=6)
        assert isinstance(concepts, list)
        assert len(concepts) > 0
        # Check that prominent capitalized concepts are captured
        assert any("Neural" in c or "Networks" in c or "Learning" in c for c in concepts)

    def test_extractive_summary(self):
        sample_text = (
            "First sentence introduces the primary thesis of the academic chapter clearly. "
            "Second sentence provides supporting historical background that is moderately interesting. "
            "Third sentence delivers the central mathematical equation and empirical proof. "
            "Fourth sentence concludes with practical real-world industry implications and future work."
        )
        summary = generate_extractive_summary(sample_text, max_sentences=2)
        assert isinstance(summary, str)
        assert len(summary) > 20

    def test_study_recommendations_generation(self):
        concepts = ["Linear Algebra", "Matrix Multiplication"]
        recs_high = generate_study_recommendations('High', 1500, 7.5, concepts)
        assert len(recs_high) >= 2
        assert any("20-25 minute" in r or "foundational" in r.lower() for r in recs_high)

        recs_low = generate_study_recommendations('Low', 300, 1.5, concepts)
        assert len(recs_low) >= 2


class TestMaterialsRoutes:
    """API endpoints integration tests for topic materials and analysis."""

    def test_upload_txt_material_and_verify_analysis(self, client, tokens, sample_subject_and_topic):
        topic_id = sample_subject_and_topic['topic_id']
        headers = {'Authorization': f"Bearer {tokens['instructor']}"}

        doc_content = (
            "Data structures and algorithms form the core foundation of computer science. "
            "Arrays provide contiguous memory allocation with O(1) index access time. "
            "Linked lists provide flexible dynamic sizing with O(n) element search time. "
            "Hash tables enable average O(1) lookup times using cryptographic hash functions. "
            "Understanding time and space complexity tradeoffs is crucial for high-performance software engineering."
        )

        data = {
            'file': (io.BytesIO(doc_content.encode('utf-8')), 'algorithms_intro.txt')
        }

        res = client.post(
            f"/api/topics/{topic_id}/materials",
            data=data,
            headers=headers,
            content_type='multipart/form-data'
        )
        assert res.status_code == 201
        res_json = res.get_json()
        assert 'material' in res_json

        mat = res_json['material']
        assert mat['original_filename'] == 'algorithms_intro.txt'
        assert mat['file_type'] == 'txt'
        assert mat['word_count'] > 30
        assert mat['reading_time_minutes'] > 0
        assert mat['readability_score'] > 0
        assert mat['estimated_difficulty'] in ['Low', 'Moderate', 'High']
        assert len(mat['key_concepts']) > 0
        assert len(mat['study_recommendations']) > 0
        assert 'Data structures' in mat['summary'] or len(mat['summary']) > 20

        material_id = mat['id']

        # Verify GET /api/topics/<id>/materials
        get_res = client.get(f"/api/topics/{topic_id}/materials", headers=headers)
        assert get_res.status_code == 200
        materials_list = get_res.get_json()['materials']
        assert any(m['id'] == material_id for m in materials_list)

        # Verify GET /api/materials/<id>
        detail_res = client.get(f"/api/materials/{material_id}", headers=headers)
        assert detail_res.status_code == 200
        assert detail_res.get_json()['material']['id'] == material_id

        # Verify GET /api/materials/<id>/download
        download_res = client.get(f"/api/materials/{material_id}/download", headers=headers)
        assert download_res.status_code == 200
        assert b"Data structures" in download_res.data

        # Verify student can view and download
        student_headers = {'Authorization': f"Bearer {tokens['student1']}"}
        student_res = client.get(f"/api/topics/{topic_id}/materials", headers=student_headers)
        assert student_res.status_code == 200

        # Verify DELETE /api/materials/<id>
        delete_res = client.delete(f"/api/materials/{material_id}", headers=headers)
        assert delete_res.status_code == 200

        # Verify deleted
        after_delete = client.get(f"/api/materials/{material_id}", headers=headers)
        assert after_delete.status_code == 404

    def test_upload_unsupported_file_rejected(self, client, tokens, sample_subject_and_topic):
        topic_id = sample_subject_and_topic['topic_id']
        headers = {'Authorization': f"Bearer {tokens['instructor']}"}

        data = {
            'file': (io.BytesIO(b"binary executable content"), 'malicious.exe')
        }

        res = client.post(
            f"/api/topics/{topic_id}/materials",
            data=data,
            headers=headers,
            content_type='multipart/form-data'
        )
        assert res.status_code == 400
        assert "Invalid file format" in res.get_json()['error']

    def test_unauthorized_instructor_upload_rejected(self, client, tokens, sample_subject_and_topic):
        topic_id = sample_subject_and_topic['topic_id']
        # instructor2 does not own the subject
        headers = {'Authorization': f"Bearer {tokens['instructor2']}"}

        data = {
            'file': (io.BytesIO(b"Sample notes"), 'notes.txt')
        }

        res = client.post(
            f"/api/topics/{topic_id}/materials",
            data=data,
            headers=headers,
            content_type='multipart/form-data'
        )
        assert res.status_code == 403
        assert "only upload materials to subjects you instruct" in res.get_json()['error']

