plugins { kotlin("jvm") version "2.2.20" }

dependencies {
    testImplementation(kotlin("test"))
    testImplementation("org.junit.jupiter:junit-jupiter:5.11.4")
}

tasks.test { useJUnitPlatform() }
kotlin { jvmToolchain(17) }
