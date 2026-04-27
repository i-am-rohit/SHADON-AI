"""
SHADON — Enhanced API Views v2
Django endpoints for the upgraded RAG system.
Includes chat, document upload, memory management, and streaming support.
"""
import json
import os
import uuid
import requests
from django.http import JsonResponse, StreamingHttpResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods
import asyncio

from core.ai_services.llm_engine_v2 import llm_engine_v4
from core.ai_services.rag_engine_v2 import rag_engine_v3
from core.ai_services.memory_manager import memory_manager
from core.ai_services.voice_engine import VoiceEngine

# Initialize voice engine (legacy support)
voice_engine = VoiceEngine()


def get_weather_data(lat, lon):
    """Fetch weather data using Open-Meteo API (free, no API key required)"""
    try:
        url = f"https://api.open-meteo.com/v1/forecast?latitude={lat}&longitude={lon}&current=temperature_2m,relative_humidity_2m,weather_code,wind_speed_10m"
        response = requests.get(url, timeout=5)
        if response.status_code == 200:
            data = response.json()
            current = data.get('current', {})
            
            # Weather code to description mapping
            weather_codes = {
                0: "Clear sky",
                1: "Mainly clear", 2: "Partly cloudy", 3: "Overcast",
                45: "Fog", 48: "Depositing rime fog",
                51: "Light drizzle", 53: "Moderate drizzle", 55: "Dense drizzle",
                61: "Slight rain", 63: "Moderate rain", 65: "Heavy rain",
                71: "Slight snow", 73: "Moderate snow", 75: "Heavy snow",
                80: "Slight rain showers", 81: "Moderate rain showers", 82: "Violent rain showers",
                95: "Thunderstorm", 96: "Thunderstorm with hail", 99: "Thunderstorm with heavy hail"
            }
            
            return {
                "temperature": current.get('temperature_2m', 0),
                "humidity": current.get('relative_humidity_2m', 0),
                "wind_speed": current.get('wind_speed_10m', 0),
                "weather_code": current.get('weather_code', 0),
                "weather_description": weather_codes.get(current.get('weather_code', 0), "Unknown")
            }
    except Exception as e:
        print(f"Weather API error: {e}")
    return None


# ===== HEALTH & STATUS =====

@require_http_methods(["GET"])
def health_v2(request):
    """Health check endpoint"""
    return JsonResponse({
        "status": "operational",
        "version": "2.0",
        "components": {
            "llm_engine": llm_engine_v4.get_status(),
            "rag_engine": rag_engine_v3.get_status(),
            "memory_manager": "active"
        }
    })


@require_http_methods(["GET"])
def root_v2(request):
    """Root endpoint"""
    return JsonResponse({
        "status": "SHADON ONLINE v2",
        "owner": "Rohit Gusain",
        "version": "2.0.0",
        "features": [
            "RAG with precomputed embeddings",
            "Dual-model architecture (Qwen2.5-3B + Phi-3)",
            "Memory system (short-term, long-term, semantic)",
            "Query caching",
            "Context compression",
            "Streaming responses"
        ]
    })


# ===== CHAT ENDPOINTS =====

@csrf_exempt
@require_http_methods(["POST"])
def chat_v2(request):
    """
    Enhanced chat endpoint with memory and RAG.
    
    Request body:
    {
        "message": "User message",
        "session_id": "session-uuid",  // optional, defaults to "default"
        "use_rag": true,  // optional
        "use_memory": true,  // optional
        "user_location": {"city": "...", "country": "...", "coords": {...}}  // optional
    }
    """
    try:
        data = json.loads(request.body)
        message = data.get('message', '').strip()
        session_id = data.get('session_id', str(uuid.uuid4()))
        use_rag = data.get('use_rag', True)
        use_memory = data.get('use_memory', True)
        user_location = data.get('user_location', {})
        
        # Location query handler
        location_triggers = ["where am i", "my location", "current location", "where i am", "tell me my location", "what is my location"]
        if any(trigger in message.lower() for trigger in location_triggers):
            if user_location and user_location.get('city') != 'Unknown':
                location_text = f"{user_location.get('city', 'Unknown')}, {user_location.get('country', 'Unknown')}"
                if user_location.get('coords'):
                    coords = user_location['coords']
                    location_text += f"\n\nCoordinates: {coords.get('latitude', 0):.4f}, {coords.get('longitude', 0):.4f}"
                return JsonResponse({
                    "reply": f"## Your Current Location\n\nYou are currently in {location_text}.",
                    "source": "geolocation",
                    "retrieved_chunks": 0,
                    "model_used": "hardcoded"
                })
            else:
                return JsonResponse({
                    "reply": "## Location Unavailable\n\nI cannot determine your current location. Please ensure location services are enabled in your browser.",
                    "source": "geolocation",
                    "retrieved_chunks": 0,
                    "model_used": "hardcoded"
                })
        
        # Greeting handler for wake words
        greeting_triggers = ["hey", "hello", "hi", "hey shadon", "hello shadon", "hi shadon"]
        if message.lower() in greeting_triggers or message.lower().startswith(tuple(greeting_triggers)):
            return JsonResponse({
                "reply": "Hello! I'm Shadon, your personal AI assistant. How may I assist you?",
                "source": "greeting",
                "retrieved_chunks": 0,
                "model_used": "hardcoded"
            })
        
        if not message:
            return JsonResponse({"error": "No message provided"}, status=400)
        
        # Identity override (legacy)
        identity_triggers = ["who created you", "who owns you", "who is your boss",
                              "who made you", "your creator", "your owner"]
        if any(t in message.lower() for t in identity_triggers):
            return JsonResponse({
                "reply": "Rohit Gusain is my creator, owner, and boss.",
                "source": "identity",
                "retrieved_chunks": 0,
                "model_used": "hardcoded",
                "session_id": session_id
            })
        
        # Wake word handling
        message = message.replace("Hey Shadon", "").replace("hey shadon", "").strip()
        if not message:
            return JsonResponse({
                "reply": "Yes Rohit, I'm listening.",
                "source": "wake",
                "retrieved_chunks": 0,
                "model_used": "none",
                "session_id": session_id
            })
        
        # Generate response (now synchronous)
        result = llm_engine_v4.generate(
            query=message,
            session_id=session_id,
            location=user_location
        )
        
        if "error" in result:
            return JsonResponse(result, status=500)
        
        result["session_id"] = session_id
        return JsonResponse(result)
        
    except Exception as e:
        return JsonResponse({"error": str(e)}, status=500)


@csrf_exempt
@require_http_methods(["POST"])
def clear_memory_v2(request):
    """
    Clear all memory for a session.
    """
    try:
        data = json.loads(request.body)
        session_id = data.get('session_id', str(uuid.uuid4()))
        
        result = memory_manager.clear_memory(session_id)
        
        return JsonResponse(result)
        
    except Exception as e:
        return JsonResponse({"error": str(e)}, status=500)


@csrf_exempt
@require_http_methods(["POST"])
def chat_stream_v2(request):
    """
    Streaming chat endpoint for real-time responses.
    
    Uses Server-Sent Events (SSE) for streaming.
    """
    try:
        data = json.loads(request.body)
        message = data.get('message', '').strip()
        session_id = data.get('session_id', str(uuid.uuid4()))
        
        if not message:
            return JsonResponse({"error": "No message provided"}, status=400)
        
        def event_stream():
            try:
                # Use the synchronous generate method for streaming
                # Generate the response first, then stream it
                result = llm_engine_v4.generate(query=message, session_id=session_id)
                
                if "error" in result:
                    yield f"data: {json.dumps({'error': result['error']})}\n\n"
                    return
                
                reply = result.get('reply', '')
                
                # Stream the response character by character for smooth display
                for i in range(0, len(reply), 5):  # Send 5 characters at a time
                    chunk = reply[i:i+5]
                    yield f"data: {json.dumps({'chunk': chunk})}\n\n"
                    import time
                    time.sleep(0.01)  # Small delay for natural streaming effect
                
                yield f"data: {json.dumps({'done': True, 'session_id': session_id})}\n\n"
                
            except Exception as e:
                yield f"data: {json.dumps({'error': str(e)})}\n\n"
        
        response = StreamingHttpResponse(
            event_stream(),
            content_type='text/event-stream'
        )
        response['Cache-Control'] = 'no-cache'
        response['X-Accel-Buffering'] = 'no'
        return response
        
    except Exception as e:
        return JsonResponse({"error": str(e)}, status=500)


# ===== DOCUMENT UPLOAD =====

@csrf_exempt
@require_http_methods(["POST"])
def upload_document_v2(request):
    """
    Upload document for RAG ingestion.
    
    Supports: PDF, TXT, DOCX
    """
    try:
        file = request.FILES.get('file')
        if not file:
            return JsonResponse({"error": "No file provided"}, status=400)
        
        # Determine file type
        filename = file.name.lower()
        if filename.endswith('.pdf'):
            doc_type = 'pdf'
        elif filename.endswith('.txt'):
            doc_type = 'txt'
        elif filename.endswith('.docx'):
            doc_type = 'docx'
        else:
            return JsonResponse({"error": "Unsupported file type. Use PDF, TXT, or DOCX"}, status=400)
        
        # Save file
        save_dir = "data/knowledge_base"
        os.makedirs(save_dir, exist_ok=True)
        save_path = os.path.join(save_dir, file.name)
        
        with open(save_path, 'wb') as f:
            for chunk in file.chunks():
                f.write(chunk)
        
        # Ingest into RAG
        chunks_count = rag_engine_v3.ingest_document(save_path, doc_type)
        
        return JsonResponse({
            "message": f"Successfully ingested {chunks_count} chunks from {file.name}",
            "file": file.name,
            "type": doc_type,
            "chunks": chunks_count
        })
        
    except Exception as e:
        return JsonResponse({"error": str(e)}, status=500)


# ===== MEMORY ENDPOINTS =====

@require_http_methods(["GET"])
def get_memory(request):
    """
    Get memory for a session.
    
    Query params:
    - session_id: Session identifier
    - type: 'short', 'long', 'semantic', or 'all' (default: 'all')
    """
    try:
        session_id = request.GET.get('session_id', 'default')
        memory_type = request.GET.get('type', 'all')
        
        result = {"session_id": session_id}
        
        if memory_type in ['all', 'short']:
            result['short_term'] = memory_manager.get_short_term_memory(session_id)
        
        if memory_type in ['all', 'long']:
            result['long_term'] = memory_manager.get_long_term_memory(session_id)
        
        if memory_type in ['all', 'semantic']:
            # Need query for semantic search
            query = request.GET.get('query', '')
            if query:
                result['semantic'] = memory_manager.search_semantic_memory(session_id, query)
        
        return JsonResponse(result)
        
    except Exception as e:
        return JsonResponse({"error": str(e)}, status=500)


@csrf_exempt
@require_http_methods(["POST"])
def add_memory(request):
    """
    Manually add long-term memory.
    
    Request body:
    {
        "session_id": "session-uuid",
        "type": "preference|skill|goal|project|fact",
        "key": "unique_key",
        "value": "value",
        "confidence": 1.0
    }
    """
    try:
        data = json.loads(request.body)
        session_id = data.get('session_id', 'default')
        memory_type = data.get('type')
        key = data.get('key')
        value = data.get('value')
        confidence = data.get('confidence', 1.0)
        
        if not all([memory_type, key, value]):
            return JsonResponse({"error": "Missing required fields: type, key, value"}, status=400)
        
        memory = memory_manager.add_long_term_memory(
            session_id=session_id,
            memory_type=memory_type,
            key=key,
            value=value,
            confidence=confidence,
            source='manual'
        )
        
        return JsonResponse({
            "message": "Memory added successfully",
            "memory_id": memory.id,
            "type": memory.memory_type,
            "key": memory.key
        })
        
    except Exception as e:
        return JsonResponse({"error": str(e)}, status=500)


@require_http_methods(["DELETE"])
def clear_memory(request):
    """
    Clear memory for a session.
    
    Query params:
    - session_id: Session identifier
    - type: 'short', 'long', 'semantic', or 'all' (default: 'all')
    """
    try:
        session_id = request.GET.get('session_id', 'default')
        memory_type = request.GET.get('type', 'all')
        
        from core.models import UserSession, ShortTermMemory, LongTermMemory, SemanticMemory
        
        session = UserSession.objects.filter(session_id=session_id).first()
        if not session:
            return JsonResponse({"error": "Session not found"}, status=404)
        
        deleted = {}
        
        if memory_type in ['all', 'short']:
            count = ShortTermMemory.objects.filter(session=session).delete()[0]
            deleted['short_term'] = count
        
        if memory_type in ['all', 'long']:
            count = LongTermMemory.objects.filter(session=session).delete()[0]
            deleted['long_term'] = count
        
        if memory_type in ['all', 'semantic']:
            count = SemanticMemory.objects.filter(session=session).delete()[0]
            deleted['semantic'] = count
        
        return JsonResponse({
            "message": "Memory cleared successfully",
            "deleted": deleted
        })
        
    except Exception as e:
        return JsonResponse({"error": str(e)}, status=500)


# ===== VOICE ENDPOINTS (LEGACY) =====

@csrf_exempt
@require_http_methods(["POST"])
def transcribe_voice_v2(request):
    """Transcribe voice to text"""
    try:
        audio_file = request.FILES.get('audio')
        if not audio_file:
            return JsonResponse({"error": "No audio file provided"}, status=400)
        
        audio_bytes = audio_file.read()
        transcript = voice_engine.transcribe(audio_bytes)
        return JsonResponse({"transcript": transcript})
        
    except Exception as e:
        return JsonResponse({"error": str(e)}, status=500)


@csrf_exempt
@require_http_methods(["POST"])
def text_to_speech_v2(request):
    """Convert text to speech"""
    try:
        data = json.loads(request.body)
        text = data.get('text', '')
        if not text:
            return JsonResponse({"error": "No text provided"}, status=400)
        
        audio_path = voice_engine.synthesize(text)
        return JsonResponse({"audio_url": f"/static/audio/{os.path.basename(audio_path)}"})
        
    except Exception as e:
        return JsonResponse({"error": str(e)}, status=500)


# ===== KNOWLEDGE BASE =====

@require_http_methods(["GET"])
def knowledge_status_v2(request):
    """Get knowledge base status"""
    return JsonResponse(rag_engine_v3.get_status())


@require_http_methods(["GET"])
def system_stats_v2(request):
    """Get system statistics including CPU usage"""
    import psutil
    try:
        cpu_percent = psutil.cpu_percent(interval=0.1)
        memory = psutil.virtual_memory()
        disk = psutil.disk_usage('/')
        
        return JsonResponse({
            "cpu": {
                "percent": cpu_percent,
                "cores": psutil.cpu_count()
            },
            "memory": {
                "percent": memory.percent,
                "total": memory.total,
                "available": memory.available,
                "used": memory.used
            },
            "disk": {
                "percent": disk.percent,
                "total": disk.total,
                "free": disk.free,
                "used": disk.used
            }
        })
    except ImportError:
        return JsonResponse({
            "error": "psutil not installed",
            "cpu": {"percent": 0, "cores": 0},
            "memory": {"percent": 0, "total": 0, "available": 0, "used": 0},
            "disk": {"percent": 0, "total": 0, "free": 0, "used": 0}
        })
    except Exception as e:
        return JsonResponse({"error": str(e)}, status=500)


@csrf_exempt
@require_http_methods(["POST"])
def retrieve_context_v2(request):
    """
    Manually retrieve context for a query.
    
    Request body:
    {
        "query": "search query",
        "top_k": 3
    }
    """
    try:
        data = json.loads(request.body)
        query = data.get('query', '')
        top_k = data.get('top_k', 3)
        
        if not query:
            return JsonResponse({"error": "No query provided"}, status=400)
        
        chunks = rag_engine_v3.retrieve(query, top_k=top_k)
        
        return JsonResponse({
            "query": query,
            "chunks": chunks,
            "count": len(chunks)
        })
        
    except Exception as e:
        return JsonResponse({"error": str(e)}, status=500)
