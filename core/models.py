from django.db import models
import uuid
from django.core.exceptions import ValidationError

class Document(models.Model):
    MATERIAL_TYPE_CHOICES = [
        ('general', 'General Study Material'),
        ('lecture', 'Lecture Notes'),
        ('textbook', 'Textbook Chapter'),
        ('research', 'Research Paper'),
        ('other', 'Other'),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    file = models.FileField(upload_to='documents/')
    original_filename = models.CharField(max_length=255)
    file_type = models.CharField(max_length=10)
    file_size = models.IntegerField()
    upload_date = models.DateTimeField(auto_now_add=True)
    session_key = models.CharField(max_length=40, blank=True, null=True)
    extracted_text = models.TextField(blank=True, null=True)
    material_type = models.CharField(
        max_length=20, 
        choices=MATERIAL_TYPE_CHOICES, 
        default='general'
    )
    topic = models.CharField(max_length=200, blank=True, null=True)
    status = models.CharField(
        max_length=20, 
        default='uploaded',
        choices=[
            ('uploaded', 'Uploaded'),
            ('processing', 'Processing'),
            ('complete', 'Complete'),
            ('failed', 'Failed')
        ]
    )
    error_message = models.TextField(blank=True, null=True)

    def __str__(self):
        return self.original_filename

    class Meta:
        ordering = ['-upload_date']

class GeneratedContent(models.Model):
    CONTENT_TYPE_CHOICES = [
        ('summary', 'Document Summary'),
        ('flashcards', 'Flashcards'),
        ('questions', 'Practice Questions'),
        ('study_guide', 'Study Guide'),
        ('research_enhancements', 'Research Enhancements'),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    document = models.ForeignKey(
        Document, 
        on_delete=models.CASCADE,
        related_name='generated_contents'
    )
    content_type = models.CharField(
        max_length=21, 
        choices=CONTENT_TYPE_CHOICES
    )
    content = models.JSONField()
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.document.original_filename} - {self.get_content_type_display()}"
    
    def clean(self):
        """Validate content structure based on type"""
        super().clean()
        
        if self.content_type == 'flashcards' and 'cards' not in self.content:
            raise ValidationError("Flashcards content must have 'cards' key")
            
        if self.content_type == 'questions' and 'questions' not in self.content:
            raise ValidationError("Questions content must have 'questions' key")

        def get_spaced_repetition_schedule(self):
            if self.content_type == 'flashcards':
                return [
                    {'interval': '1 hour', 'label': 'Later today'},
                    {'interval': '1 day', 'label': 'Tomorrow'},
                    {'interval': '3 days', 'label': 'In 3 days'},
                    {'interval': '1 week', 'label': 'In a week'},
                    {'interval': '2 weeks', 'label': 'In 2 weeks'}
                ]
            return []

    class Meta:
        ordering = ['created_at']
        unique_together = ['document', 'content_type']

class DownloadableContent(models.Model):
    CONTENT_TYPE_CHOICES = [
        ('docx', 'Microsoft Word'),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    document = models.ForeignKey(
        Document, 
        on_delete=models.CASCADE,
        related_name='downloads'
    )
    content_type = models.CharField(
        max_length=10,
        choices=CONTENT_TYPE_CHOICES
    )
    file = models.FileField(upload_to='downloads/')
    file_name = models.CharField(max_length=255)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.document.original_filename} - {self.content_type}"

    class Meta:
        ordering = ['created_at']
        unique_together = ['document', 'content_type']