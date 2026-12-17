package com.gmvpn.engine

import kotlin.test.Test
import kotlin.test.assertEquals
import kotlin.test.assertFailsWith

class XrayRendererTest {
    private val vlessRealityXhttp = mapOf<String, Any?>(
        "schemaVersion" to 1, "protocol" to "vless", "server" to "edge.example",
        "port" to 443, "uuid" to "00000000-0000-0000-0000-000000000001",
        "security" to "reality", "sni" to "cdn.example", "fingerprint" to "chrome",
        "publicKey" to "synthetic-public-key", "shortId" to "abcd",
        "transport" to "xhttp", "host" to "cdn.example", "path" to "/edge",
        "mode" to "packet-up", "flow" to "xtls-rprx-vision"
    )

    @Test fun vlessRealityXhttpPreservesTransportAndReality() {
        val out = XrayRenderer.renderOutbound(vlessRealityXhttp)
        assertEquals("vless", out["protocol"])
        val stream = out["streamSettings"] as Map<*, *>
        assertEquals("xhttp", stream["network"])
        assertEquals("reality", stream["security"])
        val xhttp = stream["xhttpSettings"] as Map<*, *>
        assertEquals("/edge", xhttp["path"])
        assertEquals("packet-up", xhttp["mode"])
        val reality = stream["realitySettings"] as Map<*, *>
        assertEquals("abcd", reality["shortId"])
    }

    @Test fun vmessWebsocketTlsMapsHostHeader() {
        val out = XrayRenderer.renderOutbound(mapOf(
            "schemaVersion" to 1, "protocol" to "vmess", "server" to "vmess.example",
            "port" to 443, "uuid" to "synthetic-id", "alterId" to 0,
            "cipher" to "auto", "security" to "tls", "sni" to "vmess.example",
            "transport" to "ws", "host" to "cdn.example", "path" to "/ws"
        ))
        val stream = out["streamSettings"] as Map<*, *>
        val ws = stream["wsSettings"] as Map<*, *>
        assertEquals(mapOf("Host" to "cdn.example"), ws["headers"])
        assertEquals("tls", stream["security"])
    }

    @Test fun trojanGrpcRequiresServiceName() {
        val out = XrayRenderer.renderOutbound(mapOf(
            "schemaVersion" to 1, "protocol" to "trojan", "server" to "trojan.example",
            "port" to 443, "password" to "synthetic", "security" to "tls",
            "transport" to "grpc", "serviceName" to "tunnel"
        ))
        val stream = out["streamSettings"] as Map<*, *>
        val grpc = stream["grpcSettings"] as Map<*, *>
        assertEquals("tunnel", grpc["serviceName"])
    }

    @Test fun unknownFieldsFailClosed() {
        val error = assertFailsWith<ConversionException> {
            XrayRenderer.renderOutbound(vlessRealityXhttp + ("futureOption" to "value"))
        }
        assertEquals("UNSUPPORTED_FEATURE", error.code)
    }

    @Test fun unsupportedProtocolsAreNotRoutedToXray() {
        listOf("hysteria2", "shadowsocksr", "tuic").forEach { protocol ->
            val error = assertFailsWith<ConversionException> {
                XrayRenderer.renderOutbound(mapOf("protocol" to protocol))
            }
            assertEquals("UNSUPPORTED_PROTOCOL", error.code)
        }
    }

    @Test fun localSocksInboundIsRendered() {
        val config = XrayRenderer.renderConfig(vlessRealityXhttp, 10808)
        val inbound = (config["inbounds"] as List<*>).first() as Map<*, *>
        assertEquals(10808, inbound["port"])
        assertEquals("socks", inbound["protocol"])
    }
}
