package openquests

import de.westnordost.streetcomplete.data.elementfilter.filters.RelativeDate
import kotlinx.datetime.LocalDate
import kotlinx.datetime.LocalTime
import kotlinx.datetime.TimeZone
import kotlinx.datetime.atTime
import kotlinx.datetime.toInstant
import kotlinx.datetime.toLocalDateTime
import kotlinx.serialization.json.Json
import openquests.custom.ScFeatures
import kotlinx.serialization.json.jsonObject
import java.io.File
import java.lang.management.ManagementFactory
import java.lang.management.MemoryType
import java.util.concurrent.TimeUnit
import kotlin.system.exitProcess
import kotlin.time.Instant

private const val USAGE = """usage: sc-open-quests-engine count --pbf <file.osm.pbf> --quests <data/quests/vX.json>
           --cities <config/cities.json> --out <docs/data> [--source-meta <meta.json>]
           [--today <ISO instant or date>] [--dump-matches <file.tsv> --dump-quests <Name,Name> --dump-ids <file>] [--dump-state <file.bin>]
           [--dump-elements <file.jsonl> --dump-city <cityId>] [--area-unit tiles|city]
           [--notes <clip.jsonl>] [--grid <dir>] [--resurvey-multiplier 0.5|1|2] [--parts <dir>]

Writes <out>/snapshots/<asOfDate>.json and <out>/quests.json (see DATA-FORMAT.md). Age filters are
evaluated at the extract's osmosis_replication_timestamp; --today overrides that (tests). A bare date
means noon of that day in the cities' time zone. Paths are relative to the working directory.
--dump-elements writes every tagged element whose quest position is in that city, as input for
tools/sc-harness CheckCustomQuests. The area quests run on one map data per city (the app after
downloading the whole city; also the oracle's exact input); --area-unit tiles runs them per z16 tile,
the app's smallest download.
--notes: a clip of the planet notes dump (tools/clip_notes.py) that reaches asOf. The notes open at asOf
hide the quests at their positions, and the note quest is counted. Without it, neither.
Age quests are also counted at the app's other resurvey settings (0.5 and 2: open05/aged05, open2/aged2 in
the snapshot); --resurvey-multiplier sets the default the run counts at instead of 1 (checks only).
--dump-ids: lines "type<TAB>id"; the dump holds only those elements' matches (every quest's, unless --dump-quests).
--dump-state: every match and every quest waiting for its date, 24-byte records (StateDump.kt) plus <file>.json.
--grid writes <dir>/<asOfDate>.json.gz: counted quests per z14 tile, for heatmaps.
--parts: the parts registries (config/parts); a city with <dir>/<cityId>.json gets the open quests of
each of its parts in the snapshot, counted from the city's own quests by position. Nothing else changes.
--parts-cache: outlines read from a cache built by `partcache` (PartsCache.kt) instead of their GeoJSON files; the
same answers, an outline the cache lacks or whose file changed is parsed as without it.

usage: sc-open-quests-engine partcache --parts <dir>[,<dir>...] --out <file>
Every outline named by the registries in those dirs (paths relative to the working directory), once, into <file>.

usage: sc-open-quests-engine jobs --file <jobs.tsv>
Several counts in one launch, in the file's order: each line is `count` and its arguments as above, separated by
tabs, with two more: --log <file> (the job's log lines, which a lone count writes to stderr) and --done <file>
(written last, when the job has ended well: its seconds and the process's CPU seconds). What depends neither on
the map data nor on --today is made by the first job that needs it and kept for the next: the quest registry, the
cities and parts of a cities file, the engine's indexes over them. Everything a count reads from its PBF, counts
or caches is dropped before the next job reads its own. A job that fails ends the launch with exit code 1, its
error in its log; the jobs before it have their --done files, the jobs after it are not started."""

class CountOptions(
    val pbf: File,
    val quests: File,
    val cities: File,
    val out: File?,
    val sourceMeta: File? = null,
    val today: Instant? = null,
    val dumpMatches: File? = null,
    val dumpState: File? = null,
    val dumpQuests: Set<String> = emptySet(),
    val dumpIds: File? = null,
    val dumpElements: File? = null,
    val dumpCity: String? = null,
    val areaUnit: AreaUnit = AreaUnit.CITY,
    val notes: File? = null,
    val grid: File? = null,
    val resurveyMultiplier: Float = 1f,
    val parts: File? = null,
    val partsCache: File? = null,
    val baseDir: File = File("."),
)

class CountResult(val engine: Engine, val meta: SnapshotMeta, val registry: Registry)

/**
 * What the jobs of one launch ([jobs]) keep from one to the next: the registry of a quests file, the cities of a
 * cities file, their parts, and the engine's indexes over them ([EngineIndexes]). Each is kept under what it was
 * made from (the file's path, size and time; for the parts also the cities they belong to), so a job with other
 * inputs makes its own and nothing is ever reused across different inputs. None of it reads the map data or the
 * clock: a job with kept inputs counts what a launch of its own would.
 */
class Kept {
    private val made = HashMap<String, Pair<List<Any?>, Any>>()
    /** what this job took from an earlier one, for its log */
    val taken = ArrayList<String>()

    @Suppress("UNCHECKED_CAST")
    fun <T : Any> of(what: String, key: List<Any?>, make: () -> T): T {
        made[what]?.let { (k, v) -> if (k == key) { taken += what; return v as T } }
        return make().also { made[what] = key to it }
    }

    companion object {
        /** a file as a key: where it is, how long and of when */
        fun stamp(f: File?): List<Any?> = if (f == null) listOf(null) else listOf(f.canonicalPath, f.length(), f.lastModified())
    }
}

/** the first job's wait is the JVM's start; a later job's is the time since the job before it ended */
class JobStart(val sinceMillis: Long, val name: String)

fun main(args: Array<String>) {
    try {
        if (args.isEmpty() || args[0] in setOf("-h", "--help", "help")) { println(USAGE); return }
        if (args[0] == "jobs") { jobs(args.drop(1)); return }
        if (args[0] == "nodegrid") { nodeGrid(args.drop(1)); return }
        if (args[0] == "regionids") { regionIds(args.drop(1)); return }
        if (args[0] == "partcache") {
            val m = args.drop(1).chunked(2).associate { (k, v) -> k to v }
            require(m.keys == setOf("--parts", "--out")) { "partcache takes --parts and --out\n$USAGE" }
            PartsCache.build(m.getValue("--parts").split(',').map(::File), File("."), File(m.getValue("--out")))
            return
        }
        require(args[0] == "count") { "unknown command ${args[0]}\n$USAGE" }
        val opts = parseArgs(args.drop(1))
        count(opts)
    } catch (e: Throwable) {
        sayError(e)
        exitProcess(1)
    }
}

private fun sayError(e: Throwable) {
    System.err.println("error: ${e.message ?: e}")
    // a bare require() says only "Failed requirement.": show where. An argument error from deep inside
    // the count (an invalid LatLon) is not a usage error either: -Dopenquests.trace=1 shows where.
    if (e !is IllegalArgumentException || e.message == "Failed requirement." ||
        System.getProperty("openquests.trace") != null) e.printStackTrace()
}

/** One job of a jobs file: a `count`'s arguments, and where its log and its done file go. */
class Job(val args: List<String>, val log: File?, val done: File?)

/** A jobs file's lines ([USAGE]): `count`, then its arguments, tab-separated; --log and --done taken out. */
fun parseJobs(lines: List<String>): List<Job> = lines.filter { it.isNotBlank() }.mapIndexed { n, line ->
    val a = line.split('\t')
    require(a[0] == "count") { "job ${n + 1}: a job is a count, not '${a[0]}'\n$USAGE" }
    val rest = ArrayList<String>()
    var log: File? = null
    var done: File? = null
    var i = 1
    while (i < a.size) {
        if ((a[i] == "--log" || a[i] == "--done") && i + 1 < a.size) {
            if (a[i] == "--log") log = File(a[i + 1]) else done = File(a[i + 1])
            i += 2
        } else rest += a[i++]
    }
    Job(rest, log, done)
}.also { require(it.isNotEmpty()) { "no job in the jobs file\n$USAGE" } }

/** The `jobs` command ([USAGE]). */
fun jobs(args: List<String>) {
    require(args.size == 2 && args[0] == "--file") { "jobs takes --file\n$USAGE" }
    val list = parseJobs(File(args[1]).readLines())
    runJobs(list, ManagementFactory.getRuntimeMXBean().startTime) { exitProcess(1) }
}

/**
 * [list] in order, in this JVM. [jvmStart]: when the first job's wait began. A job that fails says so in its log
 * and [failed] is called (the command exits 1 there; a test returns): the later jobs are not run.
 * Between two jobs nothing of the first's count is held (its engine, map data, dump and caches are its own and
 * go with it), the heap is collected and the pools' peaks are set back, so each job's `peak heap` is its own.
 */
fun runJobs(list: List<Job>, jvmStart: Long, baseDir: File = File("."), failed: () -> Unit) {
    val kept = Kept()
    val os = ManagementFactory.getOperatingSystemMXBean() as? com.sun.management.OperatingSystemMXBean
    var since = jvmStart
    var cpu = 0L   // the process's CPU at the last job's end: the first job has the JVM's own start too
    for ((n, job) in list.withIndex()) {
        val err = System.err
        val own = job.log?.let { f ->
            f.absoluteFile.parentFile.mkdirs()
            java.io.PrintStream(java.io.FileOutputStream(f), true, err.charset())
        }
        if (own != null) System.setErr(own)
        var ok = false
        try {
            if (n > 0) {
                // the job before is garbage by now: nothing here holds its engine or its blobs
                System.gc()
                ManagementFactory.getMemoryPoolMXBeans().forEach { it.resetPeakUsage() }
            }
            kept.taken.clear()
            countJob(parseArgs(job.args, baseDir), kept, JobStart(since, if (n == 0) "jvm start to count" else "last job's end to count"))
            if (list.size > 1) log("job ${n + 1} of ${list.size} in this launch" +
                (if (kept.taken.isEmpty()) "" else "; kept from an earlier job: ${kept.taken.joinToString()}"))
            ok = true
        } catch (e: Throwable) {
            sayError(e)
        } finally {
            System.err.flush()
            if (own != null) { System.setErr(err); own.close() }
        }
        if (!ok) { failed(); return }
        val now = System.currentTimeMillis()
        val cpuNow = os?.processCpuTime ?: -1L
        job.done?.let { f ->
            f.absoluteFile.parentFile.mkdirs()
            val tmp = File(f.path + ".writing")
            tmp.writeText("{\"job\": ${n + 1}, \"of\": ${list.size}, \"seconds\": %.1f, \"cpu s\": %s, \"kept\": [%s]}\n".format(
                java.util.Locale.ROOT, (now - since) / 1e3,
                if (cpuNow < 0) "null" else "%.1f".format(java.util.Locale.ROOT, (cpuNow - cpu) / 1e9),
                kept.taken.joinToString { "\"$it\"" }))
            java.nio.file.Files.move(tmp.toPath(), f.toPath(), java.nio.file.StandardCopyOption.REPLACE_EXISTING,
                java.nio.file.StandardCopyOption.ATOMIC_MOVE)
        }
        since = now
        if (cpuNow >= 0) cpu = cpuNow
    }
}

/** one job's count; its result (the engine and all it holds) is let go here */
private fun countJob(opts: CountOptions, kept: Kept, start: JobStart) {
    count(opts, kept, start)
}

/** [baseDir]: what the cities' and parts' relative paths hang on (the working directory; a test's own folder) */
fun parseArgs(args: List<String>, baseDir: File = File(".")): CountOptions {
    val m = HashMap<String, String>()
    var i = 0
    while (i < args.size) {
        val k = args[i]
        require(k.startsWith("--") && i + 1 < args.size) { "bad argument '$k'\n$USAGE" }
        m[k.removePrefix("--")] = args[i + 1]
        i += 2
    }
    val known = setOf("pbf", "quests", "cities", "out", "source-meta", "today", "dump-matches", "dump-state", "dump-quests", "dump-ids", "dump-elements", "dump-city", "area-unit", "notes", "grid", "resurvey-multiplier", "parts", "parts-cache")
    require(m.keys.all { it in known }) { "unknown option(s) ${m.keys - known}\n$USAGE" }
    fun req(k: String) = File(m[k] ?: throw IllegalArgumentException("--$k is required\n$USAGE"))
    return CountOptions(
        pbf = req("pbf"),
        quests = req("quests"),
        cities = req("cities"),
        out = req("out"),
        sourceMeta = m["source-meta"]?.let(::File),
        today = m["today"]?.let(::parseToday),
        dumpMatches = m["dump-matches"]?.let(::File),
        dumpState = m["dump-state"]?.let(::File),
        dumpQuests = m["dump-quests"]?.split(',')?.map { it.trim() }?.filter { it.isNotEmpty() }?.toSet().orEmpty(),
        dumpIds = m["dump-ids"]?.let(::File),
        dumpElements = m["dump-elements"]?.let(::File),
        dumpCity = m["dump-city"],
        areaUnit = m["area-unit"]?.let { AreaUnit.valueOf(it.uppercase()) } ?: AreaUnit.CITY,
        notes = m["notes"]?.let(::File),
        grid = m["grid"]?.let(::File),
        resurveyMultiplier = m["resurvey-multiplier"]?.toFloat()?.also {
            require(it in setOf(0.5f, 1f, 2f)) { "--resurvey-multiplier: the app offers 0.5, 1 and 2" }
        } ?: 1f,
        parts = m["parts"]?.let(::File),
        partsCache = m["parts-cache"]?.let(::File),
        baseDir = baseDir,
    ).also { require((it.dumpElements == null) == (it.dumpCity == null)) { "--dump-elements and --dump-city go together" } }
}

/** An ISO instant (2026-10-11T16:00:00Z) or a date (2026-10-11, noon in the system time zone). */
fun parseToday(s: String): Instant =
    if (s.length == 10) LocalDate.parse(s).atTime(LocalTime(12, 0)).toInstant(TimeZone.currentSystemDefault())
    else Instant.parse(s)

/** [kept], [start]: for a job of a launch of several ([jobs]); a lone count has neither */
fun count(opts: CountOptions, kept: Kept? = null, start: JobStart? = null): CountResult {
    val tStart = System.nanoTime()
    val startMillis = System.currentTimeMillis()
    // the log's `timing:` lines (Timing.kt): what the lines below leave unnamed
    val startup = Timing("startup")
    val startupLap = startup.lap()
    val withNotes = opts.notes != null
    val questsKey = Kept.stamp(opts.quests) + withNotes
    val registry = kept?.of("the registry", questsKey) { Registry.load(opts.quests, withNotes) } ?: Registry.load(opts.quests, withNotes)
    startupLap.to("registry")
    val citiesKey = Kept.stamp(opts.cities) + opts.baseDir.canonicalPath
    val cities = kept?.of("the cities", citiesKey) { loadCities(opts.cities, opts.baseDir, startupLap) }
        ?: loadCities(opts.cities, opts.baseDir, startupLap)
    require(cities.isNotEmpty()) { "no cities in ${opts.cities}" }

    // the snapshot's date is asOf in the JVM's zone; each city's age filters run in its own zone (the `zone`
    // patch), which is the JVM's for every city of a region run
    val zone = TimeZone.currentSystemDefault()
    val zones = cities.map { it.timeZone }.toSet()
    if (zones != setOf(zone.id)) log("time zones: ${zones.sorted().joinToString()} (each city's own); the snapshot's date in ${zone.id}")
    RelativeDate.MULTIPLIER = opts.resurveyMultiplier
    // SC's getFeature() reads osmfeatures in the default locale; only the en-CA presets are bundled
    val language = java.util.Locale.getDefault().toLanguageTag()
    require(language == ScFeatures.LANGUAGE) {
        "the JVM runs in locale $language; start it with -Duser.language=en -Duser.country=CA (feature presets are bundled for ${ScFeatures.LANGUAGE})"
    }

    startupLap.to("zones and locale")
    val tParts = System.nanoTime()
    // a parts directory is known by its path alone (its files are many): a launch's jobs are minutes apart
    val partsKey = citiesKey + listOf(opts.parts?.canonicalPath) + Kept.stamp(opts.partsCache)
    var cache: PartsCache.Reader? = null
    fun loadAllParts(): List<Part> {
        cache = if (opts.parts != null) opts.partsCache?.let { PartsCache.Reader(it, opts.baseDir) } else null
        startupLap.to("parts cache opened")
        return cache.use { c -> opts.parts?.let { loadParts(it, cities, opts.baseDir, c, startupLap) }.orEmpty() }
            .also { startupLap.to("parts cache closed") }
    }
    val parts = kept?.of("the parts", partsKey, ::loadAllParts) ?: loadAllParts()
    val tEngine = System.nanoTime()
    // the indexes hang on these very objects: kept only with the registry, cities and parts they were made from
    val indexTiming = Timing("engine")
    val indexes = kept?.of("the engine's indexes", questsKey + partsKey) { EngineIndexes(registry, cities, parts, indexTiming) }
    val engine = Engine(registry, cities, parts, indexes)
    engine.initTiming.addAll(indexTiming)   // made just now for this launch's jobs: this job's seconds, as a lone count's
    log("startup: registry and cities %.1f s, parts %.1f s%s, engine and its indexes %.1f s".format(
        (tParts - tStart) / 1e9, (tEngine - tParts) / 1e9,
        cache?.let { c ->
            " (${c.fromCache} outlines from ${c.file.name}, ${c.parsed} parsed; lookup %.1f s, read %.1f s, decode %.1f s, polygons %.1f s)"
                .format(c.nanos[0] / 1e9, c.nanos[1] / 1e9, c.nanos[2] / 1e9, c.nanos[3] / 1e9)
        } ?: "",
        (System.nanoTime() - tEngine) / 1e9))
    log(startup.line())
    log(engine.initTiming.line())
    // from the startup line to the pass: with the three above and `timing: pass`, the whole of `total`
    val before = Timing("before the pass")
    val beforeLap = before.lap()
    if (opts.grid != null) engine.grid = TileGrid()
    engine.dumpQuests = opts.dumpQuests
    opts.dumpIds?.let { engine.dumpIds = readDumpIds(it) }
    engine.areaUnit = opts.areaUnit
    opts.dumpCity?.let { id ->
        engine.dumpElementsCity = cities.indexOfFirst { it.id == id }.also { require(it >= 0) { "--dump-city: no city $id" } }
    }
    log("${registry.quests.size} quests in ${opts.quests.path} (${engine.quests.size} counted: " +
        "${registry.filterQuests.size} filter, ${engine.quests.count { it.custom != null || it.area != null }} ported custom" +
        "${if (opts.notes != null) ", the note quest" else ""}), ${cities.size} cities" +
        (if (opts.parts != null) " (${parts.size} parts in ${parts.map { it.city }.distinct().size})" else "") + "; " +
        "threads=${Runtime.getRuntime().availableProcessors()} maxHeap=${Runtime.getRuntime().maxMemory() shr 20} MB")
    beforeLap.to("options and the quests line")

    var t0 = System.nanoTime()
    val pbf = readPbf(opts.pbf.path)
    val replication = pbf.header.osmosisReplicationTimestamp
    require(replication > 0) { "${opts.pbf}: header has no osmosis_replication_timestamp" }
    val extractTimestamp = Instant.fromEpochSeconds(replication)
    log("read ${pbf.dataBlobs.size} blobs in %.1f s; replication timestamp $extractTimestamp; sha256 ${pbf.sha256}"
        .format((System.nanoTime() - t0) / 1e9))
    require("Sort.Type_then_ID" in pbf.header.optionalFeaturesList) { "${opts.pbf}: not sorted Type_then_ID" }
    beforeLap.to("file read")

    val source = readSourceMeta(opts.sourceMeta, opts.pbf, pbf.sha256)
    val asOf = opts.today ?: extractTimestamp
    EngineClock.install(asOf)
    val asOfDate = asOf.toLocalDateTime(zone).date.toString()
    log("asOf $asOf ($asOfDate ${zone.id})${if (opts.today != null) " [--today override]" else ""}")
    beforeLap.to("source meta and clock")

    engine.notes = opts.notes?.let { f ->
        t0 = System.nanoTime()
        val clip = NotesClip.load(f)
        OpenNotes(clip.source, clip.openAt(asOf)).also {
            log("notes: ${clip.notes.size} in ${f.path} (from ${clip.source.source}, until ${clip.source.until}); " +
                "${it.open.size} open at asOf, ${it.quests.size} note quests; %.1f s".format((System.nanoTime() - t0) / 1e9))
        }
    }

    // each record's place set too (<file>.places, StateDump): its parts and its cities as `city:<id>`
    engine.state = opts.dumpState?.let { f ->
        f.absoluteFile.parentFile.mkdirs()
        StateDump(f, places = true, partIds = engine.parts.map { it.id } + engine.cities.map { "city:" + it.id })
    }
    beforeLap.to("notes and state opened")
    t0 = System.nanoTime()
    engine.run(pbf.dataBlobs)
    val passLap = engine.passTiming.lap()
    engine.state?.let { s ->
        s.close()
        passLap.to("state closed")
        s.writeSidecar(asOf, engine.quests.map { it.name })
        log("wrote ${opts.dumpState}: ${s.matches.get()} matches, ${s.dues.get()} quests waiting for their date")
        passLap.to("state sidecar")
    }
    val passSeconds = (System.nanoTime() - t0) / 1e9
    val runSeconds = (System.nanoTime() - tStart) / 1e9
    logStats(engine, passSeconds, runSeconds)
    log(before.line())
    log(engine.passTiming.line())
    // what the `total` above does not hold: the JVM's own start before this function, and the files written below
    val outside = Timing("outside total")
    outside.add(start?.name ?: "jvm start to count",
        (startMillis - (start?.sinceMillis ?: ManagementFactory.getRuntimeMXBean().startTime)) * 1_000_000L)
    outside.add("stats lines", System.nanoTime() - tStart - (runSeconds * 1e9).toLong())
    val outsideLap = outside.lap()

    val meta = SnapshotMeta(
        asOf = asOf.toString(),
        asOfDate = asOfDate,
        timeZone = zone.id,
        extractTimestamp = extractTimestamp.toString(),
        scVersion = registry.scVersion,
        scCommit = registry.scCommit,
        resurveyMultiplier = RelativeDate.MULTIPLIER.toDouble(),
        areaUnit = opts.areaUnit.name.lowercase(),
        engineCommit = gitHead(opts.baseDir),
        source = source,
        notes = engine.notes?.let { NotesMeta(it.source, it.open.size, it.showAllNotes) },
        runSeconds = runSeconds,
    )
    outsideLap.to("git head")
    opts.out?.let { out ->
        val snapshot = File(out, "snapshots/${meta.asOfDate}.json")
        snapshot.parentFile.mkdirs()
        val json = snapshotJson(meta, engine)
        outsideLap.to("snapshot made")
        snapshot.writeText(json)
        outsideLap.to("snapshot written")
        File(out, "quests.json").writeText(questsJson(registry, cities))
        log("wrote $snapshot and ${File(out, "quests.json")}")
        outsideLap.to("quests.json")
    }
    opts.grid?.let { dir ->
        val f = File(dir, "${meta.asOfDate}.json.gz")
        engine.grid!!.write(f, meta.asOfDate, engine.quests)
        log("wrote $f")
        outsideLap.to("grid")
    }
    opts.dumpMatches?.let { f ->
        f.absoluteFile.parentFile.mkdirs()
        f.bufferedWriter().use { engine.writeDump(it) }
        log("wrote $f")
        outsideLap.to("matches dump")
    }
    opts.dumpElements?.let { f ->
        f.absoluteFile.parentFile.mkdirs()
        f.bufferedWriter().use { engine.writeElements(it) }
        log("wrote $f")
        outsideLap.to("elements dump")
    }
    log(outside.line())
    return CountResult(engine, meta, registry)
}

private fun readSourceMeta(file: File?, pbf: File, sha256: String): SourceMeta {
    if (file == null) return SourceMeta(null, null, sha256, pbf.name)
    val o = Json.parseToJsonElement(file.readText()).jsonObject
    // osm-extracts (<file>.meta.json) writes sha256; toronto-streets-osm's meta.json pbf_sha256
    val metaSha = o.str("sha256") ?: o.str("pbf_sha256")
    require(metaSha == null || metaSha.equals(sha256, ignoreCase = true)) {
        "${file.path} describes a file with sha256 $metaSha, but ${pbf.path} has $sha256"
    }
    return SourceMeta(o.str("source_url"), o.str("source_last_modified")?.let(::httpDateToIso), sha256, o.str("file") ?: pbf.name)
}

/** "Thu, 16 Jul 2026 23:33:11 GMT" (HTTP Last-Modified) -> "2026-07-16T23:33:11Z"; ISO input is kept. */
fun httpDateToIso(s: String): String = try {
    java.time.ZonedDateTime.parse(s, java.time.format.DateTimeFormatter.RFC_1123_DATE_TIME).toInstant().toString()
} catch (_: java.time.format.DateTimeParseException) {
    Instant.parse(s).toString()
}

private fun gitHead(dir: File): String? = try {
    val p = ProcessBuilder("git", "rev-parse", "HEAD").directory(dir).redirectErrorStream(true).start()
    val out = p.inputStream.bufferedReader().readText().trim()
    if (p.waitFor(10, TimeUnit.SECONDS) && p.exitValue() == 0 && out.matches(Regex("[0-9a-f]{40}"))) out else null
} catch (_: Exception) {
    null
}

private fun logStats(engine: Engine, passSeconds: Double, runSeconds: Double) {
    val s = engine.stats
    fun arr(a: java.util.concurrent.atomic.AtomicLongArray) = (0..2).map { a[it] }
    log("tagged elements located (n/w/r): ${arr(s.located)}; in some city: ${arr(s.inCity)}")
    log("no SC geometry (n/w/r): ${arr(s.noGeometry)}; geometry errors: ${arr(s.geometryErrors)}; " +
        "bbox outside all cities: ${arr(s.outsideBboxes)}; relations the app ignores: ${s.ignoredRelations.get()}")
    val peakHeap = ManagementFactory.getMemoryPoolMXBeans()
        .filter { it.type == MemoryType.HEAP }.sumOf { it.peakUsage.used }
    log("pass %.1f s, total %.1f s; peak heap (sum of pool peaks) %d MB".format(passSeconds, runSeconds, peakHeap shr 20))
}

/** --dump-ids: lines "type<TAB>id" (node, way, relation; a header line or blank lines are skipped), as the
 *  sorted keys of Engine.dumpIds */
fun readDumpIds(f: File): LongArray {
    val keys = ArrayList<Long>()
    f.forEachLine { line ->
        val t = line.split('\t')
        if (t.size < 2) return@forEachLine
        val type = TYPE_NAMES.indexOf(t[0])
        val id = t[1].toLongOrNull()
        if (type < 0 || id == null) return@forEachLine
        keys += id * 4 + type
    }
    return keys.toLongArray().also { it.sort() }
}
