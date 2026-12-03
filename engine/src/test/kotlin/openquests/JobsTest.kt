package openquests

import kotlinx.serialization.json.Json
import kotlinx.serialization.json.JsonObject
import kotlinx.serialization.json.int
import kotlinx.serialization.json.jsonArray
import kotlinx.serialization.json.jsonObject
import kotlinx.serialization.json.jsonPrimitive
import java.io.File
import java.nio.ByteBuffer
import java.nio.ByteOrder
import java.nio.file.Files
import kotlin.test.Test
import kotlin.test.assertEquals
import kotlin.test.assertFalse
import kotlin.test.assertTrue

/**
 * `jobs`: several counts in one launch (Main.kt). Two jobs over different map data at different dates, with the
 * same cities and parts, must each write what a launch of its own writes: the state dump's records with their
 * place sets, the dump's side file, the snapshot. Nothing of the first job's map data may reach the second.
 */
class JobsTest {
    private val quests = File("data/quests/v64.1.json")
    private val s = 52.19; private val w = 6.99

    private class Side(val pbf: File, val today: String)

    /** two days of one small place: [day] 0 has four benches and a shop, [day] 1 has lost a bench, gained one,
     *  and one bench's check date has changed */
    private fun pbf(file: File, day: Int): File {
        TestPbf().apply {
            val edited = 1_760_000_000L
            node(52.2001, 7.0001, mapOf("amenity" to "bench", "check_date" to "2020-03-01"), edited)
            node(52.2003, 7.0003, mapOf("amenity" to "bench", "check_date" to if (day == 0) "2021-01-20" else "2026-11-30"), edited)
            node(52.2005, 7.0005, if (day == 0) mapOf("amenity" to "bench", "check_date" to "2020-12-03") else emptyMap(), edited)
            node(52.2007, 7.0007, mapOf("amenity" to "bench", "check_date" to "2024-05-01"), edited)
            node(52.2041, 7.0041, mapOf("shop" to "bakery", "name" to "B"), 1_700_000_000L)
            if (day == 1) node(52.2043, 7.0043, mapOf("amenity" to "bench"), edited)
            square(52.2020, 7.0020, 0.0004, mapOf("building" to "house"))
        }.write(file)
        return file
    }

    private fun square(file: File, south: Double, west: Double, north: Double, east: Double) {
        val ring = listOf(west to south, east to south, east to north, west to north, west to south)
            .joinToString(",", "[", "]") { "[${it.first},${it.second}]" }
        file.writeText("""{"type":"Feature","properties":{},"geometry":{"type":"Polygon","coordinates":[$ring]}}""")
    }

    private fun setUp(dir: File): Pair<File, File> {
        val cities = writeTestCities(File(dir, "cities.json"), listOf(
            TestCity("c", s, w, s + .02, w + .02, listOf("DE"), "UTC"), TestCity("d", s, w + .0035, s + .02, w + .02, null, "UTC")))
        val geo = File(dir, "geo").also { it.mkdirs() }
        square(File(geo, "whole.geojson"), s, w, s + .02, w + .02)
        square(File(geo, "south.geojson"), s, w, s + .0104, w + .02)
        square(File(geo, "east.geojson"), s, w + .0104, s + .02, w + .02)
        val parts = File(dir, "parts").also { it.mkdirs() }
        File(parts, "c.json").writeText("""{"schema": 1, "city": "c", "overture": "test", "parts": [
            {"id": "aaaaaaaaaaaa", "geometry": "geo/whole.geojson"}, {"id": "bbbbbbbbbbbb", "geometry": "geo/south.geojson"},
            {"id": "cccccccccccc", "geometry": "geo/east.geojson"}]}""")
        File(parts, "d.json").writeText("""{"schema": 1, "city": "d", "overture": "test", "parts": [
            {"id": "aaaaaaaaaaaa", "geometry": "geo/whole.geojson"}, {"id": "cccccccccccc", "geometry": "geo/east.geojson"}]}""")
        return cities to parts
    }

    private fun args(side: Side, cities: File, parts: File, out: File) = listOf(
        "--pbf", side.pbf.path, "--quests", quests.path, "--cities", cities.path, "--out", File(out, "out").path,
        "--today", side.today, "--dump-state", File(out, "state.bin").path, "--parts", parts.path)

    /** a dump as its records, each with the ids of its place set, sorted: the numbering of the sets and the order
     *  of the records are a run's own */
    private fun records(out: File): List<String> {
        val state = File(out, "state.bin")
        val b = ByteBuffer.wrap(state.readBytes()).order(ByteOrder.LITTLE_ENDIAN)
        val p = ByteBuffer.wrap(File(state.path + ".places").readBytes()).order(ByteOrder.LITTLE_ENDIAN)
        val side = Json.parseToJsonElement(File(state.path + ".places.json").readText()).jsonObject
        val ids = side["parts"]!!.jsonArray.map { it.jsonPrimitive.content }
        val sets = side["sets"]!!.jsonArray.map { set -> set.jsonArray.map { ids[it.jsonPrimitive.int] }.sorted() }
        val lines = ArrayList<String>()
        while (b.hasRemaining()) {
            val key = b.long; val lat = b.int; val lon = b.int; val quest = b.short.toInt()
            val flags = b.get().toInt(); val kind = b.get().toInt(); val due = b.int
            lines += "$key $lat $lon $quest $flags $kind $due ${sets[p.int]}"
        }
        assertFalse(p.hasRemaining())
        return lines.sorted()
    }

    private fun snapshot(out: File): JsonObject {
        val files = File(out, "out/snapshots").listFiles()!!
        assertEquals(1, files.size)
        return JsonObject(Json.parseToJsonElement(files[0].readText()).jsonObject.filterKeys { it != "runSeconds" } +
            ("file" to Json.parseToJsonElement("\"${files[0].name}\"")))
    }

    private fun same(alone: File, inJobs: File) {
        val a = records(alone)
        assertTrue(a.size > 4, "the dump has records")
        assertEquals(a, records(inJobs))
        assertEquals(File(alone, "state.bin.json").readText(), File(inJobs, "state.bin.json").readText())
        assertEquals(snapshot(alone), snapshot(inJobs))
        assertEquals(File(alone, "out/quests.json").readText(), File(inJobs, "out/quests.json").readText())
    }

    @Test fun `two jobs in one launch write what two launches write, in either order`() {
        val dir = Files.createTempDirectory("jobs").toFile()
        val (cities, parts) = setUp(dir)
        val sides = listOf(Side(pbf(File(dir, "old.osm.pbf"), 0), "2026-11-30T00:00:00Z"),
            Side(pbf(File(dir, "new.osm.pbf"), 1), "2026-12-01T00:00:00Z"))
        val alone = sides.mapIndexed { i, side ->
            File(dir, "alone$i").also { count(parseArgs(args(side, cities, parts, it), dir)) }
        }
        assertTrue(records(alone[0]) != records(alone[1]), "the two days differ")
        for (order in listOf(listOf(0, 1), listOf(1, 0))) {
            val outs = order.map { File(dir, "jobs${order.joinToString("")}-$it") }
            val jobs = order.mapIndexed { n, i ->
                Job(args(sides[i], cities, parts, outs[n]), File(outs[n], "engine.log"), File(outs[n], "job.json"))
            }
            var failed = false
            runJobs(jobs, System.currentTimeMillis(), dir) { failed = true }
            assertFalse(failed)
            for ((n, i) in order.withIndex()) {
                same(alone[i], outs[n])
                val done = Json.parseToJsonElement(File(outs[n], "job.json").readText()).jsonObject
                assertEquals(n + 1, done["job"]!!.jsonPrimitive.int)
                assertEquals(2, done["of"]!!.jsonPrimitive.int)
                assertEquals(if (n == 0) 0 else 4, done["kept"]!!.jsonArray.size)
                val log = File(outs[n], "engine.log").readText()
                assertTrue("pass " in log && "timing: outside total" in log, "the job's log has a count's lines")
                assertEquals(n == 1, "kept from an earlier job: the registry, the cities, the parts, the engine's indexes" in log)
            }
        }
    }

    @Test fun `a job with other cities makes its own, and a failing job ends the launch after the jobs before it`() {
        val dir = Files.createTempDirectory("jobs-other").toFile()
        val (cities, parts) = setUp(dir)
        // its boundary beside it, named from the base folder as the first file's is
        val other = writeTestCities(File(dir, "other/cities.json").also { it.parentFile.mkdirs() },
            listOf(TestCity("c", s, w, s + .0104, w + .02, listOf("DE"), "UTC")))
        other.writeText(other.readText().replace("\"boundary\": \"b/", "\"boundary\": \"other/b/"))
        val otherParts = File(dir, "other/parts").also { it.mkdirs() }
        val side = Side(pbf(File(dir, "old.osm.pbf"), 0), "2026-11-30T00:00:00Z")
        val alone = File(dir, "alone").also { count(parseArgs(args(side, other, otherParts, it), dir)) }
        val outs = (0..2).map { File(dir, "j$it") }
        val jobs = listOf(
            Job(args(side, cities, parts, outs[0]), File(outs[0], "engine.log"), File(outs[0], "job.json")),
            Job(args(side, other, otherParts, outs[1]), File(outs[1], "engine.log"), File(outs[1], "job.json")),
            Job(args(Side(File(dir, "none.osm.pbf"), side.today), cities, parts, outs[2]), File(outs[2], "engine.log"), File(outs[2], "job.json")),
            Job(args(side, cities, parts, File(dir, "j3")), null, File(dir, "j3/job.json")))
        var failed = 0
        runJobs(jobs, System.currentTimeMillis(), dir) { failed++ }
        assertEquals(1, failed)
        same(alone, outs[1])
        val second = Json.parseToJsonElement(File(outs[1], "job.json").readText()).jsonObject
        assertEquals(listOf("the registry"), second["kept"]!!.jsonArray.map { it.jsonPrimitive.content })
        assertTrue(File(outs[0], "job.json").exists())
        assertFalse(File(outs[2], "job.json").exists(), "the failed job has no done file")
        assertTrue("error:" in File(outs[2], "engine.log").readText())
        assertFalse(File(dir, "j3").exists(), "the job after the failed one is not started")
    }

    @Test fun `a jobs file's lines are counts with their log and done files taken out`() {
        val jobs = parseJobs(listOf("count\t--pbf\ta b.osm.pbf\t--log\tx/engine.log\t--today\t2026-12-01\t--done\tx/job.json", "",
            "count\t--pbf\tc.osm.pbf"))
        assertEquals(listOf("--pbf", "a b.osm.pbf", "--today", "2026-12-01"), jobs[0].args)
        assertEquals(File("x/engine.log"), jobs[0].log)
        assertEquals(File("x/job.json"), jobs[0].done)
        assertEquals(null, jobs[1].log)
        assertTrue(runCatching { parseJobs(listOf("nodegrid\t--pbf\tx")) }.isFailure)
        assertTrue(runCatching { parseJobs(listOf("")) }.isFailure)
    }
}
