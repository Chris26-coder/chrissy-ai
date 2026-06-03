import os
import json
import vosk
import pyaudio
import wave
from typing import Tuple

class VoskSTT:
    def __init__(self, model_path: str = "vosk-model-small-en-us-0.15"):
        if not os.path.exists(model_path):
            raise FileNotFoundError(f"Vosk model not found at {model_path}")
        
        vosk.SetLogLevel(-1)  # Reduce logging
        self.model = vosk.Model(model_path)
        self.rec = vosk.KaldiRecognizer(self.model, 16000)
    
    def transcribe_file(self, audio_path: str) -> Tuple[str, str]:
        """Transcribe audio file using Vosk"""
        wf = wave.open(audio_path, 'rb')
        
        if wf.getnchannels() != 1 or wf.getsampwidth() != 2 or wf.getframerate() != 16000:
            raise ValueError("Audio file must be WAV format with 16kHz, mono, 16-bit")
        
        results = []
        while True:
            data = wf.readframes(4000)
            if len(data) == 0:
                break
            if self.rec.AcceptWaveform(data):
                result = json.loads(self.rec.Result())
                results.append(result.get("text", ""))
        
        # Get final result
        final_result = json.loads(self.rec.FinalResult())
        results.append(final_result.get("text", ""))
        
        full_text = " ".join(results).strip()
        return full_text, "en"  # Vosk doesn't detect language, default to English
    
    def transcribe_stream(self, duration: int = 5) -> Tuple[str, str]:
        """Record and transcribe audio from microphone"""
        p = pyaudio.PyAudio()
        stream = p.open(
            format=pyaudio.paInt16,
            channels=1,
            rate=16000,
            input=True,
            frames_per_buffer=8000
        )
        
        print(f"🎤 Recording for {duration} seconds...")
        
        frames = []
        for _ in range(0, int(16000 / 8000 * duration)):
            data = stream.read(8000)
            frames.append(data)
            if self.rec.AcceptWaveform(data):
                pass  # Process in real-time
        
        stream.stop_stream()
        stream.close()
        p.terminate()
        
        final_result = json.loads(self.rec.FinalResult())
        return final_result.get("text", ""), "en"
