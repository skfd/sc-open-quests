import java.io.ByteArrayOutputStream
import java.security.MessageDigest

plugins {
    // keep in step with the pinned StreetComplete tag (v64.1 uses Kotlin 2.4.20)
    kotlin("jvm") version "2.4.20"
    // only so that the vendored @Serializable annotations compile unchanged
    kotlin("plugin.serialization") version "2.4.20"
    application
}

repositories {
    mavenCentral()
}

dependencies {
    // same versions as StreetComplete v64.1
    implementation("org.jetbrains.kotlinx:kotlinx-datetime:0.8.0")
    implementation("org.jetbrains.kotlinx:kotlinx-serialization-json:1.11.0")
    // OSM PBF format bindings (crosby.binary); pulls protobuf-java
    implementation("org.openstreetmap.pbf:osmpbf:1.8.0")
    // feature presets (Feature, GeometryType), same version as StreetComplete v64.1
    implementation("de.westnordost:osmfeatures:8.0.0")
    // opening hours parser, same version as StreetComplete v64.1 (AddOpeningHours, AddPostboxCollectionTimes)
    implementation("de.westnordost:osm-opening-hours:0.4.0")
    // country metadata and boundaries (getCountryInfoByLocation), same versions as StreetComplete v64.1
    implementation("com.charleskorn.kaml:kaml:0.104.0")
    implementation("de.westnordost:countryboundaries:3.0.0")
    implementation("org.jetbrains.kotlinx:kotlinx-coroutines-core:1.11.0") // runBlocking in CountryInfos.kt
    implementation("org.jetbrains.kotlinx:atomicfu:0.33.0") // the lock in MapDataXt.kt (v64.1), same version as SC

    testImplementation(kotlin("test"))
    testImplementation("org.junit.jupiter:junit-jupiter:5.12.2")
    testRuntimeOnly("org.junit.platform:junit-platform-launcher")
}

kotlin {
    jvmToolchain(21)
}

// SC's date filters use the system time zone; pin it so a run does not depend on the host.
// The engine refuses to run if a city's timeZone differs from it.
// SC's getFeature() asks osmfeatures in the default locale, as the app does in the phone's; pin it to
// en-CA, the locale whose preset files are bundled (openquests.custom.ScFeatures).
val engineJvmArgs = listOf("-Duser.timezone=America/Toronto", "-Duser.language=en", "-Duser.country=CA")

application {
    mainClass.set("openquests.MainKt")
    applicationName = "sc-open-quests-engine"
    applicationDefaultJvmArgs = listOf(
        "-Xmx40g", // see README "Timings and memory": about 30-33 GB peak on Ontario with the per-city area pass
    ) + engineJvmArgs
}

tasks.test {
    useJUnitPlatform()
    jvmArgs(engineJvmArgs)
    // the Ontario regression test runs the whole engine in-process
    maxHeapSize = "24g"
    // repo root, so that config/ and data/ paths resolve as they do for the CLI
    workingDir = rootProject.projectDir.parentFile
    // -Ppbf=<path> points the Ontario regression test elsewhere; it is skipped if the file is missing
    systemProperty(
        "openquests.pbf",
        providers.gradleProperty("pbf").getOrElse("C:/Users/kk/Code/.osm-data/ontario/ontario-2026-07-16.osm.pbf"),
    )
    // the shared extract store (~/Code/osm-extracts); SnapshotReproductionTest recounts from it
    systemProperty(
        "openquests.osmData",
        providers.gradleProperty("osmData").getOrElse("C:/Users/kk/Code/.osm-data"),
    )
    // SC's country boundaries data (in an SC checkout); the test using it is skipped without it
    systemProperty(
        "openquests.scBoundaries",
        providers.gradleProperty("scBoundaries").getOrElse(
            "C:/Users/kk/AppData/Local/Temp/sc-v64.1/app/src/commonMain/composeResources/files/boundaries.ser"),
    )
    testLogging {
        events("passed", "skipped", "failed")
        showStandardStreams = true
        exceptionFormat = org.gradle.api.tasks.testing.logging.TestExceptionFormat.FULL
    }
}

// The engine's identity for the engine guard (tools/stream/engine_guard.py; design/topics/
// engine-fixes-ride-the-monthly-reseed.md): a sha256 over everything the engine is built from (src/main and the
// build files), packed into the jar as openquests/engine-source-id.txt. The guard reads it from the installed jar,
// so the same sources give the same identity whenever and wherever they are built. The class files cannot say
// that: two builds of one source differed in the order of two bridge methods (ArrayMapData, 2026-12-03).
// Text is hashed with LF line ends (a file with no NUL byte is text, git's own rule), so a checkout's line ends
// do not change it.
val engineSourceId by tasks.registering {
    val buildFiles = files("build.gradle.kts", "settings.gradle.kts", "gradle.properties",
        "gradle/wrapper/gradle-wrapper.properties")
    val sources = fileTree("src/main")
    val root = projectDir
    val out = layout.buildDirectory.dir("generated/engine-source-id")
    inputs.files(buildFiles, sources).withPathSensitivity(PathSensitivity.RELATIVE)
    outputs.dir(out)
    doLast {
        val sha = { bytes: ByteArray -> MessageDigest.getInstance("SHA-256").digest(bytes) }
        val all = MessageDigest.getInstance("SHA-256")
        (buildFiles.files + sources.files).filter { it.isFile }
            .map { it.relativeTo(root).invariantSeparatorsPath to it }
            .sortedBy { it.first }
            .forEach { (rel, f) ->
                var bytes = f.readBytes()
                if (bytes.none { it == 0.toByte() }) {
                    val lf = ByteArrayOutputStream(bytes.size)
                    for (i in bytes.indices) {
                        if (bytes[i] == '\r'.code.toByte() && i + 1 < bytes.size && bytes[i + 1] == '\n'.code.toByte()) continue
                        lf.write(bytes[i].toInt())
                    }
                    bytes = lf.toByteArray()
                }
                all.update(rel.toByteArray(Charsets.UTF_8))
                all.update(0)
                all.update(sha(bytes))
            }
        val file = out.get().asFile.resolve("openquests/engine-source-id.txt")
        file.parentFile.mkdirs()
        file.writeText(all.digest().joinToString("") { "%02x".format(it) } + "\n")
    }
}

sourceSets.main {
    resources.srcDir(engineSourceId)
}
