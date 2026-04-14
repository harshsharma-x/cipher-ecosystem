"""Voice Activity Detection (VAD) for CIPHER."""

import numpy as np
from typing import Optional
from loguru import logger

try:
    import webrtcvad
    WEBRTCVAD_AVAILABLE = True
except ImportError:
    WEBRTCVAD_AVAILABLE = False


class VAD:
    """Voice Activity Detection using WebRTC VAD."""
    
    def __init__(self, config: dict):
        """
        Initialize VAD.
        
        Args:
            config: VAD config with:
                - aggressiveness: 0-3 (higher = more aggressive)
                - frame_duration_ms: 10, 20, or 30
                - sample_rate: 8000, 16000, or 32000
                - min_duration: Minimum speech duration (seconds)
        """
        self.config = config
        self.aggressiveness = config.get("aggressiveness", 2)
        self.frame_duration_ms = config.get("frame_duration_ms", 30)
        self.sample_rate = config.get("sample_rate", 16000)
        self.min_duration = config.get("min_duration", 0.5)
        
        if not WEBRTCVAD_AVAILABLE:
            logger.warning("webrtcvad not available - VAD disabled")
            self.vad = None
        else:
            try:
                self.vad = webrtcvad.Vad(self.aggressiveness)
                self.bytes_per_frame = int(
                    (self.sample_rate * self.frame_duration_ms) / 1000 * 2
                )  # 16-bit = 2 bytes
                logger.info(
                    f"VAD initialized | "
                    f"Aggressiveness: {self.aggressiveness} | "
                    f"Frame: {self.frame_duration_ms}ms"
                )
            except Exception as e:
                logger.error(f"VAD initialization failed: {e}")
                self.vad = None
    
    def is_speech(self, audio_chunk: bytes) -> bool:
        """
        Detect if audio chunk contains speech.
        
        Args:
            audio_chunk: Raw audio bytes (16-bit PCM)
        
        Returns:
            True if speech detected, False otherwise
        """
        if not self.vad:
            return True  # Assume speech if VAD unavailable
        
        try:
            if len(audio_chunk) < self.bytes_per_frame:
                return False
            
            is_speech = self.vad.is_speech(audio_chunk, self.sample_rate)
            return bool(is_speech)
        except Exception as e:
            logger.error(f"VAD detection failed: {e}")
            return True  # Assume speech on error
    
    def detect_speech_frames(self, audio_data: bytes) -> list:
        """
        Detect speech regions in audio data.
        
        Returns:
            List of (start_frame, end_frame) tuples with speech
        """
        if not self.vad or len(audio_data) < self.bytes_per_frame:
            return []
        
        frames = []
        num_frames = len(audio_data) // self.bytes_per_frame
        
        for i in range(num_frames):
            frame = audio_data[
                i * self.bytes_per_frame : (i + 1) * self.bytes_per_frame
            ]
            if len(frame) == self.bytes_per_frame and self.is_speech(frame):
                frames.append(i)
        
        return frames


class SimpleDurationVAD:
    """Simpler VAD based on audio amplitude and duration."""
    
    def __init__(self, config: dict):
        """Initialize with threshold-based VAD."""
        self.config = config
        self.silence_threshold = config.get("silence_threshold", 100)
        self.min_duration = config.get("min_duration", 0.5)
    
    def is_speech(self, audio_chunk: bytes) -> bool:
        """Detect speech based on amplitude."""
        try:
            audio_arr = np.frombuffer(audio_chunk, dtype=np.int16)
            rms = np.sqrt(np.mean(np.square(audio_arr.astype(np.float32))))
            return rms > self.silence_threshold
        except Exception as e:
            logger.error(f"Duration VAD failed: {e}")
            return True
