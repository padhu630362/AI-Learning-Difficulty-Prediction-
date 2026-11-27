import os
import re
import json
import logging
from collections import Counter

logger = logging.getLogger(__name__)

STOPWORDS = {
    'a', 'about', 'above', 'after', 'again', 'against', 'all', 'am', 'an', 'and', 'any', 'are', 'aren\'t',
    'as', 'at', 'be', 'because', 'been', 'before', 'being', 'below', 'between', 'both', 'but', 'by',
    'can', 'can\'t', 'cannot', 'could', 'couldn\'t', 'did', 'didn\'t', 'do', 'does', 'doesn\'t', 'doing',
    'don\'t', 'down', 'during', 'each', 'few', 'for', 'from', 'further', 'had', 'hadn\'t', 'has', 'hasn\'t',
    'have', 'haven\'t', 'having', 'he', 'he\'d', 'he\'ll', 'he\'s', 'her', 'here', 'here\'s', 'hers',
    'herself', 'him', 'himself', 'his', 'how', 'how\'s', 'i', 'i\'d', 'i\'ll', 'i\'m', 'i\'ve', 'if',
    'in', 'into', 'is', 'isn\'t', 'it', 'it\'s', 'its', 'itself', 'let\'s', 'me', 'more', 'most', 'mustn\'t',
    'my', 'myself', 'no', 'nor', 'not', 'of', 'off', 'on', 'once', 'only', 'or', 'other', 'ought', 'our',
    'ours', 'ourselves', 'out', 'over', 'own', 'same', 'shan\'t', 'she', 'she\'d', 'she\'ll', 'she\'s',
    'should', 'shouldn\'t', 'so', 'some', 'such', 'than', 'that', 'that\'s', 'the', 'their', 'theirs',
    'them', 'themselves', 'then', 'there', 'there\'s', 'these', 'they', 'they\'d', 'they\'ll', 'they\'re',
    'they\'ve', 'this', 'those', 'through', 'to', 'too', 'under', 'until', 'up', 'very', 'was', 'wasn\'t',
    'we', 'we\'d', 'we\'ll', 'we\'re', 'we\'ve', 'were', 'weren\'t', 'what', 'what\'s', 'when', 'when\'s',
    'where', 'where\'s', 'which', 'while', 'who', 'who\'s', 'whom', 'why', 'why\'s', 'with', 'won\'t',
    'would', 'wouldn\'t', 'you', 'you\'d', 'you\'ll', 'you\'re', 'you\'ve', 'your', 'yours', 'yourself',
    'yourselves', 'also', 'etc', 'use', 'using', 'used', 'many', 'much', 'like', 'well'
}


def extract_text_from_file(file_path, file_type):
    """
    Extract raw text from supported document types (.txt, .pdf, .docx).
    Returns cleaned unicode string.
    """
    ext = file_type.lower().strip().replace('.', '')
    text = ""

    if ext == 'txt':
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                text = f.read()
        except UnicodeDecodeError:
            with open(file_path, 'r', encoding='latin-1', errors='replace') as f:
                text = f.read()

    elif ext == 'pdf':
        try:
            import pypdf
            reader = pypdf.PdfReader(file_path)
            pages_text = []
            # Extract up to the first 35 pages for performance and stability on massive PDFs
            max_pages = min(35, len(reader.pages))
            for i in range(max_pages):
                page_content = reader.pages[i].extract_text()
                if page_content:
                    pages_text.append(page_content)
            text = "\n\n".join(pages_text)
        except Exception as e:
            logger.error(f"Error reading PDF file {file_path}: {e}")
            raise ValueError(f"Could not extract text from PDF document: {str(e)}")

    elif ext == 'docx':
        try:
            import docx
            doc = docx.Document(file_path)
            paragraphs = [p.text for p in doc.paragraphs if p.text.strip()]
            for table in doc.tables:
                for row in table.rows:
                    row_text = " | ".join([cell.text.strip() for cell in row.cells if cell.text.strip()])
                    if row_text:
                        paragraphs.append(row_text)
            text = "\n\n".join(paragraphs)
        except Exception as e:
            logger.error(f"Error reading DOCX file {file_path}: {e}")
            raise ValueError(f"Could not extract text from Word document: {str(e)}")

    elif ext == 'csv':
        try:
            import csv
            rows = []
            with open(file_path, 'r', encoding='utf-8', errors='replace') as f:
                reader = csv.reader(f)
                header = next(reader, None)
                if header:
                    rows.append(f"Dataset Columns: {', '.join(header)}")
                count = 0
                for r in reader:
                    if count < 50:
                        rows.append(" | ".join(r))
                    count += 1
                rows.insert(1, f"Total Data Records: {count} entries.")
            text = "\n".join(rows)
        except Exception as e:
            logger.error(f"Error reading CSV file {file_path}: {e}")
            raise ValueError(f"Could not extract text from CSV file: {str(e)}")

    elif ext == 'xlsx':
        try:
            import openpyxl
            wb = openpyxl.load_workbook(file_path, data_only=True)
            sheet_texts = []
            for sheetname in wb.sheetnames[:3]:
                ws = wb[sheetname]
                sheet_texts.append(f"Sheet: {sheetname}")
                for row in list(ws.iter_rows(values_only=True))[:40]:
                    row_str = " | ".join([str(c) for c in row if c is not None])
                    if row_str.strip():
                        sheet_texts.append(row_str)
            text = "\n".join(sheet_texts)
        except Exception as e:
            logger.error(f"Error reading XLSX file {file_path}: {e}")
            raise ValueError(f"Could not extract text from Excel spreadsheet: {str(e)}")
    else:
        raise ValueError(f"Unsupported file format: .{ext}. Supported formats are .txt, .pdf, .docx, .csv, .xlsx")

    cleaned = re.sub(r'[ \t]+', ' ', text)
    cleaned = re.sub(r'\n{3,}', '\n\n', cleaned).strip()
    return cleaned


def count_syllables_in_word(word):
    """Estimate syllable count in an English word."""
    word = word.lower().strip()
    if len(word) <= 3:
        return 1
    # Remove punctuation
    word = re.sub(r'[^a-z]', '', word)
    if not word:
        return 1
    # Count vowel transitions
    vowels = "aeiouy"
    count = 0
    prev_is_vowel = False
    for char in word:
        is_vowel = char in vowels
        if is_vowel and not prev_is_vowel:
            count += 1
        prev_is_vowel = is_vowel

    # Adjust for silent e
    if word.endswith('e') and not word.endswith('le') and count > 1:
        count -= 1
    if word.endswith('ed') and not word.endswith('ted') and not word.endswith('ded') and count > 1:
        count -= 1

    return max(1, count)


def calculate_readability(text):
    """
    Calculate text statistics and Flesch Reading Ease score.
    Returns:
        word_count, reading_time_minutes, flesch_score, difficulty_category
    """
    words = re.findall(r'\b[a-zA-Z0-9_\'-]+\b', text)
    word_count = len(words)
    if word_count == 0:
        return 0, 0.0, 75.0, 'Low'

    # Split into sentences
    sentences = [s.strip() for s in re.split(r'[.!?]+(?:\s+|\n+)', text) if len(s.strip()) > 3]
    sentence_count = max(1, len(sentences))

    # Syllables - for large documents, sample up to 10,000 words to calculate representative averages
    sample_words = words[:10000] if word_count > 10000 else words
    sample_syllables = sum(count_syllables_in_word(w) for w in sample_words)
    sample_complex = sum(1 for w in sample_words if count_syllables_in_word(w) >= 3)

    scale_factor = word_count / len(sample_words)
    total_syllables = int(sample_syllables * scale_factor)
    complex_words = int(sample_complex * scale_factor)

    # Standard Flesch Reading Ease formula
    # Score = 206.835 - 1.015 * (words / sentences) - 84.6 * (syllables / words)
    asl = word_count / sentence_count
    asw = total_syllables / word_count
    flesch_score = 206.835 - (1.015 * asl) - (84.6 * asw)
    flesch_score = round(max(0.0, min(100.0, flesch_score)), 1)

    # Reading time based on standard 200 words per minute
    reading_time_minutes = round(max(0.5, word_count / 200.0), 1)

    # Difficulty classification based on readability and complex vocabulary ratio
    complex_ratio = complex_words / word_count
    if flesch_score < 45.0 or complex_ratio > 0.22 or asl > 25:
        difficulty = 'High'
    elif flesch_score < 68.0 or complex_ratio > 0.14 or asl > 16:
        difficulty = 'Moderate'
    else:
        difficulty = 'Low'

    return word_count, reading_time_minutes, flesch_score, difficulty


def extract_key_concepts(text, max_concepts=8):
    """
    Extract meaningful domain concepts, technical terms, and high-frequency keywords.
    """
    sample_text = text[:60000] if len(text) > 60000 else text

    # 1. Look for technical uppercase/acronym tokens (e.g. CPU, SQL, API, CNN, REST)
    acronyms = set(re.findall(r'\b[A-Z]{2,6}\b', sample_text))

    # 2. Extract multi-word capitalized phrases (e.g. "Linear Regression", "Binary Search")
    phrases = re.findall(r'\b[A-Z][a-z]+(?:\s+[A-Z][a-z]+)+\b', sample_text)
    phrase_counts = Counter(phrases)

    # 3. Clean word tokens for keyword frequency
    words = [w.lower() for w in re.findall(r'\b[a-zA-Z]{4,}\b', sample_text)]
    filtered_words = [w for w in words if w not in STOPWORDS]
    word_counts = Counter(filtered_words)

    # Combine top items
    concepts = []
    # Add top multi-word phrases first
    for p, _ in phrase_counts.most_common(4):
        if p not in concepts and len(concepts) < max_concepts:
            concepts.append(p)

    # Add relevant acronyms
    for ac in sorted(acronyms):
        if ac not in concepts and len(concepts) < max_concepts:
            concepts.append(ac)

    # Add top frequent terms
    for w, _ in word_counts.most_common(max_concepts * 2):
        capitalized = w.capitalize()
        if capitalized not in concepts and w not in concepts and len(concepts) < max_concepts:
            concepts.append(capitalized)

    if not concepts:
        concepts = ['Fundamental Concepts', 'Core Subject Theory', 'Practical Application']

    return concepts[:max_concepts]


def generate_extractive_summary(text, max_sentences=3):
    """
    Generate an objective, extractive summary by ranking sentences based on
    key terms, position, and information density.
    """
    raw_sentences = [s.strip() for s in re.split(r'(?<=[.!?])\s+', text) if len(s.strip()) > 20]
    if not raw_sentences:
        return text[:300] + ('...' if len(text) > 300 else '')

    if len(raw_sentences) <= max_sentences:
        return " ".join(raw_sentences)

    # Limit candidate sentences to the first 300 sentences to ensure responsive execution on large books/papers
    candidate_sentences = raw_sentences[:300]

    # Pre-tokenize candidate sentences to compute term frequencies
    words = [w.lower() for w in re.findall(r'\b[a-zA-Z]{4,}\b', " ".join(candidate_sentences)) if w.lower() not in STOPWORDS]
    freq = Counter(words)
    max_freq = max(freq.values()) if freq else 1

    sentence_scores = []
    for i, sent in enumerate(candidate_sentences):
        sent_words = [w.lower() for w in re.findall(r'\b[a-zA-Z]{4,}\b', sent) if w.lower() not in STOPWORDS]
        if not sent_words:
            continue
        # Base word frequency score
        score = sum(freq.get(w, 0) / max_freq for w in sent_words) / len(sent_words)

        # First sentence bonus
        if i == 0 or i == 1:
            score *= 1.35

        # Penalize overly short or excessively long sentences
        if 8 <= len(sent_words) <= 30:
            score *= 1.2

        sentence_scores.append((i, sent, score))

    # Sort by score descending and take top N
    top_sentences = sorted(sentence_scores, key=lambda x: x[2], reverse=True)[:max_sentences]
    # Re-sort into original order to preserve flow
    top_sentences = sorted(top_sentences, key=lambda x: x[0])

    summary = " ".join([item[1] for item in top_sentences])
    return summary


def generate_study_recommendations(difficulty, word_count, reading_time_minutes, concepts):
    """
    Generate actionable pedagogical recommendations based on calculated content difficulty.
    """
    recommendations = []

    concept_sample = ", ".join(concepts[:3]) if concepts else "the core terms"

    if difficulty == 'High':
        recommendations.append(
            f"Dense Academic Content: Break this topic into 20-25 minute focused study blocks. Review foundational definitions for {concept_sample} before tackling complex sections."
        )
        recommendations.append(
            "Active Retrieval: Construct a terminology flashcard deck or concept map linking key concepts to reinforce structural understanding."
        )
        recommendations.append(
            "Self-Assessment: Attempt end-of-topic quiz questions immediately after each section rather than reading through in a single pass."
        )
    elif difficulty == 'Moderate':
        recommendations.append(
            f"Standard Conceptual Material: Allocate approximately {reading_time_minutes} minutes for initial reading, followed by active note-taking on {concept_sample}."
        )
        recommendations.append(
            "Practice Application: Work through example exercises and compare your solution steps against the reference material."
        )
        recommendations.append(
            "Peer Discussion: Review practice questions with classmates or schedule instructor office hours if error rates exceed 20% on assignments."
        )
    else:
        recommendations.append(
            f"Accessible Introductory Reading: Complete the {reading_time_minutes}-minute overview and focus on connecting {concept_sample} to practical use-cases."
        )
        recommendations.append(
            "Progression: Once comfortable with the basic concepts, proceed to formative assessments to confirm mastery before advanced topics."
        )

    return recommendations


def extract_challenging_concepts(concepts, text):
    """
    Identifies inherently challenging concepts based on syllable complexity,
    domain acronym density, and sentence structural depth.
    """
    challenging = []
    for c in concepts:
        words = c.split()
        max_syl = max([count_syllables_in_word(w) for w in words]) if words else 1
        is_acronym = c.isupper() and len(c) >= 2
        # Concept with 3+ syllables or multi-word or acronym
        if max_syl >= 3 or len(words) > 1 or is_acronym:
            challenging.append(c)

    if not challenging and concepts:
        challenging = concepts[:3]

    return challenging[:4]


def generate_practice_questions(concepts):
    """
    Generate targeted diagnostic practice questions grounded in the extracted concepts.
    """
    questions = []
    if len(concepts) >= 1:
        questions.append(f"Define '{concepts[0]}' and explain its primary operational role within this topic.")
    if len(concepts) >= 2:
        questions.append(f"Compare and contrast the behavior and computational trade-offs of '{concepts[0]}' versus '{concepts[1]}'.")
    if len(concepts) >= 3:
        questions.append(f"In what practical scenarios would '{concepts[2]}' be prioritized over alternative approaches?")
    if len(concepts) >= 4:
        questions.append(f"How does '{concepts[3]}' integrate with the broader curriculum architecture?")

    if not questions:
        questions = [
            "What are the foundational principles introduced in this learning material?",
            "How do the key concepts relate to prior syllabus modules?",
            "What common errors or misconceptions typically arise when studying these topics?"
        ]

    return questions


def analyze_document_content(file_path, file_type):
    """
    Full pipeline: Extracts text, calculates readability metrics, extracts key concepts,
    identifies challenging concepts, builds extractive summary, generates practice questions,
    and produces pedagogical study recommendations.
    """
    text = extract_text_from_file(file_path, file_type)
    if not text or len(text.strip()) < 10:
        raise ValueError("The uploaded document contains insufficient extractable text for analysis.")

    word_count, reading_time, flesch_score, difficulty = calculate_readability(text)
    concepts = extract_key_concepts(text, max_concepts=8)
    challenging = extract_challenging_concepts(concepts, text)
    summary = generate_extractive_summary(text, max_sentences=3)
    practice_questions = generate_practice_questions(concepts)
    recommendations = generate_study_recommendations(difficulty, word_count, reading_time, concepts)

    preview = text[:500] + ('...' if len(text) > 500 else '')

    return {
        'word_count': word_count,
        'reading_time_minutes': reading_time,
        'readability_score': flesch_score,
        'estimated_difficulty': difficulty,
        'summary': summary,
        'key_concepts': concepts,
        'challenging_concepts': challenging,
        'practice_questions': practice_questions,
        'study_recommendations': recommendations,
        'extracted_text_preview': preview
    }

