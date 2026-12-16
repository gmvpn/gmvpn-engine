package com.gmvpn.engine

import kotlin.test.Test
import kotlin.test.assertEquals
import kotlin.test.assertFailsWith
import kotlin.test.assertNotNull

class SingBoxRendererTest {
    @Test fun vlessRealityAndTransportAreRendered() {
        val out = SingBoxRenderer.renderOutbound(mapOf(
            "schemaVersion" to 1, "protocol" to "vless", "server" to "edge.example", "port" to 443,
            "uuid" to "00000000-0000-0000-0000-000000000001", "security" to "reality",
            "sni" to "www.example", "fingerprint" to "chrome", "flow" to "xtls-rprx-vision",
            "publicKey" to "synthetic-public-key", "shortId" to "0123456789abcdef"
        ))
        assertEquals("vless", out["type"])
        assertEquals("xtls-rprx-vision", out["flow"])
        val tls = out["tls"] as Map<*, *>
        assertEquals(true, tls["enabled"])
        assertNotNull(tls["reality"])
    }

    @Test fun vmessWebsocketMapsHostHeader() {
        val out = SingBoxRenderer.renderOutbound(mapOf(
            "protocol" to "vmess", "server" to "vmess.example", "port" to 443,
            "uuid" to "id", "cipher" to "auto", "security" to "tls",
            "transport" to "ws", "host" to "cdn.example", "path" to "/ws"
        ))
        val transport = out["transport"] as Map<*, *>
        assertEquals(mapOf("Host" to "cdn.example"), transport["headers"])
    }

    @Test fun hysteria2InfersTlsAndConvertsBandwidth() {
        val out = SingBoxRenderer.renderOutbound(mapOf(
            "protocol" to "hysteria2", "server" to "hy.example", "port" to 443,
            "auth" to "secret", "up" to "20 Mbps", "down" to "100 Mbps"
        ))
        assertEquals(20, out["up_mbps"])
        assertEquals(100, out["down_mbps"])
        assertNotNull(out["tls"])
    }

    @Test fun legacyAliasesNormalizeWithoutCredentialLogging() {
        val descriptor = SingBoxRenderer.normalizeLegacyIdentity(mapOf(
            "protocol" to "vless", "server" to "edge.example", "port" to 443,
            "uuid" to "secret-id", "pbk" to "public", "sid" to "short", "fp" to "chrome", "type" to "ws"
        ))
        assertEquals("public", descriptor["publicKey"])
        assertEquals("short", descriptor["shortId"])
        assertEquals("ws", descriptor["transport"])
    }

    @Test fun unsupportedFieldsFailClosed() {
        val error = assertFailsWith<ConversionException> {
            SingBoxRenderer.renderOutbound(mapOf(
                "protocol" to "vless", "server" to "edge.example", "port" to 443,
                "uuid" to "id", "security" to "tls", "unknownFutureField" to "x"
            ))
        }
        assertEquals("UNSUPPORTED_FEATURE", error.code)
        assertEquals("unknownFutureField", error.field)
    }

    @Test fun ssrIsNotSilentlyDowngraded() {
        val error = assertFailsWith<ConversionException> {
            SingBoxRenderer.renderOutbound(mapOf(
                "protocol" to "shadowsocksr", "server" to "ssr.example", "port" to 8388
            ))
        }
        assertEquals("UNSUPPORTED_PROTOCOL", error.code)
    }
}
