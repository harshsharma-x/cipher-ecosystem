package com.cipher.app.features.pairing

import android.Manifest
import android.content.Context
import android.content.pm.PackageManager
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.foundation.background
import androidx.compose.foundation.layout.*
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
import androidx.camera.core.*
import androidx.camera.lifecycle.ProcessCameraProvider
import androidx.camera.view.PreviewView
import androidx.lifecycle.compose.LocalLifecycleOwner
import com.google.mlkit.vision.barcode.BarcodeScannerOptions
import com.google.mlkit.vision.barcode.BarcodeScanning
import com.google.mlkit.vision.barcode.common.Barcode
import com.google.mlkit.vision.common.InputImage
import com.squareup.moshi.Moshi
import timber.log.Timber
import java.util.concurrent.ExecutorService
import java.util.concurrent.Executors

/**
 * Composable for QR code scanning camera view.
 */
@Composable
fun CameraPreviewScreen(
    onQRScanned: (QRPairingData) -> Unit,
    onClose: () -> Unit,
    moshi: Moshi
) {
    val context = LocalContext.current
    val lifecycleOwner = LocalLifecycleOwner.current
    
    var hasCameraPermission by remember {
        mutableStateOf(
            ContextCompat.checkSelfPermission(
                context,
                Manifest.permission.CAMERA
            ) == PackageManager.PERMISSION_GRANTED
        )
    }
    
    var scannedQR by remember { mutableStateOf<QRPairingData?>(null) }
    var isScanning by remember { mutableStateOf(true) }
    
    val permissionLauncher = rememberLauncherForActivityResult(
        ActivityResultContracts.RequestPermission()
    ) { isGranted ->
        hasCameraPermission = isGranted
        if (!isGranted) {
            Timber.w("Camera permission denied")
        }
    }
    
    LaunchedEffect(key1 = true) {
        if (!hasCameraPermission) {
            permissionLauncher.launch(Manifest.permission.CAMERA)
        }
    }
    
    Box(
        modifier = Modifier
            .fillMaxSize()
            .background(Color(0xFF0F172A))
    ) {
        if (hasCameraPermission) {
            CameraPreview(
                onQRScanned = { qrData ->
                    scannedQR = qrData
                    isScanning = false
                    onQRScanned(qrData)
                },
                moshi = moshi,
                modifier = Modifier.fillMaxSize()
            )
            
            // Close button
            IconButton(
                onClick = onClose,
                modifier = Modifier
                    .align(Alignment.TopEnd)
                    .padding(16.dp)
            ) {
                Icon(
                    Icons.Default.Close,
                    contentDescription = "Close",
                    tint = Color.White,
                    modifier = Modifier.size(32.dp)
                )
            }
            
            // Scanning hint
            if (isScanning) {
                Column(
                    modifier = Modifier
                        .align(Alignment.BottomCenter)
                        .padding(24.dp)
                        .background(Color(0x99000000), shape = RoundedCornerShape(12.dp))
                        .padding(16.dp),
                    horizontalAlignment = Alignment.CenterHorizontally
                ) {
                    Text(
                        "Position QR code within frame",
                        color = Color.White,
                        fontSize = 14.sp,
                        fontWeight = FontWeight.Medium
                    )
                    Spacer(modifier = Modifier.height(8.dp))
                    LinearProgressIndicator(
                        modifier = Modifier.width(200.dp),
                        color = Color(0xFF6366F1),
                        trackColor = Color(0xFF334155)
                    )
                }
            }
        } else {
            // Permission denied UI
            Column(
                modifier = Modifier
                    .fillMaxSize()
                    .padding(24.dp),
                horizontalAlignment = Alignment.CenterHorizontally,
                verticalArrangement = Arrangement.Center
            ) {
                Text(
                    "Camera Permission Required",
                    color = Color.White,
                    fontSize = 18.sp,
                    fontWeight = FontWeight.Bold
                )
                Spacer(modifier = Modifier.height(12.dp))
                Text(
                    "CIPHER needs camera access to scan QR codes.",
                    color = Color(0xFF94A3B8),
                    fontSize = 14.sp,
                    textAlign = androidx.compose.ui.text.style.TextAlign.Center
                )
                Spacer(modifier = Modifier.height(24.dp))
                Button(
                    onClick = { permissionLauncher.launch(Manifest.permission.CAMERA) },
                    modifier = Modifier
                        .fillMaxWidth()
                        .height(48.dp),
                    colors = ButtonDefaults.buttonColors(
                        containerColor = Color(0xFF6366F1)
                    ),
                    shape = RoundedCornerShape(8.dp)
                ) {
                    Text("Grant Permission")
                }
            }
        }
    }
}

/**
 * Camera preview with ML Kit barcode detection.
 */
@Composable
fun CameraPreview(
    onQRScanned: (QRPairingData) -> Unit,
    moshi: Moshi,
    modifier: Modifier = Modifier
) {
    val context = LocalContext.current
    val lifecycleOwner = LocalLifecycleOwner.current
    
    AndroidView(
        modifier = modifier,
        factory = { ctx ->
            val previewView = PreviewView(ctx)
            val cameraExecutor: ExecutorService = Executors.newSingleThreadExecutor()
            
            val cameraProviderFuture = ProcessCameraProvider.getInstance(ctx)
            cameraProviderFuture.addListener({
                try {
                    val cameraProvider = cameraProviderFuture.get()
                    
                    // Setup preview
                    val preview = Preview.Builder()
                        .build()
                        .also { it.setSurfaceProvider(previewView.surfaceProvider) }
                    
                    // Setup image analysis
                    val imageAnalyzer = ImageAnalysis.Builder()
                        .setBackpressureStrategy(ImageAnalysis.STRATEGY_KEEP_ONLY_LATEST)
                        .build()
                        .also {
                            it.setAnalyzer(cameraExecutor) { image ->
                                processImageProxy(image, onQRScanned, moshi)
                            }
                        }
                    
                    try {
                        cameraProvider.unbindAll()
                    } catch (e: Exception) {
                        Timber.e(e, "Error unbinding camera")
                    }
                    
                    try {
                        cameraProvider.bindToLifecycle(
                            lifecycleOwner,
                            CameraSelector.DEFAULT_BACK_CAMERA,
                            preview,
                            imageAnalyzer
                        )
                    } catch (e: Exception) {
                        Timber.e(e, "Error binding camera")
                    }
                    
                } catch (e: Exception) {
                    Timber.e(e, "Camera initialization error")
                }
            }, ContextCompat.getMainExecutor(ctx))
            
            previewView
        }
    )
}

/**
 * Process camera frames for QR code detection.
 */
private fun processImageProxy(
    imageProxy: ImageProxy,
    onQRScanned: (QRPairingData) -> Unit,
    moshi: Moshi
) {
    try {
        val mediaImage = imageProxy.image
        if (mediaImage != null) {
            val image = InputImage.fromMediaImage(
                mediaImage,
                imageProxy.imageInfo.rotationDegrees
            )
            
            val scanner = BarcodeScanning.getClient(
                BarcodeScannerOptions.Builder()
                    .setBarcodeFormats(Barcode.FORMAT_QR_CODE)
                    .build()
            )
            
            scanner.process(image)
                .addOnSuccessListener { barcodes ->
                    if (barcodes.isNotEmpty()) {
                        val rawValue = barcodes[0].rawValue
                        if (rawValue != null) {
                            try {
                                val adapter = moshi.adapter(QRPairingData::class.java)
                                val pairingData = adapter.fromJson(rawValue)
                                
                                if (pairingData != null && pairingData.type == "cipher_pairing") {
                                    Timber.d("QR Scan: Successfully scanned pairing code")
                                    onQRScanned(pairingData)
                                } else {
                                    Timber.w("QR Scan: Invalid QR format")
                                }
                            } catch (e: Exception) {
                                Timber.e(e, "QR Scan: Failed to parse JSON")
                            }
                        }
                    }
                }
                .addOnFailureListener { e ->
                    Timber.e(e, "QR Scan: Detection failed")
                }
        }
    } catch (e: Exception) {
        Timber.e(e, "QR Scan: Frame processing error")
    } finally {
        imageProxy.close()
    }
}
