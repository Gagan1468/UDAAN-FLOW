package com.udaanflow.app.update

import android.content.Context
import android.content.Intent
import android.net.Uri
import android.os.Environment
import android.provider.Settings
import androidx.core.content.FileProvider
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext
import okhttp3.OkHttpClient
import okhttp3.Request
import java.io.File
import java.io.FileOutputStream
import java.security.MessageDigest
import java.util.concurrent.TimeUnit

enum class InstallResult {
    LAUNCHED,
    NEEDS_PERMISSION,
    FAILED
}

object AppUpdater {
    private val downloadClient = OkHttpClient.Builder()
        .connectTimeout(20, TimeUnit.SECONDS)
        .readTimeout(60, TimeUnit.SECONDS)
        .followRedirects(true)
        .followSslRedirects(true)
        .build()

    suspend fun downloadApk(
        context: Context,
        apkUrl: String,
        expectedSha256: String = "",
        onProgress: (Float) -> Unit
    ): File = withContext(Dispatchers.IO) {
        val dir = context.getExternalFilesDir(Environment.DIRECTORY_DOWNLOADS) ?: context.cacheDir
        if (!dir.exists()) dir.mkdirs()
        val outFile = File(dir, "udaanflow-update.apk")
        if (outFile.exists()) outFile.delete()

        val digest = MessageDigest.getInstance("SHA-256")
        val request = Request.Builder().url(apkUrl).build()
        downloadClient.newCall(request).execute().use { response ->
            if (!response.isSuccessful) {
                throw IllegalStateException("Download failed (${response.code})")
            }
            val body = response.body ?: throw IllegalStateException("Empty APK response")
            val totalBytes = body.contentLength()
            var downloaded = 0L
            val buffer = ByteArray(16 * 1024)

            body.byteStream().use { input ->
                FileOutputStream(outFile).use { output ->
                    while (true) {
                        val read = input.read(buffer)
                        if (read == -1) break
                        output.write(buffer, 0, read)
                        digest.update(buffer, 0, read)
                        downloaded += read
                        if (totalBytes > 0) {
                            onProgress((downloaded.toFloat() / totalBytes.toFloat()).coerceIn(0f, 1f))
                        }
                    }
                    output.flush()
                }
            }
        }
        val expected = expectedSha256.trim().lowercase()
        if (expected.isNotEmpty()) {
            val actual = digest.digest().joinToString("") { "%02x".format(it) }
            if (actual != expected) {
                outFile.delete()
                throw SecurityException("APK SHA-256 integrity check failed.")
            }
        }
        onProgress(1f)
        outFile
    }

    fun installApk(context: Context, apkFile: File): InstallResult {
        if (!apkFile.exists()) return InstallResult.FAILED

        if (!context.packageManager.canRequestPackageInstalls()) {
            val settingsIntent = Intent(
                Settings.ACTION_MANAGE_UNKNOWN_APP_SOURCES,
                Uri.parse("package:${context.packageName}")
            ).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
            context.startActivity(settingsIntent)
            return InstallResult.NEEDS_PERMISSION
        }

        val uri = FileProvider.getUriForFile(
            context,
            "${context.packageName}.fileprovider",
            apkFile
        )
        val installIntent = Intent(Intent.ACTION_VIEW).apply {
            setDataAndType(uri, "application/vnd.android.package-archive")
            addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION or Intent.FLAG_ACTIVITY_NEW_TASK)
        }
        context.startActivity(installIntent)
        return InstallResult.LAUNCHED
    }
}
