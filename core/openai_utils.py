from openai import OpenAI
import os
import json
import time
from django.conf import settings
from tenacity import retry, stop_after_attempt, wait_exponential

client = OpenAI(api_key=settings.OPENAI_API_KEY)

@retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=4, max=10))
def make_ai_request(messages, model="gpt-4-turbo", response_format={"type": "json_object"}):
    try:
        print(f"Sending request to OpenAI with model: {model}")  # Debug
        response = client.chat.completions.create(
            model=model,
            messages=messages,
            response_format=response_format,
            temperature=0.7
        )
        content = json.loads(response.choices[0].message.content)
        print(f"Received response: {content.keys() if isinstance(content, dict) else content}")  # Debug
        return content
    except Exception as e:
        print(f"API request failed: {str(e)}")
        raise


def determine_content_types(doc_type):
    """Determine what content to generate based on document type"""
    content_map = {
        'research': ['summary', 'research_enhancements'],
        'lecture': ['summary', 'flashcards', 'questions', 'study_guide'],
        'textbook': ['summary', 'flashcards', 'questions', 'study_guide'],
        'general': ['summary', 'flashcards', 'questions', 'study_guide'],
        'other': ['summary', 'flashcards', 'questions']
    }
    return content_map.get(doc_type, ['summary', 'flashcards', 'questions'])

def generate_document_appropriate_content(text, doc_type):
    """More robust content generation"""
    content_types = determine_content_types(doc_type)
    results = {}
    
    print(f"Generating content types: {content_types}")  # Debug
    
    for content_type in content_types:
        try:
            if content_type == 'summary':
                print("Generating summary...")
                results['summary'] = generate_summary(text, doc_type)
            elif content_type == 'flashcards':
                print("Generating flashcards...")
                flashcard_data = generate_flashcards(text, doc_type)
                results['flashcards'] = {'cards': flashcard_data}  # Ensure proper structure
            elif content_type == 'questions':
                print("Generating questions...")
                question_data = generate_practice_questions(text, doc_type)
                results['questions'] = {'questions': question_data}  # Ensure proper structure
            elif content_type == 'study_guide':
                print("Generating study guide...")
                results['study_guide'] = generate_study_guide(text, doc_type)
            elif content_type == 'research_enhancements':
                print("Generating research enhancements...")
                results['research_enhancements'] = generate_research_enhancements(text)
        except Exception as e:
            print(f"Failed to generate {content_type}: {str(e)}")
            results[content_type] = {"error": str(e)}
    
    return results

def detect_document_topic(text):
    """Detect the main topic of the document"""
    prompt = f"""
    Analyze the following text and identify the main topic in 3-5 words.
    Return a JSON object with a single key "topic".
    
    Text:
    {text[:5000]}
    """
    
    response = make_ai_request([
        {"role": "system", "content": "You are a topic detection expert."},
        {"role": "user", "content": prompt}
    ])
    return response.get('topic', 'Document')

def generate_research_enhancements(text):
    """Specialized enhancements for research papers"""
    prompt = f"""
    Analyze this research paper and provide:
    1. 3-5 key strengths
    2. 3-5 methodological improvements  
    3. 2-3 future research directions
    4. Publication recommendations (journals/conferences)
    5. Literature review outline
    
    Return JSON with these keys: "strengths", "improvements", 
    "future_directions", "publication_recommendations", "literature_review_outline"
    
    Paper content:
    {text[:15000]}
    """
    
    return make_ai_request([
        {"role": "system", "content": "You are a PhD-level research assistant."},
        {"role": "user", "content": prompt}
    ])


def generate_study_guide(text, doc_type):
    """Generate study guide based on document type"""
    guide_types = {
        "lecture": "lecture-based study guide with key concepts and problem sets",
        "textbook": "chapter summary with practice problems",
        "general": "comprehensive study guide"
    }
    
    prompt = f"""
    Create a detailed {guide_types.get(doc_type, "study guide")} including:
    1. Key concepts hierarchy
    2. Conceptual diagrams (describe visually)
    3. Problem-solving frameworks  
    4. Mnemonics for memorization
    5. Self-assessment checklist
    
    Return JSON with: "key_concepts", "diagram_descriptions", 
    "frameworks", "mnemonics", "checklist"
    
    Content:
    {text[:12000]}
    """
    
    return make_ai_request([
        {"role": "system", "content": "You are an expert study guide creator."},
        {"role": "user", "content": prompt}
    ])

def generate_flashcards(text, doc_type):
    """Generate flashcards with document-appropriate content"""
    prompt = f"""
    Create 10 high-quality flashcards from this {doc_type} content.
    Include:
    - Definitions
    - Key concepts  
    - 2-3 application questions
    - Difficulty ratings (easy/medium/hard)
    
    Return JSON with array of flashcards under "cards" key, each with:
    "question", "answer", "category", "difficulty"
    
    Content:
    {text[:10000]}
    """
    
    response = make_ai_request([
        {"role": "system", "content": "You create perfect educational flashcards."},
        {"role": "user", "content": prompt}
    ])
    return response['cards']

def generate_summary(text, doc_type):
    """Generate document-type specific summary"""
    prompt = f"""
    Create a comprehensive {doc_type} summary with:
    1. Overview (2-3 sentences)
    2. Key Points (5-7 main ideas)
    3. Important Terms (5-10 key terms with definitions)
    
    Return JSON with: "overview", "key_points", "key_terms"
    
    Content:
    {text[:10000]}
    """
    
    return make_ai_request([
        {"role": "system", "content": "You are an expert at summarizing information."},
        {"role": "user", "content": prompt}
    ])

def generate_practice_questions(text, doc_type):
    """Generate questions appropriate for document type"""
    prompt = f"""
    Create 8 {doc_type}-appropriate practice questions including:
    - Multiple choice (with explanations)
    - Short answer
    - True/false
    - 2-3 application questions
    
    Return JSON with array of questions under "questions" key, each with:
    "question", "type", "answer", "options", "difficulty", "explanation"
    
    Content:
    {text[:10000]}
    """
    
    response = make_ai_request([
        {"role": "system", "content": "You create excellent educational questions."},
        {"role": "user", "content": prompt}
    ])
    return response['questions']

def generate_appropriate_content(text, doc_type):
    """Generate only relevant content based on document type"""
    content_types = determine_content_types(doc_type)
    results = {}
    
    if 'summary' in content_types:
        results['summary'] = generate_summary(text, doc_type)
    
    if 'flashcards' in content_types:
        results['flashcards'] = generate_flashcards(text, doc_type)
    
    # Add other content types similarly
    if 'questions' in content_types:
        results['questions'] = generate_practice_questions(text, doc_type)

    if 'study_guide' in content_types:
        results['study_guide'] = generate_study_guide(text, doc_type)

    return results

