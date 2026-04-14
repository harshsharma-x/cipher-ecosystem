package com.cipher.app

import android.content.Intent
import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.compose.foundation.background
import androidx.compose.foundation.layout.*
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.cipher.app.data.network.SecureTokenStorage
import com.cipher.app.services.SyncService
import com.cipher.app.ui.pairing.PairingScreen
import com.cipher.app.ui.chat.ChatScreen
import dagger.hilt.android.AndroidEntryPoint
import timber.log.Timber
import javax.inject.Inject

@AndroidEntryPoint
class MainActivity : ComponentActivity() {
    
    @Inject
    lateinit var tokenStorage: SecureTokenStorage
    
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        
        // Start sync service
        startSyncService()
        
        setContent {
            CipherApp(tokenStorage)
        }
    }
    
    private fun startSyncService() {
        val serviceIntent = Intent(this, SyncService::class.java)
        startService(serviceIntent)
        Timber.d("MainActivity: SyncService started")
    }
    
    override fun onDestroy() {
        super.onDestroy()
        val serviceIntent = Intent(this, SyncService::class.java)
        stopService(serviceIntent)
    }
}

@Composable
fun CipherApp(tokenStorage: SecureTokenStorage) {
    val token = remember { mutableStateOf(tokenStorage.getToken()) }
    
    CipherTheme {
        Surface(
            modifier = Modifier.fillMaxSize(),
            color = MaterialTheme.colorScheme.background
        ) {
            if (token.value == null) {
                PairingScreen(
                    tokenStorage = tokenStorage,
                    onPairingSuccess = {
                        token.value = it
                    }
                )
            } else {
                ChatScreen(tokenStorage = tokenStorage)
            }
        }
    }
}

@Composable
fun CipherTheme(
    content: @Composable () -> Unit
) {
    val darkColorScheme = darkColorScheme(
        primary = Color(0xFF6366F1),     // Indigo
        secondary = Color(0xFF8B5CF6),   // Purple
        tertiary = Color(0xFF06B6D4),    // Cyan
        background = Color(0xFF0F172A),  // Dark slate
        surface = Color(0xFF1E293B),     // Slate
        onBackground = Color(0xFFF1F5F9),
        onSurface = Color(0xFFF1F5F9)
    )
    
    MaterialTheme(
        colorScheme = darkColorScheme,
        typography = Typography(
            headlineSmall = MaterialTheme.typography.headlineSmall.copy(
                fontSize = 20.sp,
                fontWeight = FontWeight.Bold
            ),
            bodyMedium = MaterialTheme.typography.bodyMedium.copy(
                fontSize = 14.sp,
                lineHeight = 22.sp
            )
        ),
        content = content
    )
}

@Composable
fun SplashScreen() {
    Box(
        modifier = Modifier
            .fillMaxSize()
            .background(Color(0xFF0F172A)),
        contentAlignment = Alignment.Center
    ) {
        Column(
            horizontalAlignment = Alignment.CenterHorizontally,
            verticalArrangement = Arrangement.Center,
            modifier = Modifier.padding(24.dp)
        ) {
            Text(
                "CIPHER",
                fontSize = 48.sp,
                fontWeight = FontWeight.Bold,
                color = Color(0xFF6366F1)
            )
            Spacer(modifier = Modifier.height(8.dp))
            Text(
                "AI Companion",
                fontSize = 18.sp,
                color = Color(0xFF94A3B8)
            )
            Spacer(modifier = Modifier.height(32.dp))
            CircularProgressIndicator(
                color = Color(0xFF6366F1),
                modifier = Modifier.size(48.dp)
            )
        }
    }
}
