package com.gmvpn.engine

/**
 * Strict Kotlin Xray 26.10.31 adapter for the shared canonical descriptor.
 * This is a renderer only; callers still own native runtime lifecycle.
 */
object XrayRenderer {
    const val ENGINE_VERSION = "26.10.31"
    private val protocols = setOf("vless", "vmess", "trojan", "shadowsocks")
    private val transports = setOf("tcp", "ws", "grpc", "httpupgrade", "xhttp")

    private fun present(d: Map<String, Any?>, key: String) = d[key] != null && d[key] != ""
    private fun required(d: Map<String, Any?>, key: String): Any =
        d[key]?.takeIf { it != "" } ?: throw ConversionException("INVALID_CONFIG", key)
    private fun rejectUnknown(d: Map<String, Any?>, allowed: Set<String>) {
        d.forEach { (key, value) ->
            if (value != null && value != "" && key !in allowed)
                throw ConversionException("UNSUPPORTED_FEATURE", key)
        }
    }

    fun renderOutbound(descriptor: Map<String, Any?>): Map<String, Any?> {
        val d = descriptor.toMap()
        val protocol = (d["protocol"] as? String)?.lowercase()
            ?: throw ConversionException("INVALID_CONFIG", "protocol")
        if (protocol !in protocols) throw ConversionException("UNSUPPORTED_PROTOCOL", "protocol")
        val shared = setOf("schemaVersion", "protocol", "server", "port", "security",
            "sni", "fingerprint", "alpn", "insecure", "transport", "host", "path",
            "serviceName", "authority", "mode", "publicKey", "shortId")
        val protocolFields = when (protocol) {
            "vless" -> setOf("uuid", "flow")
            "vmess" -> setOf("uuid", "alterId", "cipher")
            "trojan" -> setOf("password")
            else -> setOf("method", "password", "plugin", "pluginOptions")
        }
        rejectUnknown(d, shared + protocolFields)
        val server = required(d, "server") as? String
            ?: throw ConversionException("INVALID_CONFIG", "server")
        val port = d["port"]
        if (port !is Int || port !in 1..65535) throw ConversionException("INVALID_CONFIG", "port")

        val settings: Map<String, Any?> = when (protocol) {
            "vless" -> {
                val user = linkedMapOf<String, Any?>("id" to required(d, "uuid"), "encryption" to "none")
                (d["flow"] as? String)?.takeIf { it.isNotBlank() }?.let {
                    if (it != "xtls-rprx-vision") throw ConversionException("UNSUPPORTED_FEATURE", "flow")
                    user["flow"] = it
                }
                mapOf("vnext" to listOf(mapOf("address" to server, "port" to port, "users" to listOf(user))))
            }
            "vmess" -> {
                val aid = d["alterId"] ?: 0
                if (aid !is Int || aid < 0) throw ConversionException("INVALID_CONFIG", "alterId")
                mapOf("vnext" to listOf(mapOf("address" to server, "port" to port,
                    "users" to listOf(mapOf("id" to required(d, "uuid"), "alterId" to aid,
                        "security" to (d["cipher"] ?: "auto"))))))
            }
            "trojan" -> mapOf("servers" to listOf(mapOf(
                "address" to server, "port" to port, "password" to required(d, "password")
            )))
            else -> {
                if (present(d, "plugin") || present(d, "pluginOptions"))
                    throw ConversionException("UNSUPPORTED_FEATURE", "shadowsocks_plugin")
                mapOf("servers" to listOf(mapOf(
                    "address" to server, "port" to port, "method" to required(d, "method"),
                    "password" to required(d, "password")
                )))
            }
        }

        return linkedMapOf(
            "protocol" to protocol,
            "tag" to "proxy-out",
            "settings" to settings,
            "streamSettings" to renderStreamSettings(d, protocol)
        )
    }

    private fun renderStreamSettings(d: Map<String, Any?>, protocol: String): Map<String, Any?> {
        val transport = (d["transport"] as? String ?: "tcp").lowercase()
        if (transport !in transports) throw ConversionException("UNSUPPORTED_FEATURE", "transport")
        val allowedTransportFields = when (transport) {
            "ws", "httpupgrade" -> setOf("host", "path")
            "grpc" -> setOf("serviceName", "authority", "mode")
            "xhttp" -> setOf("host", "path", "mode")
            else -> emptySet()
        }
        listOf("serviceName", "host", "path", "mode").forEach { key ->
            if (present(d, key) && key !in allowedTransportFields &&
                !(transport == "tcp" && key in setOf("host", "path")))
                throw ConversionException("UNSUPPORTED_FEATURE", key)
        }

        val stream = linkedMapOf<String, Any?>(
            "network" to if (transport == "tcp") "raw" else transport,
            "security" to "none"
        )
        when (transport) {
            "ws" -> stream["wsSettings"] = buildMap {
                put("path", d["path"] ?: "/")
                if (present(d, "host")) put("headers", mapOf("Host" to d["host"]))
            }
            "grpc" -> {
                val service = d["serviceName"] as? String
                    ?: throw ConversionException("INVALID_CONFIG", "serviceName")
                stream["grpcSettings"] = buildMap {
                    put("serviceName", service)
                    if (present(d, "authority")) put("authority", d["authority"])
                    if (present(d, "mode")) put("multiMode", d["mode"].toString().equals("multi", true))
                }
            }
            "httpupgrade" -> stream["httpupgradeSettings"] = buildMap {
                put("path", d["path"] ?: "/")
                if (present(d, "host")) put("host", d["host"])
            }
            "xhttp" -> stream["xhttpSettings"] = buildMap {
                put("path", d["path"] ?: "/")
                if (present(d, "host")) put("host", d["host"])
                if (present(d, "mode")) put("mode", d["mode"])
            }
        }

        when ((d["security"] as? String ?: "none").lowercase()) {
            "tls" -> stream["security"] = "tls"
            "reality" -> {
                if (protocol != "vless") throw ConversionException("UNSUPPORTED_FEATURE", "reality")
                stream["security"] = "reality"
                stream["realitySettings"] = mapOf(
                    "serverName" to (d["sni"] ?: serverFallback(d)),
                    "fingerprint" to (d["fingerprint"] ?: "chrome"),
                    "publicKey" to required(d, "publicKey"),
                    "shortId" to (d["shortId"] ?: "")
                )
            }
            "none", "auto", "" -> Unit
            else -> throw ConversionException("UNSUPPORTED_FEATURE", "security")
        }
        if (d["security"] == "tls") {
            stream["tlsSettings"] = buildMap {
                if (present(d, "sni")) put("serverName", d["sni"])
                if (present(d, "alpn")) {
                    val alpn = d["alpn"] as? List<*>
                        ?: throw ConversionException("INVALID_CONFIG", "alpn")
                    if (alpn.any { it !is String }) throw ConversionException("INVALID_CONFIG", "alpn")
                    put("alpn", alpn)
                }
                if (present(d, "fingerprint")) put("fingerprint", d["fingerprint"])
                if (d["insecure"] == true) put("allowInsecure", true)
            }
        }
        if (protocol == "trojan" && d["security"] != "tls")
            throw ConversionException("INVALID_CONFIG", "security")
        if (protocol == "shadowsocks" && transport != "tcp")
            throw ConversionException("UNSUPPORTED_FEATURE", "shadowsocks_transport")
        return stream
    }

    private fun serverFallback(d: Map<String, Any?>) =
        d["server"] ?: throw ConversionException("INVALID_CONFIG", "server")

    fun renderConfig(descriptor: Map<String, Any?>, socksPort: Int): Map<String, Any?> {
        if (socksPort !in 1..65535) throw ConversionException("INVALID_CONFIG", "socks_port")
        return mapOf(
            "log" to mapOf("loglevel" to "warning"),
            "inbounds" to listOf(mapOf(
                "tag" to "probe-socks-in", "listen" to "127.0.0.1",
                "port" to socksPort, "protocol" to "socks",
                "settings" to mapOf("auth" to "noauth", "udp" to true)
            )),
            "outbounds" to listOf(renderOutbound(descriptor), mapOf("protocol" to "freedom", "tag" to "direct"))
        )
    }
}
