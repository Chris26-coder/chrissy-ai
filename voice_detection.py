import numpy as np
import sounddevice as sd
import threading
import time
from typing import Optional, List

class VoiceActivityDetector:
    def __init__(self, 
                 sample_rate: int = 16000,
                 chunk_duration: float = 0.1,  # 100ms chunks
                 silence_threshold: float = 0.01,  # Adjust based on your mic
                 min_speech_duration: float = 0.5,  # Minimum speech to start recording
                 silence_duration: float = 2.0):  # Silence time to stop recording
        
        self.sample_rate = sample_rate
        self.chunk_size = int(chunk_duration * sample_rate)
        self.silence_threshold = silence_threshold
        self.min_speech_duration = min_speech_duration
        self.silence_duration = silence_duration
        
        self.is_recording = False
        self.audio_buffer = []
        self.speech_detected_time = None
        self.last_speech_time = None
        
    def _calculate_rms(self, audio_chunk: np.ndarray) -> float:
        """Calculate RMS (Root Mean Square) for audio energy"""
        return np.sqrt(np.mean(audio_chunk**2))
    
    def _is_speech(self, audio_chunk: np.ndarray) -> bool:
        """Detect if audio chunk contains speech"""
        rms = self._calculate_rms(audio_chunk)
        return rms > self.silence_threshold
    
    def start_listening(self) -> Optional[np.ndarray]:
        """
        Start listening and return audio when speech is detected and completed.
        Returns numpy array of recorded audio or None if no speech detected.
        """
        print("🎤 Listening for speech...")
        
        self.is_recording = False
        self.audio_buffer = []
        self.speech_detected_time = None
        self.last_speech_time = None
        
        try:
            with sd.InputStream(samplerate=self.sample_rate, channels=1, dtype='float32') as stream:
                while True:
                    chunk, _ = stream.read(self.chunk_size)
                    chunk = chunk.flatten()
                    
                    if self._is_speech(chunk):
                        current_time = time.time()
                        
                        if not self.is_recording:
                            if self.speech_detected_time is None:
                                self.speech_detected_time = current_time
                            
                            # Start recording after minimum speech duration
                            if current_time - self.speech_detected_time >= self.min_speech_duration:
                                self.is_recording = True
                                print("🔴 Recording started...")
                        
                        self.last_speech_time = current_time
                        
                    if self.is_recording:
                        self.audio_buffer.append(chunk)
                        
                        # Check for silence timeout
                        if self.last_speech_time and (time.time() - self.last_speech_time) >= self.silence_duration:
                            print("⏹️ Speech ended, processing...")
                            break
                    else:
                        # Reset if no sustained speech
                        if self.speech_detected_time and (time.time() - self.speech_detected_time) > 3.0:
                            self.speech_detected_time = None
                            
        except Exception as e:
            print(f"⚠ Audio input error: {e}")
            return None
        
        if self.audio_buffer:
            return np.concatenate(self.audio_buffer)
        return None
    
    def stop_listening(self):
        """Force stop listening"""
        self.is_recording = False
