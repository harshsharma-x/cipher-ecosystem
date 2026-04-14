package com.cipher.app.data.network

import android.content.Context
import com.cipher.app.data.models.WebSocketMessage
import com.squareup.moshi.Moshi
import okhttp3.OkHttpClient
import okhttp3.Request
import okhttp3.WebSocket
import okhttp3.WebSocketListener
import timber.log.Timber

/**
 * WebSocket client for real-time communication with sync server.
 */
class CipherWebSocketClient(
    private val context: Context,
    private val tokenStorage: SecureTokenStorage,
    private val moshi: Moshi
) : WebSocketListener() {
    
    private var webSocket: WebSocket? = null
    private var httpClient: OkHttpClient? = null
    private val listeners = mutableListOf<WebSocketListener>()
    
    // Callbacks
    private var onConnected: (() -> Unit)? = null
    private var onDisconnected: (() -> Unit)? = null
    private var onMessage: ((WebSocketMessage) -> Unit)? = null
    private var onError: ((String) -> Unit)? = null
    
    fun setCallbacks(
        onConnected: (() -> Unit)? = null,
        onDisconnected: (() -> Unit)? = null,
        onMessage: ((WebSocketMessage) -> Unit)? = null,
        onError: ((String) -> Unit)? = null
    ) {
        this.onConnected = onConnected
        this.onDisconnected = onDisconnected
        this.onMessage = onMessage
        this.onError = onError
    }
    
    fun connect(serverUrl: String) {
        try {
            val deviceId = tokenStorage.getDeviceId() ?: "unknown"
            val token = tokenStorage.getToken()
            
            if (token == null) {
                Timber.e("WebSocket: No JWT token available")
                onError?.invoke("No authentication token")
                return
            }
            
            // Build WebSocket URL
            val wsUrl = serverUrl
                .replace("http://", "ws://")
                .replace("https://", "wss://")
                .trimEnd('/') + "/ws/$deviceId"
            
            Timber.d("WebSocket: Connecting to $wsUrl")
            
            val request = Request.Builder()
                .url(wsUrl)
                .addHeader("Authorization", "Bearer $token")
                .build()
            
            httpClient = HttpClientBuilder.build(tokenStorage, debugMode = true)
            webSocket = httpClient?.newWebSocket(request, this)
            
        } catch (e: Exception) {
            Timber.e(e, "WebSocket connection error")
            onError?.invoke(e.message ?: "Connection failed")
        }
    }
    
    fun disconnect() {
        try {
            webSocket?.close(1000, "User disconnect")
            Timber.d("WebSocket: Disconnected")
        } catch (e: Exception) {
            Timber.e(e, "WebSocket disconnect error")
        }
    }
    
    fun sendMessage(message: WebSocketMessage) {
        try {
            val jsonAdapter = moshi.adapter(WebSocketMessage::class.java)
            val json = jsonAdapter.toJson(message)
            webSocket?.send(json)
            Timber.d("WebSocket: Sent message type=${message.type}")
        } catch (e: Exception) {
            Timber.e(e, "WebSocket send error")
            onError?.invoke(e.message ?: "Send failed")
        }
    }
    
    fun ping() {
        try {
            val message = WebSocketMessage(
                type = "ping",
                payload = emptyMap(),
                deviceId = tokenStorage.getDeviceId() ?: "unknown"
            )
            sendMessage(message)
        } catch (e: Exception) {
            Timber.e(e, "WebSocket ping error")
        }
    }
    
    // WebSocketListener overrides
    
    override fun onOpen(webSocket: WebSocket, response: okhttp3.Response) {
        Timber.d("WebSocket: Connected successfully")
        onConnected?.invoke()
    }
    
    override fun onMessage(webSocket: WebSocket, text: String) {
        try {
            val jsonAdapter = moshi.adapter(WebSocketMessage::class.java)
            val message = jsonAdapter.fromJson(text)
            if (message != null) {
                Timber.d("WebSocket: Received message type=${message.type}")
                onMessage?.invoke(message)
            }
        } catch (e: Exception) {
            Timber.e(e, "WebSocket message parsing error")
            onError?.invoke("Failed to parse message: ${e.message}")
        }
    }
    
    override fun onMessage(webSocket: WebSocket, bytes: okio.ByteString) {
        Timber.d("WebSocket: Received binary message (${bytes.size} bytes)")
    }
    
    override fun onClosing(webSocket: WebSocket, code: Int, reason: String) {
        Timber.d("WebSocket: Closing (code=$code, reason=$reason)")
        webSocket.close(1000, null)
    }
    
    override fun onClosed(webSocket: WebSocket, code: Int, reason: String) {
        Timber.d("WebSocket: Closed (code=$code, reason=$reason)")
        onDisconnected?.invoke()
    }
    
    override fun onFailure(webSocket: WebSocket, t: Throwable, response: okhttp3.Response?) {
        Timber.e(t, "WebSocket: Connection failed")
        onError?.invoke(t.message ?: "Connection failed")
        onDisconnected?.invoke()
    }
    
    fun isConnected(): Boolean = webSocket != null
}
