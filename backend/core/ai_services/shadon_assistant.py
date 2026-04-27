"""
SHADON — Unified AI Voice Assistant (Jarvis Mode)

Includes:
- Wake Word Detection
- Intent Classification
- Tool Calling (Weather + News)
- LLM Integration
- Voice Input/Output
- Emotion-based Response
"""

import time
import queue
import requests
import sounddevice as sd
import numpy as np

from core.ai_services.voice_engine import VoiceEngine
from core.ai_services.llm_engine_v2 import llm_engine_v4


# =========================
# CONFIG
# =========================
SAMPLE_RATE = 16000
CHANNELS = 1
CHUNK_DURATION = 3


# =========================
# MIC RECORDER
# =========================
class MicRecorder:
    def __init__(self):
        self.q = queue.Queue()

    def callback(self, indata, frames, time_, status):
        if status:
            print(status)
        self.q.put(indata.copy())

    def record(self):
        audio = []

        with sd.InputStream(
            samplerate=SAMPLE_RATE,
            channels=CHANNELS,
            callback=self.callback
        ):
            start = time.time()
            while time.time() - start < CHUNK_DURATION:
                audio.append(self.q.get())

        return np.concatenate(audio, axis=0).tobytes()


# =========================
# INTENT CLASSIFIER
# =========================
class IntentClassifier:
    def classify(self, query: str):

        q = query.lower()

        if "weather" in q or "temperature" in q:
            return "weather"

        if "news" in q or "headlines" in q:
            return "news"

        return "general"


# =========================
# TOOLS
# =========================
class WeatherTool:
    def get_weather(self):
        try:
            url = "https://api.open-meteo.com/v1/forecast?latitude=28.6&longitude=77.2&current_weather=true"
            res = requests.get(url).json()
            temp = res["current_weather"]["temperature"]
            return f"The current temperature is {temp} degree Celsius."
        except:
            return "Unable to fetch weather right now."


class NewsTool:
    def __init__(self):
        self.api_key = "YOUR_NEWS_API_KEY"

    def get_news(self):
        try:
            url = f"https://newsapi.org/v2/top-headlines?country=in&apiKey={self.api_key}"
            res = requests.get(url).json()

            articles = res.get("articles", [])[:5]

            news_list = [
                f"{i+1}. {a['title']}"
                for i, a in enumerate(articles)
            ]

            return "Here are top news headlines:\n" + "\n".join(news_list)

        except:
            return "Unable to fetch news right now."


# =========================
# EMOTION ENGINE
# =========================
class EmotionEngine:
    def apply(self, text: str):

        if len(text) < 80:
            return "Sure 😊 " + text

        return text


# =========================
# SHADON CORE
# =========================
class ShadonAssistant:

    def __init__(self):
        self.voice = VoiceEngine()
        self.intent = IntentClassifier()
        self.weather = WeatherTool()
        self.news = NewsTool()
        self.emotion = EmotionEngine()

    def speak(self, text):
        audio_path = self.voice.synthesize(text)

        try:
            import soundfile as sf
            data, fs = sf.read(audio_path)
            sd.play(data, fs)
            sd.wait()
        except Exception as e:
            print("TTS Error:", e)

    def process(self, command: str):

        print(f"\n[User]: {command}")

        intent = self.intent.classify(command)

        # =====================
        # TOOL CALLING
        # =====================
        if intent == "weather":
            response = self.weather.get_weather()

        elif intent == "news":
            response = self.news.get_news()

        else:
            # LLM fallback
            result = llm_engine_v4.generate(command)

            if "error" in result:
                return "Sorry, I couldn't process that."

            response = result["reply"]

        # Apply emotion tone
        final_response = self.emotion.apply(response)

        print(f"[Shadon]: {final_response}")

        return final_response

    def run(self):
        print("🎙 Shadon is listening... Say 'Hey Shadon'")

        mic = MicRecorder()

        while True:
            try:
                audio_bytes = mic.record()

                voice_data = self.voice.process_voice_command(audio_bytes)

                transcript = voice_data["transcript"]
                wake = voice_data["wake_detected"]
                command = voice_data["command"]

                if not transcript:
                    continue

                print(f"[Heard]: {transcript}")

                # Wake word check
                if not wake:
                    continue

                response = self.process(command)

                self.speak(response)

            except KeyboardInterrupt:
                print("\nStopped")
                break

            except Exception as e:
                print("Error:", e)


# =========================
# RUN
# =========================
if __name__ == "__main__":
    assistant = ShadonAssistant()
    assistant.run()
