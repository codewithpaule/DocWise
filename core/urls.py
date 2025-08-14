from django.urls import path
from . import views
from django.conf import settings
from django.conf.urls.static import static

from django.urls import path
from . import views

urlpatterns = [
    path('', views.index, name='index'),
    path('about/', views.about, name='about'),
    path('upload/', views.upload, name='upload'),
    path('processing/<uuid:doc_id>/', views.processing, name='processing'),
    path('generate/<uuid:doc_id>/', views.generate_content, name='generate_content'),
    path('results/<uuid:doc_id>/', views.results, name='results'),
    path('download/<uuid:doc_id>/<str:file_type>/', views.download_file, name='download_file'),
] + static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)