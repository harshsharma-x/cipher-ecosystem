package com.cipher.app.data.models

import com.squareup.moshi.Json
import com.squareup.moshi.JsonClass
import java.time.Instant

// Device Information
@JsonClass(generateAdapter = true)
data class DeviceInfo(
    @Json(name = "device_id")
    val deviceId: String,
    @Json(name = "device_name")
    val deviceName: String,
    @Json(name = "device_type")
    val deviceType: String, // "phone", "desktop", "tablet"
    val os: String,
    @Json(name = "app_version")
    val appVersion: String,
    val timestamp: String = Instant.now().toString()
)

// Pairing Request
@JsonClass(generateAdapter = true)
data class PairingRequest(
    @Json(name = "device_info")
    val deviceInfo: DeviceInfo,
    val pin: String, // 6-digit PIN from QR
    @Json(name = "public_key")
    val publicKey: String
)

// Pairing Response
@JsonClass(generateAdapter = true)
data class PairingResponse(
    val success: Boolean,
    val message: String,
    val token: String? = null,
    @Json(name = "device_id")
    val deviceId: String? = null,
    @Json(name = "expires_in")
    val expiresIn: Int? = null // seconds
)

// Conversation Turn
@JsonClass(generateAdapter = true)
data class ConversationTurn(
    val id: String,
    val role: String, // "user" or "assistant"
    val content: String,
    val timestamp: String = Instant.now().toString(),
    @Json(name = "device_id")
    val deviceId: String? = null,
    val confidence: Float? = null // For STT
)

// Chat Message
@JsonClass(generateAdapter = true)
data class ChatMessage(
    val id: String? = null, // UUID for server sync
    val role: String, // "user" or "assistant"
    val content: String,
    val timestamp: String? = null, // ISO 8601 timestamp
    @Json(name = "device_id")
    val deviceId: String? = null,
    @Json(name = "is_voice")
    val isVoice: Boolean = false
)

// Chat Response
@JsonClass(generateAdapter = true)
data class ChatResponse(
    @Json(name = "user_message")
    val userMessage: String,
    @Json(name = "assistant_response")
    val assistantResponse: String,
    val confidence: Float? = null,
    val timestamp: String = Instant.now().toString()
)

// Sync Entity
@JsonClass(generateAdapter = true)
data class SyncEntity(
    val id: String,
    val type: String, // "message", "memory", "task"
    val data: Map<String, Any>,
    val timestamp: String = Instant.now().toString(),
    @Json(name = "device_id")
    val deviceId: String,
    val version: Int = 1
)

// Sync Delta
@JsonClass(generateAdapter = true)
data class SyncDelta(
    val entities: List<SyncEntity>,
    @Json(name = "deleted_ids")
    val deletedIds: List<String> = emptyList(),
    val timestamp: String = Instant.now().toString()
)

// WebSocket Message
@JsonClass(generateAdapter = true)
data class WebSocketMessage(
    val type: String, // "sync", "chat", "ping", "alert", "status"
    val payload: Map<String, Any>,
    @Json(name = "device_id")
    val deviceId: String,
    val timestamp: String = Instant.now().toString()
)

// Device Status
@JsonClass(generateAdapter = true)
data class StatusUpdate(
    @Json(name = "device_id")
    val deviceId: String,
    val online: Boolean,
    @Json(name = "battery_percent")
    val batteryPercent: Int? = null,
    @Json(name = "last_seen")
    val lastSeen: String = Instant.now().toString(),
    val location: String? = null
)

// User Profile
@JsonClass(generateAdapter = true)
data class UserProfile(
    val name: String,
    val timezone: String,
    val preferences: Map<String, Any> = emptyMap(),
    val patterns: Map<String, Any> = emptyMap(),
    val context: Map<String, Any> = emptyMap(),
    @Json(name = "last_updated")
    val lastUpdated: String = Instant.now().toString()
)
