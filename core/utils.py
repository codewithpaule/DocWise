import os
import magic
import pdfplumber
from docx import Document as DocxDocument
from django.core.exceptions import ValidationError
from io import BytesIO

def get_file_type(file):
    """Get file type using python-magic and fallback to extension"""
    try:
        # First try to detect using magic
        mime = magic.Magic(mime=True)
        initial_pos = file.tell()
        file_type = mime.from_buffer(file.read(1024))
        file.seek(initial_pos)  # Reset file pointer
        
        # Map MIME types to our internal types
        type_mapping = {
            'application/pdf': 'pdf',
            'application/vnd.openxmlformats-officedocument.wordprocessingml.document': 'docx',
            'application/msword': 'doc',  # Older .doc format
            'text/plain': 'txt',
            'application/octet-stream': check_by_extension(file.name)  # Fallback
        }
        
        return type_mapping.get(file_type, 'unknown')
    except Exception as e:
        print(f"Error detecting file type with magic: {str(e)}")
        return check_by_extension(file.name)

def check_by_extension(filename):
    """Fallback check by file extension"""
    ext = filename.split('.')[-1].lower()
    if ext in ['pdf', 'doc', 'docx', 'txt']:
        return ext
    return 'unknown'

def validate_file(file):
    """More lenient validation"""
    max_size = 20 * 1024 * 1024  # 20MB
    if file.size > max_size:
        raise ValidationError("File too large (max 20MB)")
    
    # Check by extension
    valid_extensions = ['.pdf', '.doc', '.docx', '.txt']
    ext = os.path.splitext(file.name)[1].lower()
    if ext not in valid_extensions:
        raise ValidationError("Unsupported file extension. Please upload PDF, Word, or text files.")
    
    # Try to read the file to verify it's actually valid
    try:
        file_content = file.read()
        file.seek(0)  # Reset immediately after reading
        
        if ext == '.pdf':
            with pdfplumber.open(BytesIO(file_content)) as pdf:
                if not pdf.pages:
                    raise ValidationError("PDF appears to be empty or corrupted")
        elif ext in ['.docx', '.doc']:
            try:
                DocxDocument(BytesIO(file_content))
            except Exception as e:
                # Try a more lenient approach for Word docs
                if "not a Word file" in str(e):
                    print(f"Warning: Strict docx validation failed, but may still be valid: {e}")
                else:
                    raise
    except Exception as e:
        raise ValidationError(f"File validation failed: {str(e)}")

def extract_pdf_text(file_path):
    """Extract text from PDF with error handling"""
    text = ''
    try:
        with pdfplumber.open(file_path) as pdf:
            for page in pdf.pages:
                text += page.extract_text() or '' + '\n'
        return text
    except Exception as e:
        raise ValueError(f"PDF extraction error: {str(e)}")

def extract_docx_text(file_path):
    """Extract text from Word document"""
    try:
        doc = DocxDocument(file_path)
        return '\n'.join([para.text for para in doc.paragraphs if para.text])
    except Exception as e:
        raise ValueError(f"Word document extraction error: {str(e)}")

def extract_text_from_file(file_path):
    """Improved with better error handling"""
    try:
        file_type = file_path.split('.')[-1].lower()
        if file_type == 'pdf':
            text = extract_pdf_text(file_path)
        elif file_type == 'docx':
            text = extract_docx_text(file_path)
        elif file_type == 'txt':
            with open(file_path, 'r', encoding='utf-8') as f:
                text = f.read()
        else:
            raise ValueError("Unsupported file type")
        
        if not text or len(text.strip()) < 50:  # Minimum 50 characters
            raise ValueError("Extracted text is too short or empty")
        
        return text[:15000]  # Limit to first 15k characters for API
    
    except Exception as e:
        print(f"Text extraction error for {file_path}: {str(e)}")  # Debug
        raise ValueError(f"Text extraction failed: {str(e)}")  
