package com.cipher.app.ui.pairing

import androidx.compose.foundation.background
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.Camera
import androidx.compose.material.icons.filled.Edit
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import androidx.lifecycle.viewmodel.compose.viewModel
import timber.log.Timber

@Composable
fun PairingScreen(
    viewModel: PairingViewModel = viewModel(),
    onPairingSuccess: (String) -> Unit
) {
    var serverUrl by remember { mutableStateOf("") }
    var pin by remember { mutableStateOf("") }
    var tab by remember { mutableStateOf(0) }
    
    val uiState by viewModel.uiState.collectAsState()
    val navigateToChat by viewModel.navigateToChat.collectAsState()
    
    val tabs = listOf("QR Code", "Manual Entry")
    
    // Navigate to chat when pairing succeeds
    LaunchedEffect(navigateToChat) {
        if (navigateToChat) {
            Timber.d("PairingScreen: Navigating to chat")
            onPairingSuccess("")
            viewModel.navigationHandled()
        }
    }
    
    Box(
        modifier = Modifier
            .fillMaxSize()
            .background(Color(0xFF0F172A))
    ) {
        when (val state = uiState) {
            is PairingViewModel.UiState.Scanning -> {
                // Show camera preview full screen
                CameraPreviewScreenComposable(
                    onQRScanned = { qrData ->
                        Timber.d("PairingScreen: QR scanned with data: $qrData")
                        viewModel.onQRCodeScanned(
                            serverUrl = qrData.server_url,
                            deviceId = qrData.device_id,
                            pin = qrData.pin
                        )
                    },
                    onClose = {
                        Timber.d("PairingScreen: Camera closed")
                        viewModel.cancel()
                    }
                )
            }
            
            is PairingViewModel.UiState.Success -> {
                // Show success overlay
                SuccessOverlay(
                    deviceName = state.deviceName,
                    onContinue = { onPairingSuccess("") }
                )
            }
            
            is PairingViewModel.UiState.Error -> {
                // Main UI with error message
                MainPairingUI(
                    tab = tab,
                    serverUrl = serverUrl,
                    onServerUrlChange = { serverUrl = it },
                    pin = pin,
                    onPinChange = { pin = it },
                    isLoading = false,
                    onQRScanStart = { viewModel.startScanning() },
                    onManualPair = {
                        viewModel.onManualPairingRequested(serverUrl, pin)
                    },
                    onTabChange = { tab = it },
                    errorMessage = state.message,
                    onRetry = { viewModel.retryPairing() }
                )
            }
            
            is PairingViewModel.UiState.Processing -> {
                // Main UI with loading state
                MainPairingUI(
                    tab = tab,
                    serverUrl = serverUrl,
                    onServerUrlChange = { serverUrl = it },
                    pin = pin,
                    onPinChange = { pin = it },
                    isLoading = true,
                    onQRScanStart = { viewModel.startScanning() },
                    onManualPair = {
                        viewModel.onManualPairingRequested(serverUrl, pin)
                    },
                    onTabChange = { tab = it },
                    errorMessage = ""
                )
            }
            
            is PairingViewModel.UiState.Idle -> {
                // Main pairing UI
                MainPairingUI(
                    tab = tab,
                    serverUrl = serverUrl,
                    onServerUrlChange = { serverUrl = it },
                    pin = pin,
                    onPinChange = { pin = it },
                    isLoading = false,
                    onQRScanStart = { viewModel.startScanning() },
                    onManualPair = {
                        viewModel.onManualPairingRequested(serverUrl, pin)
                    },
                    onTabChange = { tab = it },
                    errorMessage = ""
                )
            }
        }
    }
}

@Composable
fun MainPairingUI(
    tab: Int,
    serverUrl: String,
    onServerUrlChange: (String) -> Unit,
    pin: String,
    onPinChange: (String) -> Unit,
    isLoading: Boolean,
    onQRScanStart: () -> Unit,
    onManualPair: () -> Unit,
    onTabChange: (Int) -> Unit,
    errorMessage: String,
    onRetry: (() -> Unit)? = null
) {
    val tabs = listOf("QR Code", "Manual Entry")
    
    Column(
        modifier = Modifier
            .fillMaxSize()
            .verticalScroll(rememberScrollState())
            .padding(16.dp),
        horizontalAlignment = Alignment.CenterHorizontally
    ) {
        // Header
        Spacer(modifier = Modifier.height(32.dp))
        Text(
            "CIPHER",
            fontSize = 40.sp,
            fontWeight = FontWeight.Bold,
            color = Color(0xFF6366F1)
        )
        Spacer(modifier = Modifier.height(8.dp))
        Text(
            "Connect to your desktop companion",
            fontSize = 14.sp,
            color = Color(0xFF94A3B8),
            fontWeight = FontWeight.Medium
        )
        
        Spacer(modifier = Modifier.height(32.dp))
        
        // Tabs
        TabRow(
            selectedTabIndex = tab,
            modifier = Modifier
                .fillMaxWidth()
                .background(Color(0xFF1E293B), RoundedCornerShape(8.dp))
        ) {
            tabs.forEachIndexed { index, title ->
                Tab(
                    selected = tab == index,
                    onClick = { onTabChange(index) },
                    text = {
                        Text(
                            title,
                            fontWeight = FontWeight.SemiBold,
                            fontSize = 14.sp
                        )
                    },
                    unselectedContentColor = Color(0xFF64748B),
                    selectedContentColor = Color.White
                )
            }
        }
        
        Spacer(modifier = Modifier.height(24.dp))
        
        when (tab) {
            0 -> QRCodeTab(
                isLoading = isLoading,
                onScanClick = onQRScanStart
            )
            1 -> ManualEntryTab(
                serverUrl = serverUrl,
                onServerUrlChange = onServerUrlChange,
                pin = pin,
                onPinChange = onPinChange,
                isLoading = isLoading,
                onPair = onManualPair
            )
        }
        
        // Error message
        if (errorMessage.isNotEmpty()) {
            Spacer(modifier = Modifier.height(16.dp))
            Card(
                modifier = Modifier
                    .fillMaxWidth()
                    .background(
                        Color(0xFF7F1D1D),
                        RoundedCornerShape(8.dp)
                    )
            ) {
                Column(
                    modifier = Modifier.padding(12.dp)
                ) {
                    Text(
                        errorMessage,
                        fontSize = 12.sp,
                        color = Color(0xFFFCA5A5)
                    )
                    
                    if (onRetry != null) {
                        Spacer(modifier = Modifier.height(8.dp))
                        Button(
                            onClick = onRetry,
                            modifier = Modifier.align(Alignment.End),
                            colors = ButtonDefaults.buttonColors(
                                containerColor = Color(0xFF991B1B)
                            )
                        ) {
                            Text("Retry", fontSize = 12.sp)
                        }
                    }
                }
            }
        }
        
        Spacer(modifier = Modifier.weight(1f))
    }
}

@Composable
fun SuccessOverlay(
    deviceName: String,
    onContinue: () -> Unit
) {
    Box(
        modifier = Modifier.fillMaxSize(),
        contentAlignment = Alignment.Center
    ) {
        Card(
            modifier = Modifier
                .width(300.dp)
                .background(Color(0xFF1E293B), RoundedCornerShape(12.dp)),
            shape = RoundedCornerShape(12.dp)
        ) {
            Column(
                modifier = Modifier
                    .fillMaxWidth()
                    .padding(24.dp),
                horizontalAlignment = Alignment.CenterHorizontally,
                verticalArrangement = Arrangement.Center
            ) {
                Text(
                    "✓ Pairing Successful",
                    fontSize = 20.sp,
                    fontWeight = FontWeight.Bold,
                    color = Color(0xFF10B981)
                )
                
                Spacer(modifier = Modifier.height(16.dp))
                
                Text(
                    "Connected to $deviceName",
                    fontSize = 14.sp,
                    color = Color(0xFF94A3B8)
                )
                
                Spacer(modifier = Modifier.height(24.dp))
                
                Button(
                    onClick = onContinue,
                    modifier = Modifier
                        .fillMaxWidth()
                        .height(48.dp),
                    colors = ButtonDefaults.buttonColors(
                        containerColor = Color(0xFF6366F1)
                    ),
                    shape = RoundedCornerShape(8.dp)
                ) {
                    Text("Start Chatting", fontSize = 14.sp, fontWeight = FontWeight.SemiBold)
                }
            }
        }
    }
}
                
                when (tab) {
                    0 -> QRCodeTab(
                        isLoading = isLoading,
                        onScanClick = { showCamera = true }
                    )
                    1 -> ManualEntryTab(
                        serverUrl = serverUrl,
                        onServerUrlChange = { serverUrl = it },
                        pin = pin,
                        onPinChange = { pin = it },
                        isLoading = isLoading,
                        onPair = {
                            coroutineScope.launch {
                                isLoading = true
                                errorMessage = ""
                                
                                val deviceId = UUID.randomUUID().toString().substring(0, 8)
                                val device = DeviceInfo(
                                    deviceId = deviceId,
                                    deviceName = "Android Phone",
                                    deviceType = "phone",
                                    os = "Android",
                                    appVersion = "0.4.0"
                                )
                                
                                val result = repository.requestPairing(
                                    serverUrl = serverUrl,
                                    device = device,
                                    pin = pin,
                                    publicKey = "pk_temp"
                                )
                                
                                result.onSuccess { response ->
                                    Timber.d("Pairing successful!")
                                    onPairingSuccess(response.token ?: "")
                                }.onFailure { e ->
                                    errorMessage = "Pairing failed: ${e.message}"
                                    isLoading = false
                                }
                            }
                        }
                    )
                }
                
                // Error message
                if (errorMessage.isNotEmpty()) {
                    Spacer(modifier = Modifier.height(16.dp))
                    Card(
                        modifier = Modifier
                            .fillMaxWidth()
                            .background(
                                Color(0xFF7F1D1D),
                                RoundedCornerShape(8.dp)
                            )
                    ) {
                        Text(
                            errorMessage,
                            fontSize = 12.sp,
                            color = Color(0xFFFCA5A5),
                            modifier = Modifier.padding(12.dp)
                        )
                    }
                }
                
                Spacer(modifier = Modifier.weight(1f))
            }
        }
    }
}

@Composable
fun QRCodeTab(
    isLoading: Boolean,
    onScanClick: () -> Unit
) {
    Column(
        horizontalAlignment = Alignment.CenterHorizontally,
        modifier = Modifier.fillMaxWidth()
    ) {
        if (isLoading) {
            CircularProgressIndicator(
                color = Color(0xFF6366F1),
                modifier = Modifier.size(64.dp)
            )
        } else {
            // QR scanner placeholder
            Card(
                modifier = Modifier
                    .fillMaxWidth()
                    .height(300.dp)
                    .background(Color(0xFF1E293B), RoundedCornerShape(12.dp)),
                shape = RoundedCornerShape(12.dp)
            ) {
                Box(
                    modifier = Modifier
                        .fillMaxSize()
                        .background(Color(0xFF0F172A)),
                    contentAlignment = Alignment.Center
                ) {
                    Column(
                        horizontalAlignment = Alignment.CenterHorizontally,
                        verticalArrangement = Arrangement.Center
                    ) {
                        Icon(
                            Icons.Default.Camera,
                            contentDescription = "Camera",
                            modifier = Modifier.size(64.dp),
                            tint = Color(0xFF6366F1)
                        )
                        Spacer(modifier = Modifier.height(8.dp))
                        Text(
                            "Point camera at QR code",
                            fontSize = 14.sp,
                            color = Color(0xFF94A3B8)
                        )
                    }
                }
            }
        }
        
        Spacer(modifier = Modifier.height(24.dp))
        
        Button(
            onClick = onScanClick,
            modifier = Modifier
                .fillMaxWidth()
                .height(48.dp),
            colors = ButtonDefaults.buttonColors(
                containerColor = Color(0xFF6366F1),
                contentColor = Color.White
            ),
            shape = RoundedCornerShape(8.dp),
            enabled = !isLoading
        ) {
            Text("Start Scanning")
        }
    }
}

@Composable
fun ManualEntryTab(
    serverUrl: String,
    onServerUrlChange: (String) -> Unit,
    pin: String,
    onPinChange: (String) -> Unit,
    isLoading: Boolean,
    onPair: () -> Unit
) {
    Column(
        modifier = Modifier.fillMaxWidth()
    ) {
        // Server URL input
        OutlinedTextField(
            value = serverUrl,
            onValueChange = onServerUrlChange,
            label = { Text("Server URL") },
            modifier = Modifier
                .fillMaxWidth()
                .height(56.dp),
            singleLine = true,
            placeholder = { Text("https://192.168.1.100:8000") },
            leadingIcon = {
                Icon(Icons.Default.Edit, contentDescription = "URL")
            }
        )
        
        Spacer(modifier = Modifier.height(16.dp))
        
        // PIN input
        OutlinedTextField(
            value = pin,
            onValueChange = { if (it.length <= 6) onPinChange(it) },
            label = { Text("6-Digit PIN") },
            modifier = Modifier
                .fillMaxWidth()
                .height(56.dp),
            singleLine = true,
            placeholder = { Text("123456") }
        )
        
        Spacer(modifier = Modifier.height(24.dp))
        
        Button(
            onClick = onPair,
            modifier = Modifier
                .fillMaxWidth()
                .height(48.dp),
            colors = ButtonDefaults.buttonColors(
                containerColor = Color(0xFF6366F1),
                contentColor = Color.White
            ),
            shape = RoundedCornerShape(8.dp),
            enabled = !isLoading && serverUrl.isNotEmpty() && pin.length == 6
        ) {
            if (isLoading) {
                CircularProgressIndicator(
                    modifier = Modifier.size(20.dp),
                    color = Color.White
                )
            } else {
                Text("Pair Device")
            }
        }
    }
}

data class QRScanData(
    val server_url: String,
    val device_id: String,
    val pin: String
)
