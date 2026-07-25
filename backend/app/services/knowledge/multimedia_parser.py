from __future__ import annotations

import io
from PIL import Image
from app.services.ai_models.factory import get_default_vision_model

class MultimediaParser:
    @staticmethod
    def parse_image_with_vision(image_bytes: bytes) -> str:
        """Run OCR and vision description via Multimodal models."""
        try:
            image = Image.open(io.BytesIO(image_bytes))
            # Invoke your default vision model adapter (e.g. Gemini or OpenAI Vision)
            vision_model = get_default_vision_model()
            prompt = "Perform OCR on this image. Extract all text and describe visual details."
            response = vision_model.generate_with_image(prompt, image)
            return response.content
        except Exception as e:
            return f"[Vision Extraction Failed]: {e}"

    @staticmethod
    def transcribe_audio(audio_bytes: bytes) -> str:
        """Transcribe speech-to-text using speech recognition / Whisper."""
        try:
            import speech_recognition as sr
            recognizer = sr.Recognizer()
            audio_file = sr.AudioFile(io.BytesIO(audio_bytes))
            with audio_file as source:
                audio_data = recognizer.record(source)
            # Uses google free web api or local Whisper pipeline
            text = recognizer.recognize_google(audio_data)
            return text
        except Exception as e:
            return f"[Audio Transcription Failed]: {e}"
