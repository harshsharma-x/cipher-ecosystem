package com.cipher.app.data.network

import com.cipher.app.data.models.*
import okhttp3.OkHttpClient
import retrofit2.Response
import retrofit2.Retrofit
import retrofit2.converter.moshi.MoshiConverterFactory
import retrofit2.http.*
import com.squareup.moshi.Moshi

/**
 * Retrofit API service for CIPHER sync server endpoints.
 */
interface CipherApiService {
    
    // Health & Status
    @GET("health")
    suspend fun getHealth(): HealthResponse
    
    @GET("status")
    suspend fun getStatus(): StatusResponse
    
    // Pairing
    @POST("api/pairing/request")
    suspend fun requestPairing(@Body request: PairingRequest): Response<PairingResponse>
    
    @GET("api/pairing/qrcode")
    suspend fun getPairingQRCode(): Response<QRCodeResponse>
    
    // Chat
    @POST("api/chat")
    suspend fun sendChat(@Body message: ChatMessage): Response<ChatResponse>
    
    // Sync
    @POST("api/sync")
    suspend fun syncData(@Body delta: SyncDelta): Response<SyncResponse>
    
    @GET("api/sync/{device_id}")
    suspend fun getSyncState(@Path("device_id") deviceId: String): Response<SyncStateResponse>
    
    // Devices
    @GET("api/devices")
    suspend fun listDevices(): Response<DeviceListResponse>
    
    @DELETE("api/devices/{device_id}")
    suspend fun unpairDevice(@Path("device_id") deviceId: String): Response<UnpairResponse>
}

// Response models
@kotlinx.serialization.Serializable
data class HealthResponse(
    val status: String,
    val timestamp: String,
    val version: String,
    val connected_devices: Int
)

@kotlinx.serialization.Serializable
data class StatusResponse(
    val status: String,
    val timestamp: String,
    val version: String,
    val connected_devices: Int,
    val registered_devices: Int,
    val pending_syncs: Int
)

@kotlinx.serialization.Serializable
data class QRCodeResponse(
    val qrcode: String, // base64 data URI
    val device_id: String,
    val pin: String,
    val expires_in: Int
)

@kotlinx.serialization.Serializable
data class SyncResponse(
    val success: Boolean,
    val message: String,
    val merged_count: Int,
    val timestamp: String
)

@kotlinx.serialization.Serializable
data class SyncStateResponse(
    val device_id: String,
    val entities: List<SyncEntity>,
    val last_sync: String,
    val version: Int
)

@kotlinx.serialization.Serializable
data class DeviceListResponse(
    val devices: List<DeviceListItem>
)

@kotlinx.serialization.Serializable
data class DeviceListItem(
    val device_id: String,
    val name: String,
    val type: String,
    val os: String,
    val online: Boolean
)

@kotlinx.serialization.Serializable
data class UnpairResponse(
    val success: Boolean,
    val message: String
)

/**
 * Factory for creating Retrofit API service.
 */
object ApiServiceFactory {
    fun create(
        baseUrl: String,
        moshi: Moshi,
        httpClient: OkHttpClient
    ): CipherApiService {
        return Retrofit.Builder()
            .baseUrl(baseUrl)
            .addConverterFactory(MoshiConverterFactory.create(moshi))
            .client(httpClient)
            .build()
            .create(CipherApiService::class.java)
    }
}
