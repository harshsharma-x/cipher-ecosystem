package com.cipher.app.services

import android.app.Service
import android.content.Intent
import android.os.Binder
import android.os.IBinder
import com.cipher.app.data.models.WebSocketMessage
import com.cipher.app.data.network.CipherWebSocketClient
import com.cipher.app.data.network.SecureTokenStorage
import com.cipher.app.data.sync.LocalCRDTSyncEngine
import com.squareup.moshi.Moshi
import kotlinx.coroutines.*
import timber.log.Timber

/**
 * Background service for real-time sync with CIPHER server.
 */
class SyncService : Service() {
    
    private val binder = SyncServiceBinder()
    private val coroutineScope = CoroutineScope(Dispatchers.Main + Job())
    
    private lateinit var webSocketClient: CipherWebSocketClient
    private lateinit var tokenStorage: SecureTokenStorage
    private lateinit var syncEngine: LocalCRDTSyncEngine
    
    private var isConnected = false
    private var reconnectAttempts = 0
    private val maxReconnectAttempts = 5
    private val reconnectDelayMs = 5000L
    
    inner class SyncServiceBinder : Binder() {
        fun getService(): SyncService = this@SyncService
    }
    
    override fun onCreate() {
        super.onCreate()
        Timber.d("SyncService: Created")
        
        tokenStorage = SecureTokenStorage(applicationContext)
        
        // Initialize Moshi
        val moshi = Moshi.Builder().build()
        
        // Initialize WebSocket client
        webSocketClient = CipherWebSocketClient(applicationContext, tokenStorage, moshi)
        setupWebSocketCallbacks()
    }
    
    override fun onStartCommand(intent: Intent?, flags: Int, startId: Int): Int {
        Timber.d("SyncService: Started")
        
        val serverUrl = tokenStorage.getServerUrl()
        if (serverUrl != null) {
            connectToServer(serverUrl)
        } else {
            Timber.w("SyncService: No server URL configured")
        }
        
        return START_STICKY
    }
    
    override fun onBind(intent: Intent?): IBinder {
        return binder
    }
    
    private fun setupWebSocketCallbacks() {
        webSocketClient.setCallbacks(
            onConnected = {
                Timber.d("SyncService: Connected to server")
                isConnected = true
                reconnectAttempts = 0
                startPingTimer()
            },
            onDisconnected = {
                Timber.d("SyncService: Disconnected from server")
                isConnected = false
                attemptReconnect()
            },
            onMessage = { message ->
                handleWebSocketMessage(message)
            },
            onError = { error ->
                Timber.e("SyncService: WebSocket error: $error")
                attemptReconnect()
            }
        )
    }
    
    private fun connectToServer(serverUrl: String) {
        try {
            Timber.d("SyncService: Connecting to $serverUrl")
            webSocketClient.connect(serverUrl)
        } catch (e: Exception) {
            Timber.e(e, "SyncService: Connection failed")
            attemptReconnect()
        }
    }
    
    private fun attemptReconnect() {
        if (reconnectAttempts >= maxReconnectAttempts) {
            Timber.e("SyncService: Max reconnection attempts reached")
            return
        }
        
        reconnectAttempts++
        val delay = reconnectDelayMs * reconnectAttempts
        Timber.d("SyncService: Reconnecting in ${delay}ms (attempt $reconnectAttempts)")
        
        coroutineScope.launch {
            delay(delay)
            val serverUrl = tokenStorage.getServerUrl()
            if (serverUrl != null) {
                connectToServer(serverUrl)
            }
        }
    }
    
    private fun startPingTimer() {
        coroutineScope.launch {
            while (isConnected) {
                delay(30000) // Ping every 30 seconds
                webSocketClient.ping()
            }
        }
    }
    
    private fun handleWebSocketMessage(message: WebSocketMessage) {
        when (message.type) {
            "pong" -> {
                Timber.d("SyncService: Pong received")
            }
            "sync" -> {
                Timber.d("SyncService: Sync message received")
                // TODO: Handle sync delta
            }
            "chat" -> {
                Timber.d("SyncService: Chat message received")
                // TODO: Handle chat message
            }
            "status" -> {
                Timber.d("SyncService: Status update received")
                // TODO: Handle status
            }
            else -> {
                Timber.w("SyncService: Unknown message type: ${message.type}")
            }
        }
    }
    
    fun sendMessage(message: WebSocketMessage) {
        if (isConnected) {
            webSocketClient.sendMessage(message)
        } else {
            Timber.w("SyncService: WebSocket not connected")
        }
    }
    
    override fun onDestroy() {
        super.onDestroy()
        Timber.d("SyncService: Destroyed")
        webSocketClient.disconnect()
        coroutineScope.cancel()
    }
}
