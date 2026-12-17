package openquests

import java.io.File
import java.nio.file.Files
import kotlin.random.Random
import kotlin.test.Test
import kotlin.test.assertContentEquals
import kotlin.test.assertEquals
import kotlin.test.assertFailsWith
import kotlin.test.assertNull

/** Tier 2's rectangles given within the cities file ("box", "partsFrom", "partsAt") against the same as files. */
class InlineCitiesTest {
    private val dir: File = Files.createTempDirectory("inline-cities").toFile()

    private fun city(id: String, rel: Int, more: String) =
        """{"id": "$id", "name": "$id", "relation": $rel, "adminLevel": 2, "countryCodes": null, "timeZone": "UTC", """ +
            """"population": 1, "landAreaKm2": 1.0, "region": "tier2", $more}"""

    private fun geo(name: String, s: Double, w: Double, n: Double, e: Double) {
        File(dir, name).writeText("""{"type": "Polygon", "coordinates": [[[$w,$s],[$e,$s],[$e,$n],[$w,$n],[$w,$s]]]}""")
    }

    @Test fun `a box is the polygon of its boundary file, and parts by place are the parts of its parts file`() {
        val rnd = Random(3)
        geo("a.geojson", 50.0, 0.0, 50.5, 1.0); geo("b.geojson", 50.2, 0.2, 51.0, 0.7); geo("c.geojson", 50.0, 0.5, 51.0, 2.0)
        val entries = listOf("a", "b", "c").map { """{"id": "$it", "geometry": "$it.geojson"}""" }
        File(dir, "f0c0.json").writeText("""{"schema": 1, "city": "f0c0", "parts": [${entries.joinToString()}]}""")
        val own = File(dir, "parts").apply { mkdirs() }
        val filed = ArrayList<String>(); val inline = ArrayList<String>()
        for (i in 0 until 60) {
            val id = "f0c0-$i"
            val s = rnd.nextDouble(50.0, 50.9); val w = rnd.nextDouble(0.0, 0.9)
            val n = s + rnd.nextDouble(0.001, 0.05); val e = w + rnd.nextDouble(0.001, 0.05)
            val ring = listOf(s to w, s to e, n to e, n to w, s to w).joinToString { """{"lat": ${it.first}, "lon": ${it.second}}""" }
            File(dir, "$id.json").writeText("""{"type": "relation", "id": ${970 + i}, "members": [{"type": "way", "ref": 1, "role": "outer", "geometry": [$ring]}]}""")
            val at = (0..2).filter { rnd.nextBoolean() }
            if (at.isNotEmpty())
                File(own, "$id.json").writeText("""{"schema": 1, "city": "$id", "parts": [${at.joinToString { entries[it] }}]}""")
            filed += city(id, 970 + i, """"boundary": "$id.json", "box": [$s, $w, $n, $e]""")
            inline += city(id, 970 + i, """"box": [$s, $w, $n, $e]""" +
                if (at.isEmpty()) "" else """, "partsFrom": "f0c0.json", "partsAt": $at""")
        }
        val a = loadCities(File(dir, "filed.json").apply { writeText("""{"cities": [${filed.joinToString()}]}""") }, dir)
        val b = loadCities(File(dir, "inline.json").apply { writeText("""{"cities": [${inline.joinToString()}]}""") }, dir)
        assertEquals(a.map { listOf(it.index, it.id, it.relation, it.countryCodes, it.timeZone) },
            b.map { listOf(it.index, it.id, it.relation, it.countryCodes, it.timeZone) })
        for ((x, y) in a.zip(b)) {
            val p = x.polygon; val q = y.polygon
            assertContentEquals(doubleArrayOf(p.minLat, p.minLon, p.maxLat, p.maxLon), doubleArrayOf(q.minLat, q.minLon, q.maxLat, q.maxLon))
            val lats = doubleArrayOf(p.minLat, p.maxLat) + DoubleArray(40) { rnd.nextDouble(p.minLat - 0.01, p.maxLat + 0.01) }
            val lons = doubleArrayOf(p.minLon, p.maxLon) + DoubleArray(40) { rnd.nextDouble(p.minLon - 0.01, p.maxLon + 0.01) }
            for (lat in lats) for (lon in lons) assertEquals(p.contains(lat, lon), q.contains(lat, lon))
        }
        val pa = loadParts(own, a, dir)
        // a parts folder with a file of an inline city's name: never read
        val none = File(dir, "none").apply { mkdirs() }.also { File(it, "f0c0-0.json").writeText("not JSON") }
        val pb = loadParts(none, b, dir)
        assertEquals(pa.map { Triple(it.index, it.id, it.city) }, pb.map { Triple(it.index, it.id, it.city) })
        for ((x, y) in pa.zip(pb)) repeat(50) {
            val lat = rnd.nextDouble(49.9, 51.1); val lon = rnd.nextDouble(-0.1, 2.1)
            assertEquals(x.polygon.contains(lat, lon), y.polygon.contains(lat, lon))
        }
    }

    @Test fun `neither boundary nor box is an error, and a place past the registry's end too`() {
        val f = File(dir, "bad.json").apply { writeText("""{"cities": [${city("x", 1, """"region2": 1""")}]}""") }
        assertFailsWith<IllegalArgumentException> { loadCities(f, dir) }
        File(dir, "r.json").writeText("""{"schema": 1, "city": "r", "parts": []}""")
        val g = File(dir, "past.json").apply { writeText("""{"cities": [${city("x", 1, """"box": [1.0, 1.0, 2.0, 2.0], "partsFrom": "r.json", "partsAt": [0]""")}]}""") }
        val cities = loadCities(g, dir)
        assertFailsWith<IndexOutOfBoundsException> { loadParts(dir, cities, dir) }
        val h = File(dir, "plain.json").apply { writeText("""{"cities": [${city("x", 1, """"box": [1.0, 1.0, 2.0, 2.0]""")}]}""") }
        assertNull(loadCities(h, dir).single().partsFrom)
        assertEquals(0, loadParts(dir, loadCities(h, dir), dir).size)
    }
}
