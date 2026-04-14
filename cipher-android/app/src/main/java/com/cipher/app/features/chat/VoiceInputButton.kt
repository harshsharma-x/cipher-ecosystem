package com.cipher.app.features.chat

import androidx.compose.animation.animateColorAsState
import androidx.compose.animation.animateContentSize
import androidx.compose.animation.core.Spring
import androidx.compose.animation.core.spring
import androidx.compose.foundation.background
import androidx.compose.foundation.interaction.MutableInteractionSource
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.selection.selectable
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.Mic
import androidx.compose.material.icons.filled.MicOff
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.collectAsState
import androidx.compose.runtime.getValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.font.FontSize
import androidx.compose.ui.text.font.FontStyle
import androidx.compose.ui.unit.dp
import androidx.lifecycle.viewmodel.compose.viewModel

@Composable
fun VoiceInputButton(
    viewModel: VoiceInputViewModel = viewModel(),
    onTextRecognized: (String) -> Unit
) {
    val voiceState by viewModel.voiceState.collectAsState()
    val recognizedText by viewModel.recognizedText.collectAsState()
    val partialResults by viewModel.partialResults.collectAsState()
    
    // Trigger callback when text is recognized
    LaunchedEffect(recognizedText) {
        if (recognizedText.isNotEmpty()) {
            onTextRecognized(recognizedText)
            // Clear after callback to prevent duplicate triggers
            viewModel.clearRecognizedText()
        }
    }
    
    Column(
        modifier = Modifier.animateContentSize(
            animationSpec = spring(stiffness = Spring.StiffnessLow)
        ),
        horizontalAlignment = Alignment.CenterHorizontally,
        verticalArrangement = Arrangement.spacedBy(8.dp)
    ) {
        // Mic Button with visual feedback
        MicButton(
            voiceState = voiceState,
            onMicClick = {
                when (voiceState) {
                    is VoiceState.Idle, is VoiceState.Error -> viewModel.startListening()
                    is VoiceState.Listening -> viewModel.stopListening()
                    is VoiceState.Processing -> {} // Do nothing while processing
                    is VoiceState.Success -> viewModel.startListening()
                }
            }
        )
        
        // Partial results display
        if (partialResults.isNotEmpty()) {
            PartialResultsDisplay(text = partialResults)
        }
        
        // Status messages
        when (voiceState) {
            is VoiceState.Listening -> {
                StatusBadge("Listening...", Color(0xFF4CAF50))
            }
            is VoiceState.Processing -> {
                StatusBadge("Processing...", Color(0xFF2196F3))
            }
            is VoiceState.Error -> {
                val errorState = voiceState as VoiceState.Error
                StatusBadge(errorState.message, Color(0xFFF44336))
            }
            is VoiceState.Success -> {
                val successState = voiceState as VoiceState.Success
                StatusBadge("✓ Got it!", Color(0xFF4CAF50))
            }
            is VoiceState.Idle -> {
                // Show nothing when idle
            }
        }
    }
}

@Composable
private fun MicButton(
    voiceState: VoiceState,
    onMicClick: () -> Unit
) {
    val isListening = voiceState is VoiceState.Listening
    val isProcessing = voiceState is VoiceState.Processing
    val hasError = voiceState is VoiceState.Error
    
    val backgroundColor by animateColorAsState(
        targetValue = when {
            isListening -> Color(0xFFF44336) // Red when listening
            isProcessing -> Color(0xFF2196F3) // Blue when processing
            hasError -> Color(0xFFFF9800) // Orange on error
            else -> MaterialTheme.colorScheme.surfaceVariant // Default gray
        }
    )
    
    Box(
        modifier = Modifier
            .size(60.dp)
            .clip(CircleShape)
            .background(backgroundColor)
            .selectable(
                selected = false,
                onClick = onMicClick,
                interactionSource = MutableInteractionSource(),
                indication = null
            ),
        contentAlignment = Alignment.Center
    ) {
        when {
            isProcessing -> {
                CircularProgressIndicator(
                    modifier = Modifier.size(40.dp),
                    color = Color.White,
                    strokeWidth = 3.dp
                )
            }
            isListening -> {
                Icon(
                    imageVector = Icons.Filled.Mic,
                    contentDescription = "Stop recording",
                    tint = Color.White,
                    modifier = Modifier.size(32.dp)
                )
            }
            else -> {
                Icon(
                    imageVector = Icons.Filled.MicOff,
                    contentDescription = "Start recording",
                    tint = Color.White,
                    modifier = Modifier.size(32.dp)
                )
            }
        }
    }
}

@Composable
private fun PartialResultsDisplay(text: String) {
    Box(
        modifier = Modifier
            .background(
                color = MaterialTheme.colorScheme.surfaceVariant,
                shape = MaterialTheme.shapes.small
            )
            .padding(vertical = 8.dp, horizontal = 12.dp)
    ) {
        Text(
            text = text,
            style = MaterialTheme.typography.bodySmall,
            color = MaterialTheme.colorScheme.onSurfaceVariant
        )
    }
}

@Composable
private fun StatusBadge(
    text: String,
    backgroundColor: Color
) {
    Box(
        modifier = Modifier
            .background(
                color = backgroundColor.copy(alpha = 0.2f),
                shape = MaterialTheme.shapes.small
            )
            .padding(vertical = 6.dp, horizontal = 10.dp)
    ) {
        Text(
            text = text,
            style = MaterialTheme.typography.labelSmall,
            color = backgroundColor,
            fontSize = MaterialTheme.typography.labelSmall.fontSize
        )
    }
}
