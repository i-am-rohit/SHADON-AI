"""
SHADON — Response Engine vFinal

Includes:
- Prompt Enhancer
- Output Formatter
- Response Validator
- Voice Optimizer (soft assistant tone)
- Confidence Scoring
- Auto Follow-up Suggestions
- Response Length Control (short / medium / long)
"""

import re
from typing import Dict


# =========================
# CONFIG
# =========================
class ResponseConfig:
    DEFAULT_MODE = "medium"   # short | medium | long


# =========================
# PROMPT ENHANCER
# =========================
class PromptEnhancer:

    @staticmethod
    def enhance(query: str, mode: str = "medium") -> str:
        return f"""
You are Shadon, a smart and soft-spoken AI assistant.

Answer the user clearly, completely, and in a structured way.

Response Mode: {mode}

Rules:
- No incomplete sentences
- No broken output
- Use clean formatting
- Be natural and helpful

User Query:
{query}
""".strip()


# =========================
# RESPONSE VALIDATOR
# =========================
class ResponseValidator:

    @staticmethod
    def validate(text: str) -> str:

        if not text or len(text.strip()) < 5:
            return "I'm sorry, I couldn't generate a proper response."

        text = text.strip()

        # Ensure proper ending
        if not text.endswith(('.', '!', '?')):
            text += "."

        # Remove broken endings
        bad_endings = ["and.", "or.", "but.", "so."]
        for bad in bad_endings:
            if text.endswith(bad):
                text = text.replace(bad, ".")

        return text


# =========================
# OUTPUT FORMATTER
# =========================
class OutputFormatter:

    @staticmethod
    def format(text: str) -> str:

        text = text.strip()

        # Fix spacing
        text = re.sub(r'\n{3,}', '\n\n', text)

        # Fix bullet formatting
        text = re.sub(r'\s*-\s*', '\n- ', text)

        # Fix numbered list formatting
        text = re.sub(r'(\d+)\.\s*', r'\n\1. ', text)

        # Capitalize first letter
        if text:
            text = text[0].upper() + text[1:]

        return text


# =========================
# LENGTH CONTROLLER
# =========================
class LengthController:

    @staticmethod
    def control(text: str, mode: str) -> str:

        sentences = re.split(r'[.!?]', text)
        sentences = [s.strip() for s in sentences if len(s.strip()) > 3]

        if mode == "short":
            return ". ".join(sentences[:2]) + "."
        elif mode == "medium":
            return ". ".join(sentences[:4]) + "."
        else:  # long
            return ". ".join(sentences[:8]) + "."


# =========================
# VOICE OPTIMIZER
# =========================
class VoiceOptimizer:

    @staticmethod
    def optimize(text: str) -> str:

        sentences = re.split(r'[.!?]', text)
        clean = [s.strip() for s in sentences if len(s.strip()) > 3]

        voice_text = ". ".join(clean[:3])

        if not voice_text.endswith("."):
            voice_text += "."

        return voice_text


# =========================
# CONFIDENCE SCORING
# =========================
class ConfidenceScorer:

    @staticmethod
    def score(text: str) -> float:

        score = 0.5

        if len(text) > 50:
            score += 0.2

        if any(word in text.lower() for word in ["maybe", "not sure", "possibly"]):
            score -= 0.2

        if len(text.split()) > 20:
            score += 0.2

        return round(min(score, 1.0), 2)


# =========================
# FOLLOW-UP SUGGESTIONS
# =========================
class FollowupGenerator:

    @staticmethod
    def generate(query: str) -> list:

        return [
            "Do you want a step-by-step guide?",
            "Should I give you code for this?",
            "Do you want a real-world example?",
            "Would you like me to optimize this further?"
        ]


# =========================
# MASTER ENGINE
# =========================
class ShadonResponseEngine:

    @staticmethod
    def process(
        raw_response: str,
        user_query: str,
        mode: str = ResponseConfig.DEFAULT_MODE
    ) -> Dict:

        # Step 1: Validate
        validated = ResponseValidator.validate(raw_response)

        # Step 2: Format
        formatted = OutputFormatter.format(validated)

        # Step 3: Length control
        controlled = LengthController.control(formatted, mode)

        # Step 4: Voice optimization
        voice = VoiceOptimizer.optimize(controlled)

        # Step 5: Confidence
        confidence = ConfidenceScorer.score(controlled)

        # Step 6: Followups
        followups = FollowupGenerator.generate(user_query)

        return {
            "final_text": controlled,
            "voice_text": voice,
            "confidence": confidence,
            "followups": followups
        }


# =========================
# USAGE EXAMPLE
# =========================
if __name__ == "__main__":

    user_query = "how to build ai assistant"

    # Step 1: Enhance prompt
    enhanced_prompt = PromptEnhancer.enhance(user_query, mode="medium")

    # Step 2: (Simulated LLM response)
    llm_output = "you can build ai assistant using python and api and tools and"

    # Step 3: Process response
    result = ShadonResponseEngine.process(llm_output, user_query)

    print("\nFINAL TEXT:\n", result["final_text"])
    print("\nVOICE TEXT:\n", result["voice_text"])
    print("\nCONFIDENCE:\n", result["confidence"])
    print("\nFOLLOWUPS:\n", result["followups"])
