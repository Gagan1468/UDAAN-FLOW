package com.udaanflow.app

import android.app.Application
import com.udaanflow.app.data.ApiClient
import com.udaanflow.app.security.SecureTokenStore

class UdaanFlowApp : Application() {
    lateinit var tokenStore: SecureTokenStore
        private set
    lateinit var apiClient: ApiClient
        private set

    override fun onCreate() {
        super.onCreate()
        tokenStore = SecureTokenStore(this)
        apiClient = ApiClient(tokenStore)
    }
}
