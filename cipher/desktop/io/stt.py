"""Speech-to-Text (STT) for CIPHER using faster-whisper."""

import io
import numpy as np
from typing import Optional, Dict, Any
from pathlib import Path
from loguru import logger

try:
    from faster_whisper import WhisperModel
    FASTER_WHISPER_AVAILABLE = True
except ImportError:
    FASTER_WHISPER_AVAILABLE = False


class STTEngine:
    """Speech-to-Text using OpenAI Whisper (faster-whisper)."""
    
    def __init__(self, config: dict):
        """
        Initialize STT engine.
        
        Args:
            config: STT config with:
                - provider: "faster-whisper"
                - model: "tiny", "base", "small", "medium", "large"
                - device: "cuda" or "cpu"
                - language: "en"
                - beam_size: 5
        """
        self.config = config
        self.model_size = config.get("model", "base")
        self.device = config.get("device", "cpu")
        self.language = config.get("language", "en")
        self.beam_size = config.get("beam_size", 5)
        self.model = None
        
        if not FASTER_WHISPER_AVAILABLE:
            logger.error("faster-whisper not available")
            return
        
        try:
            # Detect if CUDA is available
            compute_type = "float16" if self.device == "cuda" else "int8"
            
            logger.info(f"Loading Whisper model: {self.model_size}")
            self.model = WhisperModel(
                self.model_size,
                device=self.device,
                compute_type=compute_type,
                download_root="./data/whisper_models",
            )
            logger.info(
                f"Whisper initialized | "
                f"Model: {self.model_size} | "
                f"Device: {self.device} | "
                f"Language: {self.language}"
            )
        except Exception as e:
            logger.error(f"Whisper initialization failed: {e}")
            self.model = None
    
    def is_available(self) -> bool:
        """Check if STT engine is available."""
        return self.model is not None
    
    def transcribe(self, audio_bytes: bytes, sample_rate: int = 16000) -> Dict[str, Any]:
        """
        Transcribe audio to text.
        
        Args:
            audio_bytes: Raw 16-bit PCM audio
            sample_rate: Audio sample rate (default 16000)
        
        Returns:
            Dictionary with:
                - success: bool
                - text: Transcribed text
                - confidence: Confidence score
                - error: Error message if failed
        """
        if not self.model:
            return {
                "success": False,
                "text": "",
                "confidence": 0.0,
                "error": "Model not loaded",
            }
        
        try:
            # Convert bytes to numpy array
            audio_array = np.frombuffer(audio_bytes, dtype=np.int16).astype(np.float32)
            
            # Normalize to [-1, 1]
            audio_array = audio_array / 32768.0
            
            # Resample to 16kHz if needed
            if sample_rate != 16000:
                import librosa
                audio_array = librosa.resample(audio_array, orig_sr=sample_rate, target_sr=16000)
            
            # Transcribe
            segments, info = self.model.transcribe(
                audio_array,
                language=self.language,
                beam_size=self.beam_size,
                vad_filter=True,  # Enable VAD
            )
            
            # Combine segments
            text = " ".join([segment.text for segment in segments]).strip()
            
            # Calculate average confidence
            if list(segments):
                confidence = np.mean([segment.avg_logprob for segment in segments])
                confidence = np.exp(confidence)  # Convert log probability to probability
            else:
                confidence = 0.0
            
            logger.debug(f"STT result: '{text}' (confidence: {confidence:.2f})")
            
            return {
                "success": True,
                "text": text,
                "confidence": float(confidence),
                "error": None,
            }
        
        except Exception as e:
            logger.error(f"STT transcription failed: {e}")
            return {
                "success": False,
                "text": "",
                "confidence": 0.0,
                "error": str(e),
            }
    
    def transcribe_file(self, filepath: str) -> Dict[str, Any]:
        """
        Transcribe audio file.
        
        Args:
            filepath: Path to audio file
        
        Returns:
            Same as transcribe()
        """
        if not self.model or not Path(filepath).exists():
            return {
                "success": False,
                "text": "",
                "confidence": 0.0,
                "error": "File not found or model not loaded",
            }
        
        try:
            segments, info = self.model.transcribe(
                filepath,
                language=self.language,
                beam_size=self.beam_size,
                vad_filter=True,
            )
            
            text = " ".join([segment.text for segment in segments]).strip()
            confidence = np.mean([segment.avg_logprob for segment in segments])
            confidence = np.exp(confidence)
            
            return {
                "success": True,
                "text": text,
                "confidence": float(confidence),
                "error": None,
            }
        except Exception as e:
            logger.error(f"File transcription failed: {e}")
            return {
                "success": False,
                "text": "",
                "confidence": 0.0,
                "error": str(e),
            }
