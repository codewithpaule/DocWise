import os
import uuid
from django.shortcuts import render, redirect
from django.http import JsonResponse, HttpResponse
from django.views.decorators.csrf import csrf_exempt
from django.conf import settings
from io import BytesIO
from docx import Document as DocxDocument
from docx.shared import Pt
from docx.enum.text import WD_PARAGRAPH_ALIGNMENT
from .models import Document, GeneratedContent, DownloadableContent
from .openai_utils import (
    detect_document_topic,
    generate_document_appropriate_content
)
from .utils import (
    get_file_type,
    validate_file,
    extract_text_from_file
)

def index(request):
    return render(request, 'index.html')

def about(request):
    return render(request, 'about.html')

def upload(request):
    if request.method == 'POST' and request.FILES.get('file'):
        try:
            uploaded_file = request.FILES['file']
            material_type = request.POST.get('material_type', 'general')
            
            # Validate file before processing
            validate_file(uploaded_file)
            
            doc = Document(
                original_filename=uploaded_file.name,
                file_type=get_file_type(uploaded_file),
                file_size=uploaded_file.size,
                session_key=request.session.session_key,
                material_type=material_type
            )
            doc.file.save(uploaded_file.name, uploaded_file)
            doc.save()
            
            # Extract and process text
            text = extract_text_from_file(doc.file.path)
            doc.extracted_text = text
            
            # Detect document topic
            topic = detect_document_topic(text[:5000])
            doc.topic = topic
            doc.save()
            
            return redirect('processing', doc_id=str(doc.id))
            
        except Exception as e:
            error_msg = f"Upload failed: {str(e)}"
            return render(request, 'upload.html', {'error': error_msg})
    
    return render(request, 'upload.html')

def processing(request, doc_id):
    doc = Document.objects.get(id=doc_id)
    return render(request, 'processing.html', {'doc_id': doc_id})

@csrf_exempt
def generate_content(request, doc_id):
    if request.method == 'POST':
        try:
            doc = Document.objects.get(id=doc_id)
            
            # Delete any existing generated content first
            GeneratedContent.objects.filter(document=doc).delete()
            
            # Generate and save content
            contents = generate_document_appropriate_content(
                doc.extracted_text, 
                doc.material_type
            )
            
            for content_type, content in contents.items():
                GeneratedContent.objects.update_or_create(
                    document=doc,
                    content_type=content_type,
                    defaults={'content': content}
                )
            
            # Generate downloadable Word document
            try:
                generate_word_document(doc, doc.material_type)
            except Exception as e:
                print(f"Word document generation failed: {str(e)}")
            
            doc.status = 'complete'
            doc.save()
            
            return JsonResponse({
                'status': 'success', 
                'redirect': f'/results/{doc_id}'
            })
            
        except Exception as e:
            error_msg = str(e)
            print(f"Generation failed: {error_msg}")
            doc.status = 'failed'
            doc.error_message = error_msg
            doc.save()
            return JsonResponse({
                'status': 'error',
                'message': error_msg
            }, status=500)
    
    return JsonResponse({'status': 'error'}, status=400)

def generate_word_document(doc, doc_type):
    """Generate professionally styled Word document"""
    document = DocxDocument()
    
    # Add title with styling
    title = document.add_heading(level=1)
    title_run = title.add_run(f"{doc.topic or 'Study Materials'} - {doc.get_material_type_display()}")
    title_run.font.size = Pt(18)
    title_run.bold = True
    
    # Add document content based on type
    if doc_type == 'research':
        add_research_content(document, doc)
    else:
        add_study_content(document, doc)
    
    # Save to BytesIO
    output = BytesIO()
    document.save(output)
    output.seek(0)
    
    # Save downloadable content
    docx_download = DownloadableContent(
        document=doc,
        content_type='docx',
        file_name=f"{doc.topic or 'materials'}_{doc.id}.docx"
    )
    docx_download.file.save(docx_download.file_name, output)
    docx_download.save()

def add_research_content(document, doc):
    """Add research-specific content to Word doc"""
    enhancements = GeneratedContent.objects.filter(
        document=doc, 
        content_type='research_enhancements'
    ).first().content
    
    # Add sections with proper styling
    sections = [
        ('Key Strengths', enhancements['strengths']),
        ('Methodological Improvements', enhancements['improvements']),
        ('Future Research Directions', enhancements['future_directions']),
        ('Publication Recommendations', enhancements['publication_recommendations'])
    ]
    
    for title, items in sections:
        heading = document.add_heading(title, level=2)
        heading.style.font.size = Pt(14)
        
        for item in items:
            para = document.add_paragraph(item, style='List Bullet')
            para.style.font.size = Pt(12)

def add_study_content(document, doc):
    """Add study content to Word doc with full content"""
    # Add summary section with full content
    summary = GeneratedContent.objects.filter(
        document=doc,
        content_type='summary'
    ).first().content
    
    document.add_heading('Summary', level=2)
    document.add_paragraph("Overview:")
    document.add_paragraph(summary['overview'])
    
    document.add_heading('Key Points', level=3)
    for point in summary['key_points']:
        document.add_paragraph(point, style='List Bullet')
    
    document.add_heading('Key Terms', level=3)
    for term in summary['key_terms']:
        document.add_paragraph(term, style='List Bullet')
    
    # Add flashcards with full content
    if flashcards := GeneratedContent.objects.filter(
        document=doc,
        content_type='flashcards'
    ).first():
        document.add_heading('Flashcards', level=2)
        for i, card in enumerate(flashcards.content['cards'], 1):
            document.add_heading(f"Card {i}", level=3)
            document.add_paragraph(f"Question: {card['question']}")
            document.add_paragraph(f"Answer: {card['answer']}")
            document.add_paragraph(f"Category: {card['category']} | Difficulty: {card['difficulty']}")
    
    # Add questions with full content
    if questions := GeneratedContent.objects.filter(
        document=doc,
        content_type='questions'
    ).first():
        document.add_heading('Practice Questions', level=2)
        for i, question in enumerate(questions.content['questions'], 1):
            document.add_heading(f"Question {i}", level=3)
            document.add_paragraph(question['question'])
            if question['type'] == 'multiple_choice':
                document.add_paragraph("Options:")
                for option in question['options']:
                    document.add_paragraph(option, style='List Bullet')
            document.add_paragraph(f"Answer: {question['answer']}")
            if question.get('explanation'):
                document.add_paragraph(f"Explanation: {question['explanation']}")


def results(request, doc_id):
    doc = Document.objects.get(id=doc_id)
    
    # Get context-aware display name
    topic_display = doc.topic if doc.topic else ""
    material_type_display = (
        f"{topic_display} ({doc.get_material_type_display()})" 
        if topic_display 
        else doc.get_material_type_display()
    )
    
    # Get all generated content
    contents = {
        gc.content_type: gc 
        for gc in GeneratedContent.objects.filter(document=doc)
    }
    
    # Check for Word document download
    downloads = {
        'docx': DownloadableContent.objects.filter(
            document=doc, 
            content_type='docx'
        ).first(),
    }
    
    return render(request, 'results.html', {
        'doc': doc,
        'contents': contents,
        'downloads': downloads,
        'material_type_display': material_type_display
    })

def download_file(request, doc_id, file_type):
    doc = Document.objects.get(id=doc_id)
    download = DownloadableContent.objects.filter(
        document=doc, 
        content_type=file_type
    ).first()
    
    if download:
        response = HttpResponse(
            download.file.read(), 
            content_type=f'application/{file_type}'
        )
        response['Content-Disposition'] = f'attachment; filename="{download.file_name}"'
        return response
    
    return HttpResponse("File not found", status=404)