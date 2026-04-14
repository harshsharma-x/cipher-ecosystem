package com.cipher.app.ui.pairing

import android.Manifest
import androidx.camera.core.CameraSelector
import androidx.camera.core.ImageAnalysis
import androidx.camera.core.ImageCapture
import androidx.camera.core.Preview
import androidx.camera.lifecycle.ProcessCameraProvider
import androidx.camera.view.PreviewView
import androidx.compose.foundation.background
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.Close
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import androidx.compose.ui.viewinterop.AndroidView
import androidx.core.content.ContextCompat
import androidx.lifecycle.compose.LocalLifecycleOwner
import com.google.accompanist.permissions.ExperimentalPermissionsApi
import com.google.accompanist.permissions.isGranted
import com.google.accompanist.permissions.rememberPermissionState
import com.google.mlkit.vision.barcode.BarcodeScannerOptions
import com.google.mlkit.vision.barcode.BarcodeScanning
import com.google.mlkit.vision.barcode.common.Barcode
import com.google.mlkit.vision.common.InputImage
import com.squareup.moshi.Moshi
import timber.log.Timber
import java.util.concurrent.ExecutorService
import java.util.concurrent.Executors

data class QRCodePayload(
    val server_url: String,
    val device_id: String,
    val pin: String
)

@OptIn(ExperimentalPermissionsApi::class)
@Composable
fun CameraPreviewScreen(
    onQRScanned: (QRScanData) -> Unit,
    onClose: () -> Unit,
    moshi: Moshi
) {
    val context = LocalContext.current
    val lifecycleOwner = LocalLifecycleOwner.current
    val cameraPermissionState = rememberPermissionState(Manifest.permission.CAMERA)
    var scanningState by remember { mutableStateOf<ScanningState>(ScanningState.Idle) }
    
    LaunchedEffect(Unit) {
        if (!cameraPermissionState.status.isGranted) {
            cameraPermissionState.launchPermissionRequest()
        }
    }
    
    Box(
        modifier = Modifier
            .fillMaxSize()
            .background(Color(0xFF0F172A))
    ) {
        if (cameraPermissionState.status.isGranted) {
            CameraView(
                context = context,
                lifecycleOwner = lifecycleOwner,
                onQRScanned = { qrData ->
                    scanningState = ScanningState.Processing
                    try {
                        val adapter = moshi.adapter(QRCodePayload::class.java)
                        val payload = adapter.fromJson(qrData)
                        if (payload != null) {
                            onQRScanned(QRScanData(
                                server_url = payload.server_url,
                                device_id = payload.device_id,
                                pin = payload.pin
                            ))
                        } else {
                            scanningState = ScanningState.Error("Invalid QR code format")
                        }
                    } catch (e: Exception) {
                        Timber.e(e, "Failed to parse QR code")
                        scanningState = ScanningState.Error("Invalid QR code: ${e.message}")
                    }
                },
                modifier = Modifier.fillMaxSize()
            )
        } else {
            Box(
                modifier = Modifier.fillMaxSize(),
                contentAlignment = Alignment.Center
            ) {
                Text(
                    "Camera permission required. Please enable it in settings.",
                    fontSize = 16.sp,
                    color = Color(0xFF94A3B8)
                )
            }
        }
        
        // Close button
        FloatingActionButton(
            onClick = onClose,
            modifier = Modifier
                .align(Alignment.TopEnd)
                .padding(16.dp),
            containerColor = Color(0xFF6366F1),
            contentColor = Color.White
        ) {
            Icon(Icons.Default.Close, contentDescription = "Close")
        }
        
        // Status overlay
        when (val state = scanningState) {
            is ScanningState.Processing -> {
                Box(
                    modifier = Modifier
                        .fillMaxSize()
                        .background(Color.Black.copy(alpha = 0.7f)),
                    contentAlignment = Alignment.Center
                ) {
                    Card(
                        modifier = Modifier
                            .width(200.dp)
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
                            CircularProgressIndicator(
                                color = Color(0xFF6366F1),
                                modifier = Modifier.size(48.dp)
                            )
                            Spacer(modifier = Modifier.height(16.dp))
                            Text(
                                "Processing QR...",
                                fontSize = 14.sp,
                                fontWeight = FontWeight.SemiBold,
                                color = Color.White
                            )
                        }
                    }
                }
            }
            is ScanningState.Error -> {
                Box(
                    modifier = Modifier
                        .fillMaxSize()
                        .background(Color.Black.copy(alpha = 0.7f)),
                    contentAlignment = Alignment.Center
                ) {
                    Card(
                        modifier = Modifier
                            .width(280.dp)
                            .background(Color(0xFF7F1D1D), RoundedCornerShape(12.dp)),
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
                                state.message,
                                fontSize = 14.sp,
                                color = Color(0xFFFCA5A5)
                            )
                            Spacer(modifier = Modifier.height(16.dp))
                            Button(
                                onClick = { scanningState = ScanningState.Idle },
                                colors = ButtonDefaults.buttonColors(
                                    containerColor = Color(0xFF6366F1)
                                )
                            ) {
                                Text("Try Again")
                            }
                        }
                    }
                }
            }
            is ScanningState.Idle -> {}
        }
    }
}

sealed class ScanningState {
    object Idle : ScanningState()
    object Processing : ScanningState()
    data class Error(val message: String) : ScanningState()
}

@Composable
fun CameraView(
    context: android.content.Context,
    lifecycleOwner: androidx.lifecycle.LifecycleOwner,
    onQRScanned: (String) -> Unit,
    modifier: Modifier = Modifier
) {
    val previewView = remember { PreviewView(context) }
    val cameraExecutor = remember { Executors.newSingleThreadExecutor() }
    var isScanning by remember { mutableStateOf(false) }
    
    LaunchedEffect(Unit) {
        val cameraProviderFuture = ProcessCameraProvider.getInstance(context)
        
        cameraProviderFuture.addListener({
            val cameraProvider = cameraProviderFuture.get()
            
            val preview = Preview.Builder().build().also {
                it.setSurfaceProvider(previewView.surfaceProvider)
            }
            
            val imageAnalyzer = ImageAnalysis.Builder()
                .setBackpressureStrategy(ImageAnalysis.STRATEGY_KEEP_ONLY_LATEST)
                .build()
                .also { imageAnalysis ->
                    imageAnalysis.setAnalyzer(cameraExecutor) { imageProxy ->
                        if (!isScanning) {
                            isScanning = true
                            val rotationDegrees = imageProxy.imageInfo.rotationDegrees
                            val image = InputImage.fromMediaImage(
                                imageProxy.image!!,
                                rotationDegrees
                            )
                            
                            val options = BarcodeScannerOptions.Builder()
                                .setBarcodeFormats(Barcode.FORMAT_QR_CODE)
                                .build()
                            val scanner = BarcodeScanning.getClient(options)
                            
                            scanner.process(image)
                                .addOnSuccessListener { barcodes ->
                                    for (barcode in barcodes) {
                                        if (barcode.format == Barcode.FORMAT_QR_CODE) {
                                            val rawValue = barcode.rawValue
                                            if (rawValue != null) {
                                                Timber.d("QR code detected: $rawValue")
                                                onQRScanned(rawValue)
                                            }
                                        }
                                    }
                                    isScanning = false
                                }
                                .addOnFailureListener { e ->
                                    Timber.e(e, "Barcode scanning failed")
                                    isScanning = false
                                }
                                .addOnCompleteListener {
                                    imageProxy.close()
                                }
                        } else {
                            imageProxy.close()
                        }
                    }
                }
            
            val cameraSelector = CameraSelector.DEFAULT_BACK_CAMERA
            
            try {
                cameraProvider.unbindAll()
                cameraProvider.bindToLifecycle(
                    lifecycleOwner,
                    cameraSelector,
                    preview,
                    imageAnalyzer
                )
            } catch (e: Exception) {
                Timber.e(e, "Camera binding failed")
            }
        }, ContextCompat.getMainExecutor(context))
    }
    
    AndroidView(
        factory = { previewView },
        modifier = modifier
    )
}

/**
 * Wrapper composable for camera preview that uses Moshi for JSON deserialization.
 */
@Composable
fun CameraPreviewScreenComposable(
    onQRScanned: (QRScanData) -> Unit,
    onClose: () -> Unit,
    moshi: com.squareup.moshi.Moshi = com.cipher.app.data.network.MoshiBuilder.build()
) {
    CameraPreviewScreen(
        onQRScanned = onQRScanned,
        onClose = onClose,
        moshi = moshi
    )
}
