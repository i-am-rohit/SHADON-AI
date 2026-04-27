"""
URL configuration for shadon_django project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/6.0/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.urls import path
from django.conf import settings
from django.conf.urls.static import static
from core import views_v2

urlpatterns = [
    # Enhanced endpoints (v2 - uses v4 engines internally)
    path('', views_v2.root_v2),
    path('health/', views_v2.health_v2),
    path('v2/', views_v2.root_v2),
    path('v2/health/', views_v2.health_v2),
    path('v2/chat/', views_v2.chat_v2),
    path('v2/chat/stream/', views_v2.chat_stream_v2),
    path('v2/upload/', views_v2.upload_document_v2),
    path('v2/memory/', views_v2.get_memory),
    path('v2/memory/add/', views_v2.add_memory),
    path('v2/memory/clear/', views_v2.clear_memory_v2),
    path('v2/voice/transcribe/', views_v2.transcribe_voice_v2),
    path('v2/knowledge/status/', views_v2.knowledge_status_v2),
    path('v2/knowledge/retrieve/', views_v2.retrieve_context_v2),
    path('v2/system/stats/', views_v2.system_stats_v2),
]

if settings.DEBUG:
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)
