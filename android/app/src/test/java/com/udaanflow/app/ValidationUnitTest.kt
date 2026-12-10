package com.udaanflow.app

import com.udaanflow.app.data.EnquiryCreatePayload
import org.junit.Assert.assertEquals
import org.junit.Test

class ValidationUnitTest {
    @Test
    fun enquiryCreatePayload_defaultsToAndroidAppSource() {
        val payload = EnquiryCreatePayload(
            studentName = "Aarav",
            contactPhone = "+919876543210"
        )
        assertEquals("ANDROID_APP", payload.source)
    }
}
