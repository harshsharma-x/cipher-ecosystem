package com.cipher.app.ui.pairing

import androidx.lifecycle.ViewModel
import androidx.lifecycle.viewModelScope
import com.cipher.app.data.models.DeviceInfo
import com.cipher.app.features.pairing.PairingRepository
import com.cipher.app.data.network.SecureTokenStorage
import dagger.hilt.android.lifecycle.HiltViewModel
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.launch
import timber.log.Timber
import java.util.UUID
import javax.inject.Inject

/**
 * ViewModel for managing the pairing flow.
 * 
 * Handles:
 * - QR code scanning state
 * - Manual pairing with server URL + PIN
 * - JWT token exchange
 * - Navigation to next screen
 */
@HiltViewModel
class PairingViewModel @Inject constructor(
    private val repository: PairingRepository,
    private val tokenStorage: SecureTokenStorage
) : ViewModel() {
    
    // UI State
    sealed class UiState {
        object Idle : UiState()
        object Scanning : UiState()
        object Processing : UiState()
        data class Success(val deviceName: String) : UiState()
        data class Error(val message: String) : UiState()
    }
    
    private val _uiState = MutableStateFlow<UiState>(UiState.Idle)
    val uiState: StateFlow<UiState> = _uiState.asStateFlow()
    
    // Navigation event
    private val _navigateToChat = MutableStateFlow(false)
    val navigateToChat: StateFlow<Boolean> = _navigateToChat.asStateFlow()
    
    // QR data
    private var currentServerUrl = ""
    private var currentPin = ""
    private var currentDeviceId = ""
    
    init {
        Timber.d("PairingViewModel: Initialized")
        
        // Check if already paired
        if (repository.isAlreadyPaired()) {
            Timber.d("PairingViewModel: Already paired, navigating to chat")
            _navigateToChat.value = true
        }
    }
    
    /**
     * Handle QR code scanned.
     * 
     * Expected QR payload format (JSON):
     * {
     *   "server_url": "https://...",
     *   "device_id": "uuid",
     *   "pin": "123456"
     * }
     */
    fun onQRCodeScanned(
        serverUrl: String,
        deviceId: String,
        pin: String
    ) {
        Timber.d("PairingViewModel: QR scanned - URL=$serverUrl, DeviceID=$deviceId, PIN=$pin")
        
        currentServerUrl = serverUrl
        currentPin = pin
        currentDeviceId = deviceId
        
        // Start processing
        performPairing(serverUrl, pin, deviceId)
    }
    
    /**
     * Handle manual pairing (URL + PIN entered by user).
     */
    fun onManualPairingRequested(
        serverUrl: String,
        pin: String
    ) {
        Timber.d("PairingViewModel: Manual pairing - URL=$serverUrl, PIN=$pin")
        
        if (serverUrl.isEmpty()) {
            _uiState.value = UiState.Error("Server URL is required")
            return
        }
        
        if (pin.length != 6) {
            _uiState.value = UiState.Error("PIN must be 6 digits")
            return
        }
        
        currentServerUrl = serverUrl
        currentPin = pin
        currentDeviceId = UUID.randomUUID().toString().substring(0, 8)
        
        performPairing(serverUrl, pin, currentDeviceId)
    }
    
    /**
     * Perform the actual pairing with the server.
     */
    private fun performPairing(
        serverUrl: String,
        pin: String,
        deviceId: String
    ) {
        viewModelScope.launch {
            try {
                _uiState.value = UiState.Processing
                
                // Create device info
                val device = DeviceInfo(
                    deviceId = deviceId,
                    deviceName = "CIPHER Android Phone",
                    deviceType = "phone",
                    os = "Android",
                    appVersion = "0.4.0"
                )
                
                Timber.d("PairingViewModel: Calling repository.requestPairing()")
                
                // Call repository to make pairing API request
                val result = repository.requestPairing(
                    serverUrl = serverUrl,
                    device = device,
                    pin = pin,
                    publicKey = "pk_temp_android"
                )
                
                result.onSuccess { response ->
                    Timber.d("PairingViewModel: Pairing succeeded! Token: ${response.token?.take(20)}...")
                    _uiState.value = UiState.Success(device.deviceName)
                    
                    // Navigate to chat after a short delay
                    viewModelScope.launch {
                        kotlinx.coroutines.delay(1000)
                        _navigateToChat.value = true
                    }
                }.onFailure { error ->
                    Timber.e(error, "PairingViewModel: Pairing failed")
                    _uiState.value = UiState.Error(
                        "Pairing failed: ${error.message ?: "Unknown error"}"
                    )
                }
            } catch (e: Exception) {
                Timber.e(e, "PairingViewModel: Exception during pairing")
                _uiState.value = UiState.Error("Exception: ${e.message}")
            }
        }
    }
    
    /**
     * Retry failed pairing.
     */
    fun retryPairing() {
        Timber.d("PairingViewModel: Retry pairing")
        
        if (currentServerUrl.isNotEmpty() && currentPin.isNotEmpty()) {
            performPairing(currentServerUrl, currentPin, currentDeviceId)
        } else {
            _uiState.value = UiState.Idle
        }
    }
    
    /**
     * Start QR scanning mode.
     */
    fun startScanning() {
        Timber.d("PairingViewModel: Starting QR scan mode")
        _uiState.value = UiState.Scanning
    }
    
    /**
     * Cancel current operation and return to idle.
     */
    fun cancel() {
        Timber.d("PairingViewModel: Cancel pairing")
        _uiState.value = UiState.Idle
        currentServerUrl = ""
        currentPin = ""
        currentDeviceId = ""
    }
    
    /**
     * Reset navigation event after navigation.
     */
    fun navigationHandled() {
        _navigateToChat.value = false
    }
}
