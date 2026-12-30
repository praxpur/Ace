package com.praxpur.ace

import org.junit.Assert.*
import org.junit.Test

class PortalTest {
    @Test fun officialHttpsHostsPass() {
        assertTrue(Portal.CHAOXING.accepts(Portal.CHAOXING.home))
        assertTrue(Portal.CHAOXING.accepts("https://passport2.chaoxing.com/login"))
        assertTrue(Portal.ZHIHUI.accepts(Portal.ZHIHUI.home))
        assertTrue(Portal.ZHIHUI.accepts("https://passport.zhihuishu.com/login"))
        assertTrue(Portal.ZHIHUI.accepts("HTTPS://ZHihuishu.COM:443/"))
    }
    @Test fun deniesLookalikesAndUnsafeSchemes() {
        listOf("http://i.chaoxing.com", "https://chaoxing.com.evil.example", "https://evilchaoxing.com",
            "https://chaoxing.com@evil.example/", "https://evil.example@chaoxing.com/",
            "https://chaoxing.com:8080", "javascript:alert(1)", "file:///etc/hosts",
            "content://chaoxing.com/", "intent://chaoxing.com", "https://chaoxing.com%2eexample",
            "https://", null).forEach { assertFalse(it, Portal.CHAOXING.accepts(it)) }
    }
    @Test fun platformsAreNotInterchangeable() {
        assertFalse(Portal.CHAOXING.accepts(Portal.ZHIHUI.home))
        assertFalse(Portal.ZHIHUI.accepts(Portal.CHAOXING.home))
    }
}
