## SHADON AI — Setup & Run Guide

### Prerequisites
- Python 3.10+
- Ollama installed: https://ollama.ai/download
- Node.js (optional — frontend is pure HTML, no build needed)

---

### STEP 1 — Install Ollama Models

```bash
# Install the two AI models (one-time, ~8GB total)
ollama pull phi3         # Primary: fast, lightweight
ollama pull mistral      # Fallback: complex reasoning

# Verify
ollama list
```

---

### STEP 2 — Backend Setup

```bash
cd shadon/backend

# Create virtual environment
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Copy your PDFs to the knowledge base directory
cp /path/to/Rohit_Gusain.pdf data/knowledge_base/
cp /path/to/Rohit_Gusain_Portfolio.pdf data/knowledge_base/

# Start the backend
python main.py
# Backend runs at http://localhost:8000
```

---

### STEP 3 — Open the Frontend

Simply open `frontend/index.html` in your browser.

Or serve it:
```bash
cd shadon/frontend
python -m http.server 3000
# Open http://localhost:3000
```

---

### STEP 4 — Test It

1. Open http://localhost:3000 in your browser
2. You should see the JARVIS-style HUD UI
3. Type a question like: "What are Rohit's projects?"
4. Click the microphone button for voice input
5. Say "Hey Shadon, what are my skills?" — it will respond

---

### API Endpoints

| Method | URL | Description |
|--------|-----|-------------|
| POST | /api/chat | Main chat (RAG + LLM) |
| POST | /api/voice/transcribe | Voice → text (Whisper) |
| POST | /api/voice/speak | Text → audio (TTS) |
| POST | /api/upload/pdf | Upload new PDF to RAG |
| GET | /api/knowledge/status | RAG stats |

---

### Quick Test via curl

```bash
curl -X POST http://localhost:8000/api/chat \
  -H "Content-Type: application/json" \
  -d '{"message": "What are Rohit Gusain key projects?"}'

# Expected: JSON with reply from RAG knowledge base
```

---

### Architecture Summary

```
Voice Input (Whisper STT)
         ↓
   Wake Word Check
         ↓
    FastAPI Backend
         ↓
      RAG Engine
   (FAISS + sentence-transformers)
         ↓
   Context retrieved from:
   - rohit_profile.json
   - Resume PDF
   - Portfolio PDF
         ↓
   LLM (Phi-3 via Ollama)
   + System prompt with context
         ↓
      Response
         ↓
   TTS (pyttsx3) → Voice Output
         ↓
   JARVIS HUD Frontend
```

---

### Total Cost: ₹0

All tools are free and open-source. Runs 100% locally.
