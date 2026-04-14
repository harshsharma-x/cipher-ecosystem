package com.cipher.app.features.pairing

import com.cipher.app.data.models.*
import com.cipher.app.data.network.CipherApiService
import com.cipher.app.data.network.SecureTokenStorage
import timber.log.Timber

/**
 * Repository for pairing operations.
 */
class PairingRepository(
    private val apiService: CipherApiService,
    private val tokenStorage: SecureTokenStorage
) {
    
    /**
     * Request pairing with server.
     */
    suspend fun requestPairing(
        serverUrl: String,
        device: DeviceInfo,
        pin: String,
        publicKey: String
    ): Result<PairingResponse> {
        return try {
            Timber.d("Pairing: Requesting with URL=$serverUrl, PIN=$pin")
            
            val request = PairingRequest(
                deviceInfo = device,
                pin = pin,
                publicKey = publicKey
            )
            
            val response = apiService.requestPairing(request)
            
            if (response.isSuccessful && response.body() != null) {
                val body = response.body()!!
                
                if (body.success && body.token != null) {
                    // Save token and server URL
                    tokenStorage.saveToken(body.token)
                    tokenStorage.saveServerUrl(serverUrl)
                    tokenStorage.saveDeviceId(device.deviceId)
                    
                    Timber.d("Pairing: Success! Token saved.")
                    Result.success(body)
                } else {
                    val error = body.message ?: "Unknown error"
                    Timber.e("Pairing: Server error: $error")
                    Result.failure(Exception(error))
                }
            } else {
                val error = response.errorBody()?.string() ?: "HTTP ${response.code()}"
                Timber.e("Pairing: HTTP error: $error")
                Result.failure(Exception("Pairing failed: $error"))
            }
        } catch (e: Exception) {
            Timber.e(e, "Pairing: Request failed")
            Result.failure(e)
        }
    }
    
    /**
     * Get pairing QR code from server.
     */
    suspend fun getPairingQRCode(serverUrl: String): Result<QRCodeResponse> {
        return try {
            Timber.d("Pairing: Requesting QR code from $serverUrl")
            
            val response = apiService.getPairingQRCode()
            
            if (response.isSuccessful && response.body() != null) {
                Timber.d("Pairing: QR code received")
                Result.success(response.body()!!)
            } else {
                val error = "HTTP ${response.code()}"
                Timber.e("Pairing: Failed to get QR code: $error")
                Result.failure(Exception(error))
            }
        } catch (e: Exception) {
            Timber.e(e, "Pairing: QR code request failed")
            Result.failure(e)
        }
    }
    
    /**
     * Check if device is already paired.
     */
    fun isAlreadyPaired(): Boolean {
        return tokenStorage.getToken() != null
    }
    
    /**
     * Get saved server URL.
     */
    fun getSavedServerUrl(): String? {
        return tokenStorage.getServerUrl()
    }
    
    /**
     * Clear pairing (unpair device).
     */
    suspend fun unpair(): Result<UnpairResponse> {
        return try {
            val deviceId = tokenStorage.getDeviceId() ?: return Result.failure(
                Exception("Device not paired")
            )
            
            Timber.d("Pairing: Unpairing device: $deviceId")
            
            val response = apiService.unpairDevice(deviceId)
            
            if (response.isSuccessful && response.body() != null) {
                val body = response.body()!!
                if (body.success) {
                    tokenStorage.clearToken()
                    Timber.d("Pairing: Device unpaired successfully")
                    Result.success(body)
                } else {
                    Result.failure(Exception(body.message))
                }
            } else {
                Result.failure(Exception("HTTP ${response.code()}"))
            }
        } catch (e: Exception) {
            Timber.e(e, "Pairing: Unpair failed")
            Result.failure(e)
        }
    }
}

/**
 * Data class for QR code response.
 */
data class QRCodeResponse(
    val qrcode: String,
    val device_id: String,
    val pin: String,
    val expires_in: Int
)

/**
 * Data class for unpair response.
 */
data class UnpairResponse(
    val success: Boolean,
    val message: String
)
