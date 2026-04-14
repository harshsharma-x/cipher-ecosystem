package com.cipher.app.ui.chat

import androidx.lifecycle.ViewModel
import androidx.lifecycle.viewModelScope
import com.cipher.app.data.database.MessageDao
import com.cipher.app.data.database.MessageEntity
import com.cipher.app.data.models.ChatMessage
import com.cipher.app.data.models.WebSocketMessage
import com.cipher.app.data.network.SecureTokenStorage
import com.cipher.app.data.network.CipherWebSocketClient
import dagger.hilt.android.lifecycle.HiltViewModel
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.launch
import timber.log.Timber
import java.time.Instant
import java.util.UUID
import javax.inject.Inject

/**
 * ViewModel for managing chat state and WebSocket communication.
 */
@HiltViewModel
class ChatViewModel @Inject constructor(
    private val tokenStorage: SecureTokenStorage,
    private val webSocketClient: CipherWebSocketClient,
    private val messageDao: MessageDao
) : ViewModel() {
    
    private val _messages = MutableStateFlow<List<ChatMessage>>(emptyList())
    val messages: StateFlow<List<ChatMessage>> = _messages.asStateFlow()
    
    private val _isLoading = MutableStateFlow(false)
    val isLoading: StateFlow<Boolean> = _isLoading.asStateFlow()
    
    private val _connectionStatus = MutableStateFlow<ConnectionStatus>(ConnectionStatus.Disconnected)
    val connectionStatus: StateFlow<ConnectionStatus> = _connectionStatus.asStateFlow()
    
    private val _errorMessage = MutableStateFlow<String?>(null)
    val errorMessage: StateFlow<String?> = _errorMessage.asStateFlow()
    
    // Local message queue for offline support
    private val pendingMessages = mutableListOf<ChatMessage>()
    
    sealed class ConnectionStatus {
        object Connected : ConnectionStatus()
        object Connecting : ConnectionStatus()
        object Disconnected : ConnectionStatus()
        data class Error(val message: String) : ConnectionStatus()
    }
    
    init {
        Timber.d("ChatViewModel: Initialized")
        viewModelScope.launch {
            // Load message history from database
            try {
                val storedEntities = messageDao.getRecentMessages(count = 100)
                val storedMessages = storedEntities
                    .sortedBy { it.timestamp }
                    .map { entity ->
                        ChatMessage(
                            id = entity.messageId,
                            role = entity.role,
                            content = entity.content,
                            timestamp = Instant.ofEpochMilli(entity.timestamp).toString(),
                            deviceId = entity.deviceId,
                            isVoice = entity.isVoice
                        )
                    }
                _messages.value = storedMessages
                Timber.d("ChatViewModel: Loaded ${storedMessages.size} messages from database")
            } catch (e: Exception) {
                Timber.e(e, "ChatViewModel: Failed to load message history")
            }
        }
        connect()
    }
    
    /**
     * Connect to WebSocket server for real-time messaging.
     */
    private fun connect() {
        viewModelScope.launch {
            try {
                val token = tokenStorage.getToken()
                val deviceId = tokenStorage.getDeviceId()
                val serverUrl = tokenStorage.getServerUrl()
                
                if (token == null || deviceId == null || serverUrl == null) {
                    Timber.e("ChatViewModel: Missing token, deviceId, or serverUrl")
                    _connectionStatus.value = ConnectionStatus.Error("Not paired")
                    return@launch
                }
                
                Timber.d("ChatViewModel: Connecting to $serverUrl with deviceId=$deviceId")
                _connectionStatus.value = ConnectionStatus.Connecting
                
                // Set WebSocket callbacks
                webSocketClient.setCallbacks(
                    onConnected = { onWebSocketConnected() },
                    onDisconnected = { onWebSocketClosed() },
                    onMessage = { wsMessage -> onWebSocketMessage(wsMessage) },
                    onError = { error -> onWebSocketError(error) }
                )
                
                // Connect to server
                webSocketClient.connect(serverUrl)
                
                // Send any pending messages
                sendPendingMessages()
                
            } catch (e: Exception) {
                Timber.e(e, "ChatViewModel: Connection failed")
                _connectionStatus.value = ConnectionStatus.Error(e.message ?: "Connection error")
            }
        }
    }
    
    /**
     * Send a message to the server.
     */
    fun sendMessage(text: String) {
        if (text.isEmpty()) {
            Timber.w("ChatViewModel: Empty message")
            return
        }
        
        viewModelScope.launch {
            try {
                Timber.d("ChatViewModel: Sending message: $text")
                
                // Create message object
                val messageId = UUID.randomUUID().toString()
                val now = System.currentTimeMillis()
                val message = ChatMessage(
                    id = messageId,
                    role = "user",
                    content = text,
                    timestamp = Instant.ofEpochMilli(now).toString(),
                    deviceId = tokenStorage.getDeviceId()
                )
                
                // Save to database
                val entity = MessageEntity(
                    messageId = messageId,
                    content = text,
                    role = "user",
                    deviceId = tokenStorage.getDeviceId() ?: "unknown",
                    isVoice = false,
                    timestamp = now,
                    isSynced = false
                )
                messageDao.insertMessage(entity)
                Timber.d("ChatViewModel: Message saved to database")
                
                // Add to local messages immediately
                val updatedMessages = _messages.value + message
                _messages.value = updatedMessages
                
                // Check connection status
                if (_connectionStatus.value !is ConnectionStatus.Connected) {
                    Timber.w("ChatViewModel: Not connected, queuing message")
                    pendingMessages.add(message)
                    _errorMessage.value = "Message queued (offline)"
                    return@launch
                }
                
                _isLoading.value = true
                
                // Build WebSocket message payload
                val wsMessage = WebSocketMessage(
                    type = "message",
                    payload = mapOf(
                        "content" to text,
                        "role" to "user"
                    ),
                    deviceId = tokenStorage.getDeviceId() ?: "unknown"
                )
                
                // Send via WebSocket
                webSocketClient.sendMessage(wsMessage)
                
            } catch (e: Exception) {
                Timber.e(e, "ChatViewModel: Failed to send message")
                _errorMessage.value = "Failed to send: ${e.message}"
                _isLoading.value = false
            }
        }
    }
    
    /**
     * Handle incoming WebSocket messages.
     */
    private fun onWebSocketMessage(wsMessage: WebSocketMessage) {
        viewModelScope.launch {
            try {
                Timber.d("ChatViewModel: Received WebSocket message type=${wsMessage.type}")
                
                // Handle different message types
                when (wsMessage.type) {
                    "message", "chat" -> {
                        // Extract content from payload
                        val content = wsMessage.payload["content"] as? String
                            ?: wsMessage.payload["text"] as? String
                            ?: "Empty response"
                        
                        val messageId = UUID.randomUUID().toString()
                        val now = System.currentTimeMillis()
                        
                        val assistantMessage = ChatMessage(
                            id = messageId,
                            role = "assistant",
                            content = content,
                            timestamp = Instant.ofEpochMilli(now).toString(),
                            deviceId = tokenStorage.getDeviceId()
                        )
                        
                        // Save to database
                        val entity = MessageEntity(
                            messageId = messageId,
                            content = content,
                            role = "assistant",
                            deviceId = tokenStorage.getDeviceId() ?: "unknown",
                            isVoice = false,
                            timestamp = now,
                            isSynced = true
                        )
                        messageDao.insertMessage(entity)
                        Timber.d("ChatViewModel: Message saved to database")
                        
                        val updatedMessages = _messages.value + assistantMessage
                        _messages.value = updatedMessages
                        
                        _isLoading.value = false
                        _errorMessage.value = null
                    }
                    
                    "error" -> {
                        val errorMsg = wsMessage.payload["error"] as? String
                            ?: "Unknown error"
                        _errorMessage.value = errorMsg
                        _isLoading.value = false
                    }
                    
                    "ping" -> {
                        // Server ping, just respond silently
                        Timber.d("ChatViewModel: Received ping from server")
                    }
                    
                    else -> {
                        Timber.w("ChatViewModel: Unknown message type: ${wsMessage.type}")
                    }
                }
            } catch (e: Exception) {
                Timber.e(e, "ChatViewModel: Failed to parse message")
                _errorMessage.value = "Parse error: ${e.message}"
            }
        }
    }
    
    /**
     * Handle WebSocket connection established.
     */
    private fun onWebSocketConnected() {
        Timber.d("ChatViewModel: WebSocket connected")
        _connectionStatus.value = ConnectionStatus.Connected
        _errorMessage.value = null
    }
    
    /**
     * Handle WebSocket error.
     */
    private fun onWebSocketError(error: String) {
        Timber.e("ChatViewModel: WebSocket error: $error")
        _connectionStatus.value = ConnectionStatus.Error(error)
        _errorMessage.value = error
    }
    
    /**
     * Handle WebSocket closed.
     */
    private fun onWebSocketClosed() {
        Timber.d("ChatViewModel: WebSocket closed")
        _connectionStatus.value = ConnectionStatus.Disconnected
    }
    
    /**
     * Send any pending messages that were queued while offline.
     */
    private fun sendPendingMessages() {
        if (pendingMessages.isNotEmpty()) {
            Timber.d("ChatViewModel: Sending ${pendingMessages.size} pending messages")
            pendingMessages.forEach { message ->
                sendMessage(message.content)
            }
            pendingMessages.clear()
        }
    }
    
    /**
     * Clear error message.
     */
    fun clearError() {
        _errorMessage.value = null
    }
    
    /**
     * Reconnect to WebSocket.
     */
    fun reconnect() {
        Timber.d("ChatViewModel: Reconnecting WebSocket")
        webSocketClient.disconnect()
        connect()
    }
    
    /**
     * Clear all messages (typically on logout).
     */
    fun clearMessages() {
        viewModelScope.launch {
            try {
                messageDao.clearAllMessages()
                _messages.value = emptyList()
                Timber.d("ChatViewModel: All messages cleared")
            } catch (e: Exception) {
                Timber.e(e, "ChatViewModel: Failed to clear messages")
            }
        }
    }
    
    override fun onCleared() {
        super.onCleared()
        Timber.d("ChatViewModel: Cleared, disconnecting WebSocket")
        webSocketClient.disconnect()
    }
}
