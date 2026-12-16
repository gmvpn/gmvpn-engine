plugins {
    kotlin("jvm") version "2.2.20"
    id("com.android.library") version "8.13.2" apply false
    id("org.jetbrains.kotlin.android") version "2.2.20" apply false
}

dependencies {
    testImplementation(kotlin("test"))
    testImplementation("org.junit.jupiter:junit-jupiter:5.11.4")
    testImplementation("org.json:json:20240303")
}

sourceSets {
    test {
        resources.srcDir("../fixtures")
    }
}

tasks.test { useJUnitPlatform() }
kotlin { jvmToolchain(17) }
