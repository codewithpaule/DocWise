// File Upload Handling
document.addEventListener('DOMContentLoaded', function() {
    const dropArea = document.getElementById('dropArea');
    const fileInput = document.getElementById('fileInput');
    const browseBtn = document.getElementById('browseBtn');
    const fileInfo = document.getElementById('fileInfo');
    const fileName = document.getElementById('fileName');
    const fileSize = document.getElementById('fileSize');
    const removeFile = document.getElementById('removeFile');
    const uploadForm = document.getElementById('uploadForm');
    
    // Prevent default drag behaviors
    ['dragenter', 'dragover', 'dragleave', 'drop'].forEach(eventName => {
        dropArea.addEventListener(eventName, preventDefaults, false);
    });
    
    function preventDefaults(e) {
        e.preventDefault();
        e.stopPropagation();
    }
    
    // Highlight drop area when item is dragged over it
    ['dragenter', 'dragover'].forEach(eventName => {
        dropArea.addEventListener(eventName, highlight, false);
    });
    
    ['dragleave', 'drop'].forEach(eventName => {
        dropArea.addEventListener(eventName, unhighlight, false);
    });
    
    function highlight() {
        dropArea.classList.add('border-primary');
        dropArea.style.backgroundColor = '#f0f7ff';
    }
    
    function unhighlight() {
        dropArea.classList.remove('border-primary');
        dropArea.style.backgroundColor = '#f8f9fa';
    }
    
    // Handle dropped files
    dropArea.addEventListener('drop', handleDrop, false);
    
    function handleDrop(e) {
        const dt = e.dataTransfer;
        const files = dt.files;
        handleFiles(files);
    }
    
    // Handle file selection via button
    browseBtn.addEventListener('click', () => fileInput.click());
    
    fileInput.addEventListener('change', function() {
        if (this.files.length > 0) {
            handleFiles(this.files);
        }
    });
    
    function handleFiles(files) {
        if (files.length > 0) {
            const file = files[0];
            displayFileInfo(file);
            // Update the file input with the dropped file
            const dataTransfer = new DataTransfer();
            dataTransfer.items.add(file);
            fileInput.files = dataTransfer.files;
        }
    }
    
    function displayFileInfo(file) {
        fileName.textContent = file.name;
        fileSize.textContent = formatFileSize(file.size);
        fileInfo.classList.remove('d-none');
    }
    
    function formatFileSize(bytes) {
        if (bytes === 0) return '0 Bytes';
        const k = 1024;
        const sizes = ['Bytes', 'KB', 'MB', 'GB'];
        const i = Math.floor(Math.log(bytes) / Math.log(k));
        return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i];
    }
    
    // Remove file
    removeFile.addEventListener('click', function(e) {
        e.preventDefault();
        fileInput.value = '';
        fileInfo.classList.add('d-none');
    });
    
    // Form submission
    if (uploadForm) {
        uploadForm.addEventListener('submit', function(e) {
            // Validate file is selected
            if (fileInput.files.length === 0) {
                e.preventDefault();
                alert('Please select a file first');
                return false;
            }
            return true;
        });
    }
});

// Processing page functionality
if (document.getElementById('statusMessage')) {
    const docId = window.location.pathname.split('/')[2];
    const statusElement = document.getElementById('statusMessage');
    const progressBar = document.getElementById('progressBar');
    
    // Status messages
    const statusMessages = [
        "📄 Uploading your document...",
        "🔍 Analyzing file type and size...",
        "📖 Extracting text from your document...",
        "🧠 Reading and understanding content...",
        "❓ Generating flashcards and questions...",
        "📝 Creating comprehensive summary...",
        "✨ Perfecting responses and formatting...",
        "✅ Your study materials are ready!"
    ];
    
    let currentStep = 0;
    
    // Start content generation
    fetch(`/generate/${docId}/`, {
        method: 'POST',
        headers: {
            'X-CSRFToken': getCookie('csrftoken'),
            'Content-Type': 'application/json'
        },
        body: JSON.stringify({})
    }).then(response => response.json())
      .then(data => {
        if (data.redirect) {
            // Update progress until redirect
            updateProgress();
        }
    });
    
    function updateProgress() {
        if (currentStep < statusMessages.length - 1) {
            currentStep++;
            statusElement.textContent = statusMessages[currentStep];
            progressBar.style.width = `${(currentStep / (statusMessages.length - 1)) * 100}%`;
            
            // Update step visualization
            if (currentStep < 6) {
                document.querySelectorAll('.step').forEach((step, index) => {
                    if (index <= currentStep) {
                        step.classList.add('active');
                    } else {
                        step.classList.remove('active');
                    }
                });
            }
            
            // Continue progress until done
            const delay = 1000 + Math.random() * 2000;
            setTimeout(updateProgress, delay);
        } else {
            // Redirect to results page when done
            setTimeout(() => {
                window.location.href = `/results/${docId}`;
            }, 1500);
        }
    }
    
    // Helper function to get CSRF token
    function getCookie(name) {
        let cookieValue = null;
        if (document.cookie && document.cookie !== '') {
            const cookies = document.cookie.split(';');
            for (let i = 0; i < cookies.length; i++) {
                const cookie = cookies[i].trim();
                if (cookie.substring(0, name.length + 1) === (name + '=')) {
                    cookieValue = decodeURIComponent(cookie.substring(name.length + 1));
                    break;
                }
            }
        }
        return cookieValue;
    }
}