# Shadon AI – Personal Voice Assistant with RAG

**Shadon** is a production-ready AI voice assistant with Retrieval-Augmented Generation (RAG), memory management, dual-model architecture, and real-time tool integration. Built for personal productivity and intelligent automation.

---

## 🚀 Features

### Core Capabilities
- **Voice + Text Interaction**: Wake word detection ("Hey Shadon"), speech-to-text, text-to-speech
- **RAG Pipeline**: Context-aware responses using personal knowledge base
- **Memory System**: Short-term chat history + long-term fact storage
- **Dual-Model Architecture**: Qwen2.5-3B (complex) + Phi-3 (fallback) for optimal performance
- **Tool Calling**: Real-time Weather (Open-Meteo) + News (BBC RSS) APIs
- **Response Processing**: Validation, formatting, voice optimization, confidence scoring
- **Smart Routing**: Intent-based query routing for optimal model selection

### Advanced Features
- **Hybrid Search**: Semantic (FAISS) + keyword matching for better retrieval
- **Query Caching**: LRU cache for faster repeated queries
- **Context Compression**: Intelligent context reduction for token efficiency
- **Deduplication**: Prevents duplicate memory storage
- **Importance Scoring**: Smart fact extraction with confidence thresholds
- **Streaming Responses**: Real-time response streaming for better UX

---

## 🛠 Technology Stack

### Backend
- **Framework**: Django 6.0.4
- **AI Models**: Qwen2.5-3B, Phi-3 Mini (via Ollama)
- **RAG**: FAISS, Sentence-Transformers (all-MiniLM-L6-v2)
- **Database**: PostgreSQL (Django ORM)
- **Caching**: Redis (optional), LRU cache

### AI/ML
- **LLM Integration**: LangChain, Ollama
- **Vector Database**: FAISS
- **Embeddings**: Sentence-Transformers
- **Speech**: Faster Whisper (STT), pyttsx3 (TTS)
- **News**: BBC RSS feeds (feedparser)
- **Weather**: Open-Meteo API (free, no API key)

### Frontend
- **Framework**: React
- **Styling**: TailwindCSS
- **Icons**: Lucide
- **Components**: shadcn/ui

### DevOps
- **Containerization**: Docker
- **API Testing**: Postman
- **Version Control**: Git
- **Deployment**: AWS (ready)

---

## 🏗 Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                     Frontend (React)                        │
│              Chat UI + Voice Controls + Dashboard           │
└──────────────────────┬──────────────────────────────────────┘
                       │ HTTP/WebSocket
                       ▼
┌─────────────────────────────────────────────────────────────┐
│                   Django Backend (API Layer)                │
│   REST API Endpoints (/v2/chat, /v2/voice, etc.)          │
└──────────────────────┬──────────────────────────────────────┘
                       │
        ┌──────────────┼──────────────┐
        ▼              ▼              ▼
┌──────────────┐ ┌──────────────┐ ┌──────────────┐
│  LLM Engine  │ │  RAG Engine  │ │Memory Manager│
│   (v4)       │ │   (v3)       │ │   (v2)       │
└──────┬───────┘ └──────┬───────┘ └──────┬───────┘
       │                │                │
       ▼                ▼                ▼
┌──────────────┐ ┌──────────────┐ ┌──────────────┐
│Model Router  │ │ FAISS Index  │ │ PostgreSQL   │
│   (v2)       │ │+ Embeddings  │ │  Database    │
└──────┬───────┘ └──────────────┘ └──────────────┘
       │
       ▼
┌──────────────┐
│   Ollama     │
│  (Local LLM) │
└──────────────┘

External APIs:
- Open-Meteo (Weather)
- BBC RSS (News)
```

### Component Details

#### 1. LLM Engine v4
- Intent classification (weather, news, database, general)
- Tool calling with JSON-style definitions
- Multi-agent planning (Planner + Executor)
- Response validation and formatting
- Voice optimization for TTS
- Confidence scoring
- Follow-up suggestions

#### 2. RAG Engine v3
- Query optimization
- Hybrid search (semantic + keyword)
- FAISS + cosine fallback
- Result reranking
- Smart scoring (70% semantic, 30% keyword)
- Context compression (max 1200 chars)
- Query caching (LRU, 100 entries)

#### 3. Memory Manager v2
- Smart importance scoring (high/medium/low)
- Noise filtering (confidence >= 0.7)
- Deduplication check
- Semantic + long-term fusion
- Clean context injection

#### 4. Model Router v2
- Smart routing based on query complexity
- Timeout handling (25 seconds)
- Retry mechanism (2 attempts)
- Response validation
- Auto fallback switching
- Model recovery system

#### 5. Response Engine vFinal
- Prompt enhancement
- Response validation
- Output formatting
- Length control (short/medium/long)
- Voice optimization
- Confidence scoring
- Follow-up generation

---

## 🏃 How to Run

### Quick Start (Complete Setup)

#### 1. Start Ollama (Required for LLM)
```bash
# Install Ollama if not already installed
# Visit: https://ollama.ai/download

# Start Ollama service
ollama serve

# In another terminal, pull required models
ollama pull qwen2.5:3b
ollama pull phi3
```

#### 2. Start Backend Server
```bash
cd backend

# Create and activate virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Run database migrations
python manage.py makemigrations
python manage.py migrate

# Start Django development server
python manage.py runserver 0.0.0.0:8000
```
Backend will run at: `http://localhost:8000`

#### 3. Start Frontend (New Terminal)
```bash
cd frontend

# Install dependencies
npm install

# Start React development server
npm start
```
Frontend will run at: `http://localhost:3000`

#### 4. Access the Application
Open your browser and navigate to: `http://localhost:3000`

---

### Running Individual Components

#### Backend Only (API Mode)
```bash
cd backend
source venv/bin/activate
python manage.py runserver 0.0.0.0:8000
```

#### Frontend Only (UI Mode)
```bash
cd frontend
npm start
```

#### Voice Assistant (Standalone Mode)
```bash
cd backend
source venv/bin/activate
python core/ai_services/shadon_assistant.py
```
This runs the voice assistant in terminal with wake word detection ("Hey Shadon")

---

### Troubleshooting

#### Ollama Not Responding
```bash
# Check if Ollama is running
curl http://localhost:11434/api/tags

# Restart Ollama
ollama serve
```

#### Port Already in Use
```bash
# Kill process on port 8000 (backend)
lsof -ti:8000 | xargs kill -9

# Kill process on port 3000 (frontend)
lsof -ti:3000 | xargs kill -9
```

#### Backend Not Starting
```bash
# Check Python version (requires 3.12+)
python --version

# Install missing dependencies
pip install -r requirements.txt

# Check database migrations
python manage.py showmigrations
```

---

### Production Mode

#### Backend (with Gunicorn)
```bash
cd backend
source venv/bin/activate
gunicorn shadon_django.wsgi:application --bind 0.0.0.0:8000 --workers 4
```

#### Frontend (Build for Production)
```bash
cd frontend
npm run build
# Serve the build folder with nginx or any static file server
```

---

## 📦 Installation

### Prerequisites
- Python 3.12+
- Node.js 18+
- Ollama (for local LLM)
- PostgreSQL (optional, uses SQLite by default)

### Backend Setup

```bash
cd backend

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Install Ollama models
ollama pull qwen2.5:3b
ollama pull phi3

# Run migrations
python manage.py makemigrations
python manage.py migrate

# Create superuser (optional)
python manage.py createsuperuser

# Start server
python manage.py runserver
```

### Frontend Setup

```bash
cd frontend

# Install dependencies
npm install

# Start development server
npm start
```

### Voice Assistant (Standalone)

```bash
cd backend
source venv/bin/activate

# Run voice assistant (Jarvis Mode)
python core/ai_services/shadon_assistant.py
```

---

## 🔧 Configuration

### Create Environment File

Create a `.env` file in the `backend` directory:

```bash
cd backend
cp .env.example .env  # If example file exists
# Or create manually:
touch .env
```

Edit the `.env` file with your configuration:

```env
# Database (Optional - uses SQLite by default)
DATABASE_URL=postgresql://user:password@localhost:5432/shadon

# Ollama Configuration
OLLAMA_HOST=http://localhost:11434
OLLAMA_MODEL_PRIMARY=qwen2.5:3b
OLLAMA_MODEL_FALLBACK=phi3

# API Keys (Optional - using free APIs by default)
NEWS_API_KEY=your_news_api_key_here
WEATHER_API_KEY=your_weather_api_key_here

# Application Settings
DEBUG=True
SECRET_KEY=your-secret-key-here
ALLOWED_HOSTS=localhost,127.0.0.1

# Frontend URL (for CORS)
FRONTEND_URL=http://localhost:3000

# Memory Settings
MEMORY_SHORT_TERM_LIMIT=20
MEMORY_LONG_TERM_CONFIDENCE_THRESHOLD=0.7

# LLM Settings
LLM_TEMPERATURE=0.5
LLM_NUM_PREDICT=2000
LLM_MAX_HISTORY=5
```

### Knowledge Base

Place your profile in:
```
backend/data/knowledge_base/rohit_profile.json
```

Structure:
```json
{
  "profile_summary": "Your professional summary",
  "quick_facts": {
    "name": "Your Name",
    "role": "Your Role",
    "experience_years": "5.5+",
    "primary_skills": ["AI", "ML", "CV", "NLP"]
  },
  "knowledge_chunks": [
    "Key fact 1 about you",
    "Key fact 2 about you"
  ],
  "key_projects": [...],
  "skills_flat": [...]
}
```

---

## 📡 API Endpoints

### Chat Endpoints

#### POST `/v2/chat/`
Send a message and get a response.

```json
{
  "message": "What is Shadon?",
  "session_id": "session_123",
  "location": {
    "lat": 28.61,
    "lon": 77.23
  }
}
```

**Response:**
```json
{
  "reply": "Shadon is your personal AI assistant...",
  "voice": "Shadon is your AI assistant.",
  "confidence": 0.85,
  "followups": [
    "Want more details?",
    "Need step-by-step guide?"
  ],
  "source": "llm",
  "model": "qwen2.5:3b"
}
```

#### POST `/v2/chat/stream/`
Streaming chat endpoint for real-time responses.

### Voice Endpoints

#### POST `/v2/voice/transcribe/`
Convert audio to text.

#### POST `/v2/voice/speak/`
Convert text to speech.

### Memory Endpoints

#### GET `/v2/memory/?session_id=xyz`
Get short-term and long-term memory.

#### POST `/v2/memory/add/`
Add memory entry.

#### POST `/v2/memory/clear/`
Clear session memory.

### Knowledge Base Endpoints

#### GET `/v2/knowledge/status/`
Get RAG engine status.

#### POST `/v2/knowledge/retrieve/`
Retrieve relevant context.

### System Endpoints

#### GET `/v2/system/stats/`
Get system statistics (CPU, memory).

#### GET `/health/`
Health check endpoint.

---

## 🎯 Usage Examples

### 1. Chat with Shadon

```bash
curl -X POST http://localhost:8000/v2/chat/ \
  -H "Content-Type: application/json" \
  -d '{
    "message": "Tell me about Rohit",
    "session_id": "test_session"
  }'
```

### 2. Weather Query

```bash
curl -X POST http://localhost:8000/v2/chat/ \
  -H "Content-Type: application/json" \
  -d '{
    "message": "What is the weather?",
    "location": {"lat": 28.61, "lon": 77.23}
  }'
```

### 3. News Query

```bash
curl -X POST http://localhost:8000/v2/chat/ \
  -H "Content-Type: application/json" \
  -d '{
    "message": "Latest tech news"
  }'
```

### 4. Voice Mode (Jarvis)

```bash
python core/ai_services/shadon_assistant.py
# Say "Hey Shadon" followed by your command
```

---

## 🧪 Testing

### Run Tests

```bash
cd backend
source venv/bin/activate
python manage.py test
```

### Test API Endpoints

Use Postman or curl:
- Health check: `GET http://localhost:8000/health/`
- System stats: `GET http://localhost:8000/v2/system/stats/`
- Knowledge status: `GET http://localhost:8000/v2/knowledge/status/`

---

## 📊 Performance Optimization

### Implemented Optimizations

1. **RAG Engine v3**
   - Hybrid search (semantic + keyword)
   - FAISS indexing for fast retrieval
   - Query caching (LRU)
   - Context compression

2. **Model Router v2**
   - Smart routing based on query complexity
   - Timeout handling (25s)
   - Retry mechanism (2 attempts)
   - Auto fallback

3. **Memory Manager v2**
   - Importance scoring (filters noise)
   - Deduplication check
   - Confidence threshold (>= 0.7)

4. **Response Engine vFinal**
   - Validation before output
   - Formatting cleanup
   - Voice optimization
   - Length control

### Performance Metrics

- **RAG Retrieval**: < 100ms (with FAISS)
- **LLM Generation**: 1-3s (depending on query complexity)
- **Memory Lookup**: < 50ms
- **Tool Execution**: < 2s (weather/news APIs)

---

## 🔒 Security

- CSRF protection enabled
- SQL injection prevention (Django ORM)
- Input validation on all endpoints
- Rate limiting (can be added)
- No hardcoded API keys (using free APIs)

---

## 🚀 Deployment

### Docker Deployment

```bash
# Build Docker image
docker build -t shadon-ai .

# Run container
docker run -p 8000:8000 shadon-ai
```

### AWS Deployment

1. **EC2 Instance**: Ubuntu 22.04
2. **Install Dependencies**: Python, Node.js, Ollama
3. **Set Environment Variables**: Configure `.env`
4. **Run with Gunicorn**:
   ```bash
   gunicorn shadon_django.wsgi:application --bind 0.0.0.0:8000
   ```
5. **Nginx Reverse Proxy**: Configure for HTTPS

---

## 📈 Monitoring & Logging

### Logs Location
- Django logs: `backend/logs/`
- Application logs: Console output

### Health Monitoring
- `/health/` endpoint for health checks
- `/v2/system/stats/` for resource monitoring

---

## 🤝 Contributing

1. Fork the repository
2. Create feature branch (`git checkout -b feature/amazing-feature`)
3. Commit changes (`git commit -m 'Add amazing feature'`)
4. Push to branch (`git push origin feature/amazing-feature`)
5. Open Pull Request

---

## 📝 License

This project is licensed under the MIT License.

---

## 👤 Author

**Rohit Gusain**
- Programme Manager – AI & Digital Innovation
- VLCC Healthcare
- LinkedIn: [linkedin.com/in/rohit-gusain-4aa831142](https://linkedin.com/in/rohit-gusain-4aa831142)
- GitHub: [github.com/i-am-rohit](https://github.com/i-am-rohit)
- Website: [meetrohit.in](https://meetrohit.in)

---

## 🙏 Acknowledgments

- Ollama for local LLM hosting
- Sentence-Transformers for embeddings
- FAISS for vector similarity search
- Django framework
- React community

---

## 📞 Support

For issues, questions, or suggestions:
- Open an issue on GitHub
- Email: jhurohit@gmail.com
- Website: meetrohit.in

---

**Built with ❤️ for intelligent automation and productivity**
