package com.gmvpn.engine

import org.json.JSONArray
import org.json.JSONObject
import kotlin.test.Test
import kotlin.test.assertEquals
import kotlin.test.assertFailsWith

/**
 * Load the exact repository-level fixtures used by the Python adapter.
 * This prevents the Android/JVM implementation from silently drifting from Python.
 */
class SharedFixtureParityTest {
    private fun jsonValue(value: Any?): Any? = when (value) {
        JSONObject.NULL -> null
        is JSONObject -> value.keys().asSequence().associateWith { key -> jsonValue(value.get(key)) }
        is JSONArray -> (0 until value.length()).map { index -> jsonValue(value.get(index)) }
        is Number -> value.toInt()
        else -> value
    }

    private fun fixture(name: String): JSONArray {
        val stream = requireNotNull(javaClass.classLoader.getResourceAsStream(name)) {
            "Missing shared fixture: $name"
        }
        return stream.bufferedReader().use { JSONArray(it.readText()) }
    }

    private fun JSONArray.maps(): List<Map<String, Any?>> =
        (0 until length()).map { index ->
            @Suppress("UNCHECKED_CAST")
            jsonValue(getJSONObject(index)) as Map<String, Any?>
        }

    @Test
    fun kotlinRendererMatchesThePythonGoldenOutboundsForEverySupportedProtocol() {
        val descriptors = fixture("proxy-descriptors.json").maps()
            .filter { it["protocol"] != "shadowsocksr" }
        val expected = fixture("singbox-outbounds-1.14.9.json").maps()

        assertEquals(expected.size, descriptors.size, "Fixture protocol coverage changed")
        descriptors.zip(expected).forEachIndexed { index, (descriptor, golden) ->
            assertEquals(
                golden,
                SingBoxRenderer.renderOutbound(descriptor),
                "Kotlin/Python golden mismatch at supported fixture index $index (${descriptor["protocol"]})"
            )
        }
    }

    @Test
    fun kotlinLegacyNormalizerMatchesTheSharedPythonCanonicalDescriptors() {
        val identities = fixture("legacy-parser-identities.json").maps()
        val expected = fixture("proxy-descriptors.json").maps()

        assertEquals(expected.size, identities.size, "Legacy identity fixture coverage changed")
        identities.zip(expected).forEachIndexed { index, (identity, canonical) ->
            assertEquals(
                canonical,
                SingBoxRenderer.normalizeLegacyIdentity(identity),
                "Kotlin/Python normalization mismatch at legacy fixture index $index (${identity["protocol"]})"
            )
        }
    }

    @Test
    fun unsupportedSsrHasTheSameStableErrorCode() {
        val ssr = fixture("proxy-descriptors.json").maps().single { it["protocol"] == "shadowsocksr" }
        val error = assertFailsWith<ConversionException> {
            SingBoxRenderer.renderOutbound(ssr)
        }
        assertEquals("UNSUPPORTED_PROTOCOL", error.code)
    }
}
