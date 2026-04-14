#!/bin/bash
# CIPHER Android Build Script
# This script generates the APK for deployment

set -e

PROJECT_DIR="/home/snakeeyes/Desktop/Jarvis/cipher-android"
BUILD_DIR="$PROJECT_DIR/build"
APK_DEBUG="$BUILD_DIR/outputs/apk/debug/app-debug.apk"
APK_RELEASE="$BUILD_DIR/outputs/apk/release/app-release.apk"

echo "╔════════════════════════════════════════════════════════════════╗"
echo "║           🚀 CIPHER ANDROID - BUILD SCRIPT                    ║"
echo "╚════════════════════════════════════════════════════════════════╝"
echo

# Check requirements
echo "📋 CHECKING BUILD REQUIREMENTS..."
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"

# Check Java
if ! command -v java &> /dev/null; then
    echo "❌ Java not found!"
    exit 1
fi
JAVA_VERSION=$(java -version 2>&1 | head -1)
echo "✅ Java:     $JAVA_VERSION"

# Check Kotlin
if ! command -v kotlinc &> /dev/null; then
    echo "⚠️  Kotlin compiler not found (will use Gradle)"
fi

# Check if settings.gradle exists
if [ ! -f "$PROJECT_DIR/settings.gradle.kts" ]; then
    echo "❌ settings.gradle.kts not found!"
    exit 1
fi
echo "✅ Project:  CIPHER Android App"
echo "✅ Version:  0.4.0"

echo
echo "📦 BUILD STEPS"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"

cd "$PROJECT_DIR"

# Try to use existing wrapper if available
if [ -f "gradlew" ]; then
    echo "✅ Using existing Gradle wrapper"
    BUILD_CMD="./gradlew"
else
    echo "⚠️  Gradle wrapper not found - will need to generate"
    echo
    echo "To build the APK, run these commands:"
    echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
    echo
    echo "1. Generate Gradle wrapper (requires Gradle installed):"
    echo "   gradle wrapper --gradle-version=8.5"
    echo
    echo "2. Build Debug APK:"
    echo "   ./gradlew assembleDebug"
    echo
    echo "3. Build Release APK (requires signing config):"
    echo "   ./gradlew assembleRelease"
    echo
    echo "4. Install to connected device/emulator:"
    echo "   ./gradlew installDebug"
    echo
    echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
    exit 0
fi

echo "🔨 Building Debug APK..."
$BUILD_CMD clean assembleDebug 2>&1 | tail -20

if [ -f "$APK_DEBUG" ]; then
    SIZE=$(du -h "$APK_DEBUG" | cut -f1)
    echo "✅ Debug APK built successfully!"
    echo "   Size: $SIZE"
    echo "   Path: $APK_DEBUG"
    echo
    echo "📱 To install on Android device/emulator:"
    echo "   adb install -r \"$APK_DEBUG\""
else
    echo "❌ APK build failed"
    exit 1
fi

echo
echo "🎉 BUILD COMPLETE!"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
