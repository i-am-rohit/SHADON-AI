"""
SHADON — Model Router v2 (Production Ready)

Features:
- Smart routing (simple vs complex queries)
- Timeout handling
- Retry mechanism
- Response validation
- Auto fallback switching
- Model recovery system
"""

import time
import concurrent.futures
from typing import Dict, Optional, Any
from enum import Enum

try:
    import ollama
    OLLAMA_AVAILABLE = True
except:
    OLLAMA_AVAILABLE = False


# =========================
# MODEL STATUS
# =========================
class ModelStatus(Enum):
    AVAILABLE = "available"
    ERROR = "error"
    TIMEOUT = "timeout"


# =========================
# ROUTER
# =========================
class ModelRouter:

    def __init__(self):

        self.main_model = "qwen2.5:3b"
        self.fallback_model = "phi3"

        self.timeout_seconds = 25
        self.max_retries = 2

        self.last_model_used = None

        self.model_status = {
            self.main_model: ModelStatus.AVAILABLE,
            self.fallback_model: ModelStatus.AVAILABLE
        }

    # =========================
    # INTENT BASED ROUTING
    # =========================
    def classify_complexity(self, messages) -> str:

        text = messages[-1]["content"].lower()

        if len(text) < 50:
            return "simple"

        if any(k in text for k in ["code", "architecture", "design", "system"]):
            return "complex"

        return "medium"

    # =========================
    # SAFE MODEL CALL WITH TIMEOUT
    # =========================
    def _safe_call(self, model, messages, options, stream):

        def task():
            return ollama.chat(
                model=model,
                messages=messages,
                options=options or {},
                stream=stream
            )

        with concurrent.futures.ThreadPoolExecutor() as executor:
            future = executor.submit(task)

            try:
                result = future.result(timeout=self.timeout_seconds)
                return result
            except concurrent.futures.TimeoutError:
                self.model_status[model] = ModelStatus.TIMEOUT
                return {"error": "timeout"}

    # =========================
    # RESPONSE VALIDATION
    # =========================
    def _validate_response(self, text: str) -> bool:

        if not text:
            return False

        if len(text.strip()) < 5:
            return False

        return True

    # =========================
    # CORE CALL
    # =========================
    def _call_model(self, model, messages, options, stream):

        if not OLLAMA_AVAILABLE:
            return {"error": "ollama not available"}

        start = time.time()

        raw = self._safe_call(model, messages, options, stream)

        if isinstance(raw, dict) and "error" in raw:
            return raw

        try:
            if stream:
                return raw  # pass generator directly

            content = raw["message"]["content"]

            if not self._validate_response(content):
                return {"error": "invalid_response"}

            return {
                "response": content,
                "model": model,
                "duration": time.time() - start
            }

        except Exception as e:
            return {"error": str(e)}

    # =========================
    # MAIN GENERATE
    # =========================
    def generate(
        self,
        messages,
        options: Optional[Dict] = None,
        stream: bool = False
    ):

        complexity = self.classify_complexity(messages)

        # 🔥 Smart routing
        if complexity == "simple":
            primary = self.fallback_model   # faster
            secondary = self.main_model
        else:
            primary = self.main_model
            secondary = self.fallback_model

        for attempt in range(self.max_retries):

            print(f"[Router] Attempt {attempt+1} using {primary}")

            result = self._call_model(primary, messages, options, stream)

            if "error" not in result:
                self.last_model_used = primary
                self.model_status[primary] = ModelStatus.AVAILABLE
                return result

            print(f"[Router] {primary} failed → {result.get('error')}")

            # Switch model
            primary, secondary = secondary, primary

        # Final fallback
        print("[Router] All retries failed")

        return {
            "error": "All models failed",
            "model_status": {
                k: v.value for k, v in self.model_status.items()
            }
        }

    # =========================
    # STATUS
    # =========================
    def get_status(self):

        return {
            "main_model": self.main_model,
            "fallback_model": self.fallback_model,
            "last_model_used": self.last_model_used,
            "status": {k: v.value for k, v in self.model_status.items()}
        }

    # =========================
    # RECOVERY SYSTEM
    # =========================
    def reset_models(self):

        for m in self.model_status:
            self.model_status[m] = ModelStatus.AVAILABLE

        print("[Router] Models reset")


# =========================
# SINGLETON
# =========================
model_router = ModelRouter()
