package com.cipher.app.features.chat

import android.content.Context
import android.content.Intent
import android.os.Build
import android.speech.RecognitionListener
import android.speech.SpeechRecognizer
import androidx.lifecycle.ViewModel
import com.cipher.app.data.models.ChatMessage
import dagger.hilt.android.lifecycle.HiltViewModel
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import timber.log.Timber
import javax.inject.Inject

sealed class VoiceState {
    object Idle : VoiceState()
    object Listening : VoiceState()
    object Processing : VoiceState()
    data class Success(val text: String) : VoiceState()
    data class Error(val message: String) : VoiceState()
}

@HiltViewModel
class VoiceInputViewModel @Inject constructor(
    private val context: Context
) : ViewModel() {
    
    private val _voiceState = MutableStateFlow<VoiceState>(VoiceState.Idle)
    val voiceState: StateFlow<VoiceState> = _voiceState
    
    private val _recognizedText = MutableStateFlow("")
    val recognizedText: StateFlow<String> = _recognizedText
    
    private val _partialResults = MutableStateFlow("")
    val partialResults: StateFlow<String> = _partialResults
    
    private var speechRecognizer: SpeechRecognizer? = null
    
    init {
        if (SpeechRecognizer.isRecognitionAvailable(context)) {
            speechRecognizer = SpeechRecognizer.createSpeechRecognizer(context)
            speechRecognizer?.setRecognitionListener(RecognitionListenerImpl())
            Timber.d("VoiceInput: SpeechRecognizer initialized")
        } else {
            Timber.w("VoiceInput: Speech recognition not available on this device")
            _voiceState.value = VoiceState.Error("Speech recognition not available")
        }
    }
    
    fun startListening() {
        if (speechRecognizer == null) {
            _voiceState.value = VoiceState.Error("Speech recognizer not initialized")
            return
        }
        
        _voiceState.value = VoiceState.Listening
        _partialResults.value = ""
        _recognizedText.value = ""
        
        val intent = Intent(SpeechRecognizer.ACTION_RECOGNIZE_SPEECH).apply {
            putExtra(SpeechRecognizer.EXTRA_LANGUAGE_MODEL, SpeechRecognizer.LANGUAGE_MODEL_FREE_FORM)
            putExtra(SpeechRecognizer.EXTRA_MAX_RESULTS, 5)
            putExtra(SpeechRecognizer.EXTRA_PARTIAL_RESULTS, true)
        }
        
        try {
            speechRecognizer?.startListening(intent)
            Timber.d("VoiceInput: Listening started")
        } catch (e: Exception) {
            Timber.e(e, "VoiceInput: Failed to start listening")
            _voiceState.value = VoiceState.Error("Failed to start listening: ${e.message}")
        }
    }
    
    fun stopListening() {
        try {
            speechRecognizer?.stopListening()
            Timber.d("VoiceInput: Listening stopped")
        } catch (e: Exception) {
            Timber.e(e, "VoiceInput: Failed to stop listening")
        }
    }
    
    fun clearRecognizedText() {
        _recognizedText.value = ""
        _partialResults.value = ""
        _voiceState.value = VoiceState.Idle
    }
    
    override fun onCleared() {
        super.onCleared()
        speechRecognizer?.destroy()
        Timber.d("VoiceInput: SpeechRecognizer destroyed")
    }
    
    // Inner class for speech recognition callbacks
    private inner class RecognitionListenerImpl : RecognitionListener {
        override fun onReadyForSpeech(params: android.os.Bundle?) {
            Timber.d("VoiceInput: Ready for speech")
            _voiceState.value = VoiceState.Listening
        }
        
        override fun onBeginningOfSpeech() {
            Timber.d("VoiceInput: Beginning of speech detected")
        }
        
        override fun onRmsChanged(rmsdB: Float) {
            // Update volume level if needed for UI visualization
            Timber.v("VoiceInput: RMS changed: $rmsdB")
        }
        
        override fun onBufferReceived(buffer: ByteArray?) {
            Timber.v("VoiceInput: Buffer received")
        }
        
        override fun onEndOfSpeech() {
            Timber.d("VoiceInput: End of speech detected")
            _voiceState.value = VoiceState.Processing
        }
        
        override fun onError(error: Int) {
            val errorMessage = when (error) {
                SpeechRecognizer.ERROR_AUDIO -> "Audio error"
                SpeechRecognizer.ERROR_CLIENT -> "Client error"
                SpeechRecognizer.ERROR_INSUFFICIENT_PERMISSIONS -> "Insufficient permissions"
                SpeechRecognizer.ERROR_NETWORK -> "Network error"
                SpeechRecognizer.ERROR_NETWORK_TIMEOUT -> "Network timeout"
                SpeechRecognizer.ERROR_NO_MATCH -> "No speech recognized"
                SpeechRecognizer.ERROR_RECOGNIZER_BUSY -> "Recognizer busy"
                SpeechRecognizer.ERROR_SERVER -> "Server error"
                SpeechRecognizer.ERROR_SPEECH_TIMEOUT -> "Speech timeout"
                else -> "Unknown error (code: $error)"
            }
            Timber.e("VoiceInput: Recognition error - $errorMessage")
            _voiceState.value = VoiceState.Error(errorMessage)
            _voiceState.value = VoiceState.Idle
        }
        
        override fun onResults(results: android.os.Bundle?) {
            val recognitionResults = results?.getStringArray(SpeechRecognizer.RESULTS_RECOGNITION)
            if (recognitionResults != null && recognitionResults.isNotEmpty()) {
                val bestMatch = recognitionResults[0]
                Timber.d("VoiceInput: Recognition successful - '$bestMatch'")
                _recognizedText.value = bestMatch
                _voiceState.value = VoiceState.Success(bestMatch)
                
                // Auto-reset after 2 seconds
                _voiceState.value = VoiceState.Idle
            } else {
                Timber.w("VoiceInput: No recognition results")
                _voiceState.value = VoiceState.Error("No speech recognized")
                _voiceState.value = VoiceState.Idle
            }
        }
        
        override fun onPartialResults(partialResults: android.os.Bundle?) {
            val partial = partialResults?.getStringArray(SpeechRecognizer.RESULTS_RECOGNITION)
            if (partial != null && partial.isNotEmpty()) {
                _partialResults.value = partial[0]
                Timber.d("VoiceInput: Partial result - '${partial[0]}'")
            }
        }
    }
}
