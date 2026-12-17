package com.gmvpn.engine

import org.junit.jupiter.api.Assertions.assertEquals
import org.junit.jupiter.api.Assertions.assertTrue
import org.junit.jupiter.api.Assertions.assertThrows
import org.junit.jupiter.api.Test

class ShareLinkParserTest {
    @Test fun parsesVlessRealityWebSocketAndRendersIt() {
        val descriptor = ShareLinkParser.parseDescriptor(
            "vless://00000000-0000-0000-0000-000000000001@edge.example:443" +
                "?encryption=none&security=reality&sni=www.example&fp=chrome" +
                "&pbk=public-key&sid=0123456789abcdef&type=ws&host=cdn.example&path=%2Fgate"
        )
        assertEquals("vless", descriptor["protocol"])
        assertEquals("edge.example", descriptor["server"])
        assertEquals("reality", descriptor["security"])
        assertEquals("public-key", descriptor["publicKey"])
        assertEquals("ws", descriptor["transport"])
        assertEquals("/gate", descriptor["path"])
        assertEquals("cdn.example", descriptor["host"])
        SingBoxRenderer.renderOutbound(descriptor)
    }

    @Test fun parsesTrojanGrpcTlsAndRendersIt() {
        val descriptor = ShareLinkParser.parseDescriptor(
            "trojan://p%40ss%3Aword@edge.example:443?security=tls&sni=www.example" +
                "&fp=chrome&type=grpc&serviceName=tunnel"
        )
        assertEquals("p@ss:word", descriptor["password"])
        assertEquals("grpc", descriptor["transport"])
        assertEquals("tunnel", descriptor["serviceName"])
        SingBoxRenderer.renderOutbound(descriptor)
    }

    @Test fun parsesSip002ShadowsocksBase64Credentials() {
        val descriptor = ShareLinkParser.parseDescriptor(
            "ss://YWVzLTI1Ni1nY206cGFzcw==@edge.example:8388#test"
        )
        assertEquals("shadowsocks", descriptor["protocol"])
        assertEquals("aes-256-gcm", descriptor["method"])
        assertEquals("pass", descriptor["password"])
        SingBoxRenderer.renderOutbound(descriptor)
    }

    @Test fun parsesHysteria2WithSalamanderObfs() {
        val descriptor = ShareLinkParser.parseDescriptor(
            "hysteria2://secret@edge.example:443?sni=www.example&obfs=salamander" +
                "&obfs-password=obfs-secret&insecure=1&up=20&down=100"
        )
        assertEquals("hysteria2", descriptor["protocol"])
        assertEquals("secret", descriptor["auth"])
        assertEquals("salamander", descriptor["obfs"])
        assertEquals("obfs-secret", descriptor["obfsPassword"])
        assertTrue(descriptor["insecure"] == true)
        SingBoxRenderer.renderOutbound(descriptor)
    }

    @Test fun parsesModernVmessUri() {
        val descriptor = ShareLinkParser.parseDescriptor(
            "vmess://00000000-0000-0000-0000-000000000001@edge.example:443" +
                "?encryption=auto&security=tls&sni=www.example&type=ws&path=%2F"
        )
        assertEquals("vmess", descriptor["protocol"])
        assertEquals("auto", descriptor["cipher"])
        assertEquals(0, descriptor["alterId"])
        SingBoxRenderer.renderOutbound(descriptor)
    }

    @Test fun rejectsUnsupportedProtocolsExplicitly() {
        val error = assertThrows(ConversionException::class.java) {
            ShareLinkParser.parseDescriptor("ssr://YWJj")
        }
        assertEquals("UNSUPPORTED_PROTOCOL", error.code)
    }
    @Test fun parsesVlessRealityXhttpForXrayFallback() {
        val descriptor = ShareLinkParser.parseDescriptor(
            "vless://00000000-0000-0000-0000-000000000001@edge.example:443" +
                "?security=reality&sni=cdn.example&fp=chrome&pbk=public-key&sid=abcd" +
                "&type=xhttp&host=cdn.example&path=%2Fedge&mode=packet-up"
        )
        assertEquals("xhttp", descriptor["transport"])
        assertEquals("packet-up", descriptor["mode"])
        assertEquals("/edge", descriptor["path"])
        val outbound = XrayRenderer.renderOutbound(descriptor)
        val stream = outbound["streamSettings"] as Map<*, *>
        assertEquals("xhttp", stream["network"])
    }

    @Test fun parsesGrpcAuthorityAndRoutesItToXray() {
        val descriptor = ShareLinkParser.parseDescriptor(
            "trojan://synthetic@edge.example:443?security=tls&type=grpc" +
                "&serviceName=tunnel&authority=grpc.example&mode=multi"
        )
        assertEquals("grpc.example", descriptor["authority"])
        assertEquals("multi", descriptor["mode"])
        val stream = XrayRenderer.renderOutbound(descriptor)["streamSettings"] as Map<*, *>
        val grpc = stream["grpcSettings"] as Map<*, *>
        assertEquals("tunnel", grpc["serviceName"])
        assertEquals("grpc.example", grpc["authority"])
        assertEquals(true, grpc["multiMode"])
    }

}
