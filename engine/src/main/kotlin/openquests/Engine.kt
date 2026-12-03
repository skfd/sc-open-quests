package openquests

import crosby.binary.Osmformat
import de.westnordost.streetcomplete.ApplicationConstants.MAX_OSM_TAG_VALUE_LENGTH
import de.westnordost.streetcomplete.data.osm.geometry.ElementGeometry
import de.westnordost.streetcomplete.data.osm.geometry.ElementGeometryCreator
import de.westnordost.streetcomplete.data.osm.mapdata.Element
import de.westnordost.streetcomplete.data.osm.mapdata.ElementType
import de.westnordost.streetcomplete.data.osm.mapdata.LatLon
import de.westnordost.streetcomplete.data.osm.mapdata.MapDataWithGeometry
import de.westnordost.streetcomplete.data.osm.mapdata.Node
import de.westnordost.streetcomplete.data.osm.mapdata.Relation
import de.westnordost.streetcomplete.data.osm.mapdata.RelationMember
import de.westnordost.streetcomplete.data.osm.mapdata.Way
import de.westnordost.streetcomplete.util.math.measuredLength
import kotlinx.datetime.TimeZone
import java.io.Writer
import java.util.concurrent.ConcurrentLinkedQueue
import java.util.concurrent.atomic.AtomicLongArray
import java.util.stream.IntStream
import kotlin.math.roundToLong

const val NODE = 0
const val WAY = 1
const val RELATION = 2
/** Counts slots per (city, quest): nodes, ways, relations, agedOnly (all at the default resurvey
 *  multiplier 1); the note quest's notes; open and agedOnly at the other two resurvey settings of the
 *  app (ResurveyIntervals: 0.5 "more often", 2 "less often"); the note quest with "show all notes". */
const val AGED = 3
const val NOTE = 4
const val OPEN_05 = 5
const val OPEN_2 = 6
const val AGED_05 = 7
const val AGED_2 = 8
const val ALL_NOTES = 9
private const val SLOTS = 10

/** Bits of a match, from [matchVariants] */
const val M_NOW = 1
const val M_AGED = 2
const val M_05 = 4
const val M_AGED_05 = 8
const val M_2 = 16
const val M_AGED_2 = 32

/**
 * Evaluates one quest on one element for every variant that is counted: at the default resurvey
 * multiplier, and (for a quest that [usesAge]) at 0.5 and 2; each match is agedOnly if it does not
 * hold at [EngineClock.LONG_AGO], where every `older today -N` test is false whatever the multiplier.
 * Every variant runs [test] itself: `newer` tests make the variants no subsets of each other.
 */
inline fun matchVariants(usesAge: Boolean, test: () -> Boolean): Int {
    val now = test()
    if (!usesAge) return if (now) M_NOW else 0
    val m05 = Resurvey.at(Resurvey.HALF, test)
    val m2 = Resurvey.at(Resurvey.DOUBLE, test)
    if (!now && !m05 && !m2) return 0
    val past = EngineClock.at(EngineClock.LONG_AGO, test)
    var r = 0
    if (now) r = r or M_NOW or (if (past) 0 else M_AGED)
    if (m05) r = r or M_05 or (if (past) 0 else M_AGED_05)
    if (m2) r = r or M_2 or (if (past) 0 else M_AGED_2)
    return r
}
internal val TYPE_NAMES = listOf("node", "way", "relation")
private val NO_QUESTS = IntArray(0)

/** Ways that count towards the `highwayKm` denominator: the road network a car or bike quest
 *  could be about. Area highways (`area=yes`) are left out. */
val HIGHWAY_KM_VALUES: Set<String> = listOf(
    "motorway", "trunk", "primary", "secondary", "tertiary", "unclassified", "residential", "service",
    "living_street",
).let { base -> base + base.filter { it in setOf("motorway", "trunk", "primary", "secondary", "tertiary") }.map { "${it}_link" } }
    .toSet()

/** Counts of one engine pass, indexed by city, quest (index into [Engine.quests]) and type. */
class Counts(val cityCount: Int, val questCount: Int) {
    /** per (city, quest): the slots above */
    val perQuest = AtomicLongArray(cityCount * questCount * SLOTS)
    val taggedNodes = AtomicLongArray(cityCount)
    val taggedWays = AtomicLongArray(cityCount)
    /** sum over ways of their length rounded to whole millimetres, so the total is exact and
     *  independent of the order in which threads add */
    val highwayMm = AtomicLongArray(cityCount)

    fun slot(city: Int, quest: Int, kind: Int) = (city * questCount + quest) * SLOTS + kind
    fun get(city: Int, quest: Int, kind: Int) = perQuest[slot(city, quest, kind)]
    fun open(city: Int, quest: Int) =
        get(city, quest, NODE) + get(city, quest, WAY) + get(city, quest, RELATION) + get(city, quest, NOTE)
    fun agedOnly(city: Int, quest: Int) = get(city, quest, AGED)

    /** one match of [quest] in [city] with the bits of [matchVariants]; [type] for the default */
    fun add(city: Int, quest: Int, type: Int, mask: Int) {
        if (mask and M_NOW != 0) perQuest.incrementAndGet(slot(city, quest, type))
        if (mask and M_AGED != 0) perQuest.incrementAndGet(slot(city, quest, AGED))
        if (mask and M_05 != 0) perQuest.incrementAndGet(slot(city, quest, OPEN_05))
        if (mask and M_AGED_05 != 0) perQuest.incrementAndGet(slot(city, quest, AGED_05))
        if (mask and M_2 != 0) perQuest.incrementAndGet(slot(city, quest, OPEN_2))
        if (mask and M_AGED_2 != 0) perQuest.incrementAndGet(slot(city, quest, AGED_2))
    }
}

/** Diagnostics of one pass, printed to the log. */
class PassStats {
    /** tagged elements whose centre was computed (any city or none) */
    val located = AtomicLongArray(3)
    /** tagged elements in some city */
    val inCity = AtomicLongArray(3)
    /** tagged elements without SC geometry: way with a missing node or < 2 positions, relation
     *  with no usable member way */
    val noGeometry = AtomicLongArray(3)
    /** SC's ElementGeometryCreator threw (e.g. ways it could not join) */
    val geometryErrors = AtomicLongArray(3)
    /** tagged elements skipped because their bounding box misses every city's */
    val outsideBboxes = AtomicLongArray(3)
    /** tagged relations the app drops on download (ignoreRelation) */
    val ignoredRelations = java.util.concurrent.atomic.AtomicLong()
    /** matches (element, quest) not counted because an open note sits on their position */
    val hiddenByNotes = java.util.concurrent.atomic.AtomicLong()
    /** the cities whose area lists `-Dopenquests.areaIndex=verify` found the same from the index and from the scan */
    val cityListsVerified = java.util.concurrent.atomic.AtomicLong()
    /** the cities with dates to find whose records by tile `verify` found the same from the city's lists and from the scan */
    val cityDatesVerified = java.util.concurrent.atomic.AtomicLong()
    val timings: MutableMap<String, Double> = java.util.Collections.synchronizedMap(LinkedHashMap<String, Double>())
}

/** The names of the log's `timing: engine` line, in the order an engine has always given them */
private val ENGINE_INIT_NAMES = listOf("city index", "parts of each city", "part indexes", "part counters", "gates",
    "zones and quests by type", "match cache", "counters", "untagged check")

/**
 * What an [Engine] makes from its registry, cities and parts and then only reads: the indexes over the cities' and
 * the parts' polygons, each quest's gate in each city, the zones. Nothing here depends on the map data or the clock,
 * so the jobs of one launch (Main.kt, `jobs`) that share a cities file make it once; an engine given none makes its
 * own, as before. [timing] gets the names of the `timing: engine` line these steps always had.
 */
class EngineIndexes(val registry: Registry, val cities: List<City>, val parts: List<Part>, timing: Timing) {
    private val lap = timing.lap()
    val quests: List<QuestDef> = registry.countedQuests
    val cityIndex = CityIndex(cities)
    init { lap.to("city index") }

    /** each city's parts (indices into [parts]) and an index over their polygons (null for a city without) */
    val partsOfCity: Array<IntArray> = partsByCity(cities.size, parts)
    init { lap.to("parts of each city") }
    val partIndex: Array<PolygonIndex?> = Array(cities.size) { c ->
        // clipped to the city: every point asked of a city's parts lies in the city
        partsOfCity[c].takeIf { it.isNotEmpty() }?.let { ps -> PolygonIndex(ps.map { parts[it].polygon }, clip = cities[c].polygon) }
    }
    init { lap.to("part indexes") }

    /** gate[city][quest]: [Gate.ON], [Gate.OFF] or [Gate.BY_POSITION] (see gateOf) */
    val gate: Array<ByteArray> = Array(cities.size) { c -> ByteArray(quests.size) { gateOf(cities[c], quests[it].countries) } }

    /** enabled[city][quest]: the quest may count somewhere in the city; where [gate] is BY_POSITION, only
     *  where [Engine.enabledAt] says so */
    val enabled: Array<BooleanArray> = Array(cities.size) { c -> BooleanArray(quests.size) { gate[c][it] != Gate.OFF } }
    init { lap.to("gates") }

    /** the zone each city's age filters run in; null for all when every city is in the JVM's zone (nothing is
     *  overridden, as before cities could differ) */
    val zones: Array<TimeZone?> = run {
        val jvm = TimeZone.currentSystemDefault()
        if (cities.all { it.zone == jvm }) arrayOfNulls(cities.size) else Array(cities.size) { cities[it].zone }
    }
    val questsByType: Array<IntArray> = Array(3) { t ->
        val type = ElementType.entries[t]
        quests.indices.filter { quests[it].matcher?.includesElementType(type) == true }.toIntArray()
    }
    init { lap.to("zones and quests by type") }
}

/**
 * One pass over a PBF: every tagged element gets its quest marker position the way the app computes
 * it (SC's ElementGeometryCreator), is assigned to the cities whose polygon contains that position,
 * and is matched against every counted quest (filter quests and ported custom quests) enabled in those
 * cities.
 *
 * The file must be sorted Type_then_ID (Geofabrik, osmium). Stages: relations are scanned first for
 * the ids of their member ways; then nodes (kept as an id -> position index); then ways (member ways
 * of tagged relations keep their node positions); then relations.
 *
 * [indexes]: made by an earlier job of the same launch from these very [registry], [cities] and [parts]
 * ([EngineIndexes]); null makes them here. Everything a pass counts or caches is this object's own.
 */
class Engine(val registry: Registry, val cities: List<City>, val parts: List<Part> = emptyList(), indexes: EngineIndexes? = null) {
    /** the log's `timing: engine` line: what making this object took, each part named ([initLap] between the
     *  properties below, which are made in the order they stand in; the indexes' names from [EngineIndexes],
     *  0 when they were made by an earlier job) */
    val initTiming = Timing("engine").also { t -> ENGINE_INIT_NAMES.forEach { t.add(it, 0L) } }

    private val ix: EngineIndexes = indexes?.also {
        require(it.registry === registry && it.cities === cities && it.parts === parts) { "indexes of another registry, cities or parts" }
    } ?: EngineIndexes(registry, cities, parts, initTiming)
    private val initLap = initTiming.lap()

    /** the log's `timing: pass` line: [run]'s steps, and what Main adds to them */
    val passTiming = Timing("pass")

    val quests: List<QuestDef> = ix.quests
    private val cityIndex = ix.cityIndex

    /** each city's parts (indices into [parts]) and an index over their polygons (null for a city without) */
    val partsOfCity: Array<IntArray> = ix.partsOfCity
    private val partIndex: Array<PolygonIndex?> = ix.partIndex
    /** per (part, quest): the open quests at resurvey x1 whose position is in the part, as the city counts them */
    val partOpen = AtomicLongArray(parts.size * quests.size)
    /** per (part, quest): of [partOpen], those open only because of time (the part's `agedOnly`) */
    val partAged = AtomicLongArray(parts.size * quests.size)
    init { initLap.to("part counters") }

    /** the parts of city [c] whose polygon contains [p] (indices into [parts]) */
    private fun partsAt(c: Int, p: LatLon): IntArray {
        val index = partIndex[c] ?: return CityIndex.NONE
        val local = index.at(p.latitude, p.longitude)
        return if (local.isEmpty()) local else IntArray(local.size) { partsOfCity[c][local[it]] }
    }

    /** --dump-state: the place set of a record at [p] in the cities [cityIdx], from the exact position: the parts
     *  holding it as [partsAt] counts them, and each city of [cityIdx] as the pseudo part `city:<id>` (index
     *  parts.size + city, StateDump's partIds), so a city's counts can be summed from the state as exactly as a
     *  part's (a test on the record's rounded position can put a point on a cell edge in the wrong cell) */
    private fun placeSetAt(cityIdx: IntArray, p: LatLon): Int {
        val st = state ?: return 0
        if (!st.places) return 0
        var all = IntArray(cityIdx.size) { parts.size + cityIdx[it] }
        for (c in cityIdx) {
            val h = partsAt(c, p)
            if (h.isNotEmpty()) all += h
        }
        return st.placeSet(all)
    }

    /** one open quest [qi] counted in a city: count it in [hits], the parts of that city holding its position;
     *  [aged] when it is open only because of time */
    private fun countParts(qi: Int, hits: IntArray, aged: Boolean) {
        for (part in hits) {
            partOpen.incrementAndGet(part * quests.size + qi)
            if (aged) partAged.incrementAndGet(part * quests.size + qi)
        }
    }
    /** gate[city][quest]: [Gate.ON], [Gate.OFF] or [Gate.BY_POSITION] (see gateOf) */
    val gate: Array<ByteArray> = ix.gate

    /** enabled[city][quest]: the quest may count somewhere in the city; where [gate] is BY_POSITION, only
     *  where [enabledAt] says so */
    val enabled: Array<BooleanArray> = ix.enabled

    /** whether quest [qi] counts at [p] in city [c], given [ids], the region ids at [p] (asked only when needed) */
    inline fun enabledAt(c: Int, qi: Int, ids: () -> List<String>): Boolean = when (gate[c][qi]) {
        Gate.ON -> true
        Gate.OFF -> false
        else -> quests[qi].countries.isEnabledIn(ids())
    }

    /** the zone each city's age filters run in; null for all when every city is in the JVM's zone (nothing is
     *  overridden, as before cities could differ) */
    val zones: Array<TimeZone?> = ix.zones
    private val questsByType: Array<IntArray> = ix.questsByType
    private val geometryCreator = ElementGeometryCreator()
    init { initLap.to("zones and quests by type") }
    private val matchCache: MatchCache? = if (MATCH_CACHE == "false") null else MatchCache(quests, questsByType)
    init { initLap.to("match cache") }

    val counts = Counts(cities.size, quests.size)
    val stats = PassStats()
    init { initLap.to("counters") }

    /** the open notes at asOf; null when the run has no notes clip (nothing hidden, note quest not counted) */
    var notes: OpenNotes? = null

    /** optional: counted quests (default resurvey multiplier) per map tile, for heatmaps */
    var grid: TileGrid? = null

    /** optional (--dump-state): every match and every quest waiting for its date, see [StateDump] */
    var state: StateDump? = null

    /** optional: lines "quest type id version timestampMs city lat lon agedOnly" for these quests */
    var dumpQuests: Set<String> = emptySet()

    /** optional: dump only these elements, as sorted keys `id * 4 + type ordinal` (--dump-ids); with no
     *  --dump-quests, every quest of theirs */
    var dumpIds: LongArray? = null

    private fun dumps(quest: String, type: Int, id: Long): Boolean {
        val ids = dumpIds ?: return quest in dumpQuests
        return (dumpQuests.isEmpty() || quest in dumpQuests) && java.util.Arrays.binarySearch(ids, id * 4 + type) >= 0
    }
    private val dumpLines = ConcurrentLinkedQueue<String>()

    /** optional: every tagged element whose quest position is in this city (index into [cities]), as
     *  JSON lines for tools/sc-harness CheckCustomQuests, which runs SC's own quest classes on them */
    var dumpElementsCity: Int = -1
    /** how AreaPass cuts the map data; CITY only for oracle checks */
    var areaUnit: AreaUnit = AreaUnit.TILES
    private val elementLines = ConcurrentLinkedQueue<String>()

    init {
        // Untagged elements are skipped below; make sure no quest would match one. SC itself
        // relies on mayEvaluateToTrueWithNoTags, which is conservative (true for `highway ~ ...`).
        val untagged = listOf(Node(1, LatLon(0.0, 0.0)), Way(1, emptyList()), Relation(1, emptyList()))
        for (q in quests) {
            val matcher = q.matcher ?: continue // area quests see untagged elements too (AreaPass)
            require(untagged.none { matcher.matches(it) }) { "${q.name} matches untagged elements" }
        }
        initLap.to("untagged check")
    }

    fun writeDump(w: Writer) {
        w.write("quest\ttype\tid\tversion\ttimestamp_ms\tcity\tlat\tlon\tagedOnly\n")
        dumpLines.sorted().forEach { w.write(it); w.write("\n") }
    }

    /** the area pass's map data of [dumpElementsCity], keyed by "type id"; replaces the main pass's
     *  lines for the same elements and adds the context (untagged way nodes, elements outside) */
    private val areaElementLines = HashMap<String, String>()

    /** JSON lines, sorted by type and id */
    fun writeElements(w: Writer) {
        val byKey = HashMap<String, String>()
        for (l in elementLines) byKey[l.substringBefore(",\"version\"")] = l
        for ((k, l) in areaElementLines) byKey[k] = l
        byKey.values.sortedWith(compareBy({ TYPE_NAMES.indexOf(it.substringAfter("\"type\":\"").substringBefore('"')) },
            { it.substringAfter("\"id\":").substringBefore(',').toLong() }))
            .forEach { w.write(it); w.write("\n") }
    }

    /** AreaPass: the whole map data of the dumped city, each element flagged with whether its quest
     *  position is inside the city polygon (the oracle only reports those) */
    fun dumpAreaElements(city: City, mapData: MapDataWithGeometry) {
        if (city.index != dumpElementsCity) return
        log("area: dumping ${city.id}'s map data, bbox ${mapData.boundingBox}")
        for (e in mapData) {
            val type = e.type.ordinal
            val center = mapData.getGeometry(e.type, e.id)?.center
            val inCity = center != null && city.polygon.contains(center.latitude, center.longitude)
            val line = elementJson(e, type, center, inCity)
            areaElementLines[line.substringBefore(",\"version\"")] = line
        }
    }

    /** AreaPass, --dump-state: area quest [qi] not open now but from [dueMinute] on, at the default setting */
    fun dueArea(qi: Int, e: Element, center: LatLon, dueMinute: Int) {
        val hidden = notes?.hides(center) == true
        state?.due(e.type.ordinal, e.id, center.latitude, center.longitude, qi, hidden, M_NOW, dueMinute,
            placeSetAt(cityIndex.citiesAt(center.latitude, center.longitude), center))
    }

    /** AreaPass: one result of area quest [qi] in city [c], with the bits of [matchVariants] */
    fun countArea(c: Int, qi: Int, e: Element, center: LatLon, mask: Int) {
        val type = e.type.ordinal
        val hidden = notes?.hides(center) == true
        state?.let { it.match(type, e.id, center.latitude, center.longitude, qi, mask, hidden, placeSetAt(intArrayOf(c), center)) }
        if (hidden) { if (mask and M_NOW != 0) stats.hiddenByNotes.incrementAndGet(); return }
        counts.add(c, qi, type, mask)
        if (mask and M_NOW == 0) return
        val aged = mask and M_AGED != 0
        if (partIndex[c] != null) countParts(qi, partsAt(c, center), aged)
        grid?.add(qi, center)
        if (dumps(quests[qi].name, type, e.id)) {
            dumpLines += "${quests[qi].name}\t${TYPE_NAMES[type]}\t${e.id}\t${e.version}\t${e.timestampEdited}\t" +
                "${cities[c].id}\t${center.latitude}\t${center.longitude}\t$aged"
        }
    }

    private fun elementJson(e: Element, type: Int, center: LatLon?, inCity: Boolean? = null): String =
        "{\"type\":\"${TYPE_NAMES[type]}\",\"id\":${e.id},\"version\":${e.version},\"timestamp\":${e.timestampEdited}," +
            "\"tags\":${e.tags.entries.sortedBy { it.key }.joinToString(",", "{", "}") { "${jsonString(it.key)}:${jsonString(it.value)}" }}," +
            // way node ids: SC's isArea() (and so getFeature()'s geometry type) needs isClosed
            (if (e is Way) "\"nodes\":${e.nodeIds.joinToString(",", "[", "]")}," else "") +
            (if (e is Relation) "\"members\":${e.members.joinToString(",", "[", "]") {
                "{\"type\":\"${TYPE_NAMES[it.type.ordinal]}\",\"ref\":${it.ref},\"role\":${jsonString(it.role)}}" }}," else "") +
            (if (inCity != null) "\"inCity\":$inCity," else "") +
            (if (center != null) "\"lat\":${center.latitude},\"lon\":${center.longitude}" else "\"geometry\":null") + "}"

    // ---------------------------------------------------------------------------------------------
    // matching

    /** the zone of the cities in [cityIdx], null when no city's zone is overridden; cities that overlap must share one */
    private fun zoneOf(cityIdx: IntArray, center: LatLon): TimeZone? {
        val z = zones[cityIdx[0]] ?: return null
        for (c in cityIdx) require(zones[c] == z) {
            "cities ${cities[cityIdx[0]].id} and ${cities[c].id} both hold $center but are in different time zones ($z, ${zones[c]})"
        }
        return z
    }

    private fun offer(e: Element, type: Int, cityIdx: IntArray, center: LatLon) =
        EngineZone.at(zoneOf(cityIdx, center)) { offerInZone(e, type, cityIdx, center) }

    private fun offerInZone(e: Element, type: Int, cityIdx: IntArray, center: LatLon) {
        if (dumpElementsCity >= 0 && dumpElementsCity in cityIdx) elementLines += elementJson(e, type, center)
        // the region ids at the position, for quests gated by position; looked up once, when first needed
        var ids: List<String>? = null
        // the parts holding the position, per city of cityIdx; looked up once, when a quest first counts there
        var partHits: Array<IntArray?>? = null
        // --dump-state: the record's place set, looked up once, when the first record is written
        var pset = -1
        // what the element's signature settles for every city alike (MatchCache); without it every quest is asked
        val settled = matchCache?.outcome(type, e)
        if (settled != null && MATCH_CACHE == "verify") verifySettled(e, type, settled)
        val sure = settled?.sure ?: NO_QUESTS
        val ask = settled?.ask ?: questsByType[type]
        for (j in 0 until sure.size + ask.size) {
            val isSure = j < sure.size
            val qi = if (isSure) sure[j] else ask[j - sure.size]
            var anyEnabled = false
            for (c in cityIdx) if (enabled[c][qi]) { anyEnabled = true; break }
            if (!anyEnabled) continue
            val q = quests[qi]
            val matcher = q.matcher!!
            if (!isSure && !matcher.mayMatch(e)) continue
            // agedOnly: would it still match if no `older today -N` (or `< today`) test could be true?
            val mask = if (isSure) settled!!.sureMask[j] else matchVariants(q.usesAge) { matcher.matches(e) }
            val st = state
            // --dump-state: not open now at a setting, but from some day on (each of the three settings)
            var due = -1
            var due05 = -1
            var due2 = -1
            if (st != null && q.usesAge && !isSure) {
                if (mask and M_NOW == 0) due = StateDump.dueMinute { matcher.matches(e) }
                if (mask and M_05 == 0) due05 = StateDump.dueMinute { Resurvey.at(Resurvey.HALF) { matcher.matches(e) } }
                if (mask and M_2 == 0) due2 = StateDump.dueMinute { Resurvey.at(Resurvey.DOUBLE) { matcher.matches(e) } }
            }
            if (mask == 0 && due < 0 && due05 < 0 && due2 < 0) continue
            // mayCreateQuest: not in a country where the quest is off (only a city gated by position asks)
            var here = false
            for (c in cityIdx) if (enabledAt(c, qi) { ids ?: regionIdsAt(center).also { ids = it } }) { here = true; break }
            if (!here) continue
            val hidden = notes?.hides(center) == true
            if (st != null) {
                if (pset < 0) pset = placeSetAt(cityIdx, center)
                if (mask != 0) st.match(type, e.id, center.latitude, center.longitude, qi, mask, hidden, pset)
                if (due >= 0) st.due(type, e.id, center.latitude, center.longitude, qi, hidden, M_NOW, due, pset)
                if (due05 >= 0) st.due(type, e.id, center.latitude, center.longitude, qi, hidden, M_05, due05, pset)
                if (due2 >= 0) st.due(type, e.id, center.latitude, center.longitude, qi, hidden, M_2, due2, pset)
            }
            if (mask == 0) continue
            if (hidden) { if (mask and M_NOW != 0) stats.hiddenByNotes.incrementAndGet(); continue }
            val aged = mask and M_AGED != 0
            if (mask and M_NOW != 0) grid?.add(qi, center)
            for (k in cityIdx.indices) {
                val c = cityIdx[k]
                if (!enabledAt(c, qi) { ids ?: regionIdsAt(center).also { ids = it } }) continue
                counts.add(c, qi, type, mask)
                if (mask and M_NOW != 0 && partIndex[c] != null) {
                    val hits = (partHits ?: arrayOfNulls<IntArray>(cityIdx.size).also { partHits = it })
                    countParts(qi, hits[k] ?: partsAt(c, center).also { hits[k] = it }, aged)
                }
                if (mask and M_NOW != 0 && dumps(q.name, type, e.id)) {
                    dumpLines += "${q.name}\t${TYPE_NAMES[type]}\t${e.id}\t${e.version}\t${e.timestampEdited}\t" +
                        "${cities[c].id}\t${center.latitude}\t${center.longitude}\t$aged"
                }
            }
        }
    }

    /** `-Dopenquests.matchCache=verify`: [settled] against every quest asked of [e], the dates of --dump-state too */
    private fun verifySettled(e: Element, type: Int, settled: MatchCache.Outcome) {
        for (qi in questsByType[type]) {
            if (qi in settled.ask) continue
            val q = quests[qi]
            val matcher = q.matcher!!
            val mask = matchVariants(q.usesAge) { matcher.matches(e) }
            val i = settled.sure.indexOf(qi)
            val expected = if (i >= 0) settled.sureMask[i] else 0
            check(mask == expected) { "match cache: ${q.name} on ${TYPE_NAMES[type]} ${e.id}: settled $expected, asked $mask" }
            if (!q.usesAge || mask and (M_NOW or M_05 or M_2) == (M_NOW or M_05 or M_2)) continue
            check(StateDump.dueMinute { matcher.matches(e) } < 0 &&
                StateDump.dueMinute { Resurvey.at(Resurvey.HALF) { matcher.matches(e) } } < 0 &&
                StateDump.dueMinute { Resurvey.at(Resurvey.DOUBLE) { matcher.matches(e) } } < 0) {
                "match cache: ${q.name} on ${TYPE_NAMES[type]} ${e.id}: settled as never open, but it has a date"
            }
        }
    }

    private fun locate(type: Int, center: LatLon): IntArray {
        stats.located.incrementAndGet(type)
        val cityIdx = cityIndex.citiesAt(center.latitude, center.longitude)
        if (cityIdx.isNotEmpty()) stats.inCity.incrementAndGet(type)
        return cityIdx
    }

    // ---------------------------------------------------------------------------------------------
    // the pass

    fun run(blobs: List<ByteArray>) {
        val lap = passTiming.lap()
        val wayStart = lowerBound(blobs, BlockKind.WAYS)
        val relStart = lowerBound(blobs, BlockKind.RELATIONS)
        log("blocks: nodes [0,$wayStart) ways [$wayStart,$relStart) relations [$relStart,${blobs.size})")
        lap.to("block bounds")

        var t0 = System.nanoTime()
        val neededWays = parallelMap(relStart, blobs.size) { i ->
            memberWaysOfTaggedRelations(decodeBlock(blobs[i]).also { require(it.kind() == BlockKind.RELATIONS) })
        }.let { lists ->
            val all = LongArray(lists.sumOf { it.size })
            var k = 0
            for (l in lists) { l.copyInto(all, k); k += l.size }
            all.sort()
            all.distinctSorted()
        }
        timing("relation member scan", t0, "${neededWays.size} member ways of tagged relations")
        lap.to("relation member scan")

        t0 = System.nanoTime()
        // the area pass reads every node's version, time and tags off the same table (NodeStore)
        val keepNodes = AREA_PASS && quests.any { it.area != null }
        val tagDict = if (keepNodes) TagDict() else null
        val nodes = NodeStore(parallelMap(0, wayStart) { i ->
            processNodes(decodeBlock(blobs[i]).also { require(it.kind() == BlockKind.NODES) }, keepNodes, tagDict)
        }, tagDict)
        timing("nodes", t0, "${nodes.size} nodes")
        lap.to("nodes")

        t0 = System.nanoTime()
        // the area pass takes its ways off the same read (AreaPass.collectWay): a way's block is decoded once
        // and each of its nodes looked up once for both passes
        val area = if (keepNodes) AreaPass(this, blobs, wayStart, relStart, nodes, areaUnit, tagDict!!) else null
        val wayBlocks = parallelMap(wayStart, relStart) { i ->
            processWays(decodeBlock(blobs[i]).also { require(it.kind() == BlockKind.WAYS) }, nodes, neededWays, area)
        }
        val memberWays = SortedIdMap(wayBlocks.map { it.keptIds to it.keptCoords })
        timing("ways", t0, "${memberWays.size} member ways kept")
        lap.to("ways")

        t0 = System.nanoTime()
        parallelMap(relStart, blobs.size) { i ->
            processRelations(decodeBlock(blobs[i]), memberWays)
        }
        timing("relations", t0, "")
        lap.to("relations")
        matchCache?.logStats()
        lap.to("match cache lines")

        // the chunks are let go once they are one table: nothing else may hold them while the cities run
        if (area != null) area.run(memberWays, wayBlocks.mapTo(ArrayList()) { b -> b.areaWays!!.also { b.areaWays = null } })
        else AreaPass(this, blobs, wayStart, relStart, nodes, areaUnit, tagDict ?: TagDict()).run(memberWays, ArrayList())
        lap.to("area")
        notes?.let { countNotes(it) }
        lap.to("notes")
    }

    /** The note quest: one quest per note quest whose position is in the city (OsmNoteQuest's position
     *  is the note's). Notes are not hidden by other notes. */
    private fun countNotes(notes: OpenNotes) {
        val t0 = System.nanoTime()
        val qi = quests.indexOfFirst { it.countsNotes }
        require(qi >= 0) { "notes given but the registry has no note quest" }
        for (note in notes.quests) {
            val p = note.position
            val inCities = cityIndex.citiesAt(p.latitude, p.longitude).filter { c -> enabledAt(c, qi) { regionIdsAt(p) } }
            for (c in inCities) {
                counts.perQuest.incrementAndGet(counts.slot(c, qi, NOTE))
                if (partIndex[c] != null) countParts(qi, partsAt(c, p), aged = false)
            }
            if (inCities.isNotEmpty()) grid?.add(qi, p)
        }
        // the app's other setting, "show all notes": every open note is a quest
        for (note in notes.allQuests) {
            val p = note.position
            for (c in cityIndex.citiesAt(p.latitude, p.longitude)) {
                if (enabledAt(c, qi) { regionIdsAt(p) }) counts.perQuest.incrementAndGet(counts.slot(c, qi, ALL_NOTES))
            }
        }
        // NotesDownloader asks for at most 10,000 notes per download; more in a city's bbox and the
        // app would miss some after downloading the whole city at once
        val (busiest, inBbox) = cities.map { city ->
            val pg = city.polygon
            city to notes.open.count { val p = it.position
                p.latitude in pg.minLat..pg.maxLat && p.longitude in pg.minLon..pg.maxLon }
        }.maxBy { it.second }
        if (inBbox > 10_000) log("warning: ${busiest.id} has $inBbox open notes in its bbox, over the app's download limit of 10,000")
        timing("notes", t0, "${notes.open.size} open, ${notes.quests.size} note quests; most open notes in a city bbox: " +
            "$inBbox (${busiest.id}); quests hidden by a note: ${stats.hiddenByNotes.get()}")
    }

    private fun timing(stage: String, t0: Long, note: String) {
        val s = (System.nanoTime() - t0) / 1e9
        stats.timings[stage] = s
        log("%-22s %6.1f s  %s".format(stage, s, note))
    }

    private fun memberWaysOfTaggedRelations(b: Osmformat.PrimitiveBlock): LongArray {
        val out = LongList()
        for (g in b.primitivegroupList) for (r in g.relationsList) {
            if (r.keysCount == 0) continue
            var memId = 0L
            for (i in 0 until r.memidsCount) {
                memId += r.getMemids(i)
                if (r.getTypes(i) == Osmformat.Relation.MemberType.WAY) out.add(memId)
            }
        }
        return out.toArray()
    }

    private fun processNodes(b: Osmformat.PrimitiveBlock, keep: Boolean, dict: TagDict?): NodeBlock {
        val ctx = BlockContext(b)
        val out = NodeBlock(keep, dict)
        for (g in b.primitivegroupList) {
            if (g.hasDense()) {
                val d = g.dense
                val hasInfo = d.hasDenseinfo()
                val info = d.denseinfo
                val hasKv = d.keysValsCount > 0
                var id = 0L; var lat = 0L; var lon = 0L; var ts = 0L; var kv = 0
                for (i in 0 until d.idCount) {
                    id += d.getId(i); lat += d.getLat(i); lon += d.getLon(i)
                    if (hasInfo) ts += info.getTimestamp(i)
                    val lat7 = ctx.lat7(lat); val lon7 = ctx.lon7(lon)
                    val version = if (hasInfo) info.getVersion(i) else 1
                    out.add(id, pack(lat7, lon7), version, ts * ctx.dateGranularity)
                    if (!hasKv) continue
                    val start = kv
                    while (d.getKeysVals(kv) != 0) kv += 2
                    val end = kv
                    kv++
                    if (end == start) continue
                    val position = LatLon(lat7 / 1e7, lon7 / 1e7)
                    val cityIdx = locate(NODE, position)
                    if (cityIdx.isEmpty() && !keep) continue
                    val raw = TagMap((end - start) / 2)
                    var j = start
                    while (j < end) { raw.add(ctx.strings[d.getKeysVals(j)], ctx.strings[d.getKeysVals(j + 1)]); j += 2 }
                    val tags = fitTags("main", "node", id, raw)
                    if (keep && tags.isNotEmpty()) out.tagLast(tags)
                    if (cityIdx.isEmpty()) continue
                    val node = Node(id, position, tags, version, ts * ctx.dateGranularity)
                    for (c in cityIdx) counts.taggedNodes.incrementAndGet(c)
                    offer(node, NODE, cityIdx, position)
                }
            }
            for (n in g.nodesList) {
                val lat7 = ctx.lat7(n.lat); val lon7 = ctx.lon7(n.lon)
                val version = if (n.hasInfo()) n.info.version else 1
                out.add(n.id, pack(lat7, lon7), version, n.info.timestamp * ctx.dateGranularity)
                if (n.keysCount == 0) continue
                val position = LatLon(lat7 / 1e7, lon7 / 1e7)
                val cityIdx = locate(NODE, position)
                if (cityIdx.isEmpty() && !keep) continue
                val tags = fitTags("main", "node", n.id, tagsOf(n.keysList, n.valsList, ctx.strings))
                if (keep && tags.isNotEmpty()) out.tagLast(tags)
                if (cityIdx.isEmpty()) continue
                val node = Node(n.id, position, tags, version, n.info.timestamp * ctx.dateGranularity)
                for (c in cityIdx) counts.taggedNodes.incrementAndGet(c)
                offer(node, NODE, cityIdx, position)
            }
        }
        return out
    }

    private class WayBlock(val keptIds: LongArray, val keptCoords: Array<LongArray?>, var areaWays: AreaPass.WayChunk?)

    private fun processWays(
        b: Osmformat.PrimitiveBlock,
        nodes: NodeStore,
        neededWays: LongArray,
        area: AreaPass?,
    ): WayBlock {
        val ctx = BlockContext(b)
        val keptIds = LongList()
        val keptCoords = ArrayList<LongArray?>()
        val areaWays = area?.newWayChunk()
        var refs = LongArray(2000)
        var coords = LongArray(2000)
        var at = IntArray(2000) // each node's place in the node table, or -1
        val nodeCoords = nodes.coords
        for (g in b.primitivegroupList) for (w in g.waysList) {
            val tagged = w.keysCount > 0
            val needed = neededWays.binarySearch(w.id) >= 0
            if (!tagged && !needed && area == null) continue
            val rc = w.refsCount
            if (refs.size < rc) { refs = LongArray(rc * 2); coords = LongArray(rc * 2); at = IntArray(rc * 2) }
            var ref = 0L
            var complete = true
            for (i in 0 until rc) {
                ref += w.getRefs(i); refs[i] = ref
                val p = nodes.indexOf(ref)
                at[i] = p
                if (p >= 0) coords[i] = nodeCoords[p] else { coords[i] = NO_COORD; complete = false }
            }
            var raw: Map<String, String>? = null
            if (area != null) {
                val set = area.citySetOf(coords, rc)
                if (set != 0) {
                    raw = tagsOf(w.keysList, w.valsList, ctx.strings)
                    area.collectWay(areaWays!!, w.id, if (w.hasInfo()) w.info.version else 1, w.info.timestamp * ctx.dateGranularity,
                        set, refs, at, rc, fitTags("area", "way", w.id, raw))
                }
            }
            if (needed) { keptIds.add(w.id); keptCoords += if (complete) coords.copyOf(rc) else null }
            if (!tagged) continue
            // SC (MapData.getNodePositions): a way with a node missing has no geometry, so no quest
            if (!complete) { stats.noGeometry.incrementAndGet(WAY); continue }
            if (!bboxMayHit(coords, rc)) { stats.outsideBboxes.incrementAndGet(WAY); continue }

            val positions = ArrayList<LatLon>(rc)
            for (i in 0 until rc) positions += LatLon(unpackLat7(coords[i]) / 1e7, unpackLon7(coords[i]) / 1e7)
            val tags = fitTags("main", "way", w.id, raw ?: tagsOf(w.keysList, w.valsList, ctx.strings))
            val way = Way(w.id, LongArrayAsList(refs.copyOf(rc)), tags,
                if (w.hasInfo()) w.info.version else 1, w.info.timestamp * ctx.dateGranularity)
            val geometry = geometryOf(WAY) { geometryCreator.create(way, positions) } ?: continue
            val center = geometry.center
            val cityIdx = locate(WAY, center)
            if (cityIdx.isEmpty()) continue
            for (c in cityIdx) counts.taggedWays.incrementAndGet(c)
            if (tags["highway"] in HIGHWAY_KM_VALUES && tags["area"] != "yes") {
                // SC's spherical length (R = 6371 km), as used for the app's own measurements
                val mm = (positions.measuredLength() * 1000).roundToLong()
                for (c in cityIdx) counts.highwayMm.addAndGet(c, mm)
            }
            offer(way, WAY, cityIdx, center)
        }
        return WayBlock(keptIds.toArray(), keptCoords.toTypedArray(), areaWays)
    }

    private fun processRelations(b: Osmformat.PrimitiveBlock, memberWays: SortedIdMap<LongArray>) {
        require(b.kind() == BlockKind.RELATIONS)
        val ctx = BlockContext(b)
        for (g in b.primitivegroupList) for (r in g.relationsList) {
            if (r.keysCount == 0) continue
            val tags = fitTags("main", "relation", r.id, tagsOf(r.keysList, r.valsList, ctx.strings))
            // the app drops these while parsing a download, so no quest is ever on one
            if (ignoreRelation(tags)) { stats.ignoredRelations.incrementAndGet(); continue }
            val members = ArrayList<RelationMember>(r.memidsCount)
            // SC builds relation geometry from member ways only, skipping missing or incomplete ways
            // (allowIncomplete = true in MapDataControllerImpl); node and relation members are ignored.
            val wayGeometries = HashMap<Long, List<LatLon>>()
            var south = 90.0; var north = -90.0; var west = 180.0; var east = -180.0
            var memId = 0L
            for (i in 0 until r.memidsCount) {
                memId += r.getMemids(i)
                val type = when (r.getTypes(i)!!) {
                    Osmformat.Relation.MemberType.NODE -> ElementType.NODE
                    Osmformat.Relation.MemberType.WAY -> ElementType.WAY
                    Osmformat.Relation.MemberType.RELATION -> ElementType.RELATION
                }
                members += RelationMember(type, memId, ctx.strings[r.getRolesSid(i)])
                if (type != ElementType.WAY || memId in wayGeometries) continue
                val coords = memberWays[memId] ?: continue
                val positions = ArrayList<LatLon>(coords.size)
                for (c in coords) {
                    val lat = unpackLat7(c) / 1e7; val lon = unpackLon7(c) / 1e7
                    positions += LatLon(lat, lon)
                    if (lat < south) south = lat; if (lat > north) north = lat
                    if (lon < west) west = lon; if (lon > east) east = lon
                }
                wayGeometries[memId] = positions
            }
            if (wayGeometries.isEmpty()) { stats.noGeometry.incrementAndGet(RELATION); continue }
            if (!cityIndex.bboxMayHit(south, west, north, east)) { stats.outsideBboxes.incrementAndGet(RELATION); continue }
            val relation = Relation(r.id, members, tags,
                if (r.hasInfo()) r.info.version else 1, r.info.timestamp * ctx.dateGranularity)
            val geometry = geometryOf(RELATION) { geometryCreator.create(relation, wayGeometries) } ?: continue
            val center = geometry.center
            val cityIdx = locate(RELATION, center)
            if (cityIdx.isEmpty()) continue
            offer(relation, RELATION, cityIdx, center)
        }
    }

    private inline fun geometryOf(type: Int, create: () -> ElementGeometry?): ElementGeometry? {
        val g = try {
            create()
        } catch (e: RuntimeException) {
            stats.geometryErrors.incrementAndGet(type)
            return null
        }
        if (g == null) stats.noGeometry.incrementAndGet(type)
        return g
    }

    private fun bboxMayHit(coords: LongArray, n: Int): Boolean {
        var s = Int.MAX_VALUE; var nn = Int.MIN_VALUE; var w = Int.MAX_VALUE; var e = Int.MIN_VALUE
        for (i in 0 until n) {
            val lat = unpackLat7(coords[i]); val lon = unpackLon7(coords[i])
            if (lat < s) s = lat; if (lat > nn) nn = lat
            if (lon < w) w = lon; if (lon > e) e = lon
        }
        return cityIndex.bboxMayHit(s / 1e7, w / 1e7, nn / 1e7, e / 1e7)
    }
}

// -------------------------------------------------------------------------------------------------
// helpers

internal fun LongArray.distinctSorted(): LongArray {
    if (isEmpty()) return this
    var n = 1
    for (i in 1 until size) if (this[i] != this[n - 1]) this[n++] = this[i]
    return copyOf(n)
}

internal fun tagsOf(keys: List<Int>, vals: List<Int>, strings: Array<String>): Map<String, String> {
    val m = TagMap(keys.size)
    for (i in keys.indices) m.add(strings[keys[i]], strings[vals[i]])
    return m
}

/** SC's [Node]/[Way]/[Relation] reject a tag key or value of more than 255 code points, and OSM holds a
 *  few (node 5616691292, 2018 on: a description of 271). Both passes leave out just those tags, so that
 *  one element cannot stop a run; its other tags and its geometry count as usual. */
internal fun fitTags(pass: String, type: String, id: Long, tags: Map<String, String>): Map<String, String> {
    if (tags.all { (k, v) -> fitsTag(k) && fitsTag(v) }) return tags
    val kept = TagMap(tags.size)
    for ((k, v) in tags) if (fitsTag(k) && fitsTag(v)) kept.add(k, v)
    for (k in tags.keys - kept.keys) log("$pass: $type $id: tag '$k' is over $MAX_OSM_TAG_VALUE_LENGTH code points, left out")
    return kept
}

private fun fitsTag(s: String) =
    s.length <= MAX_OSM_TAG_VALUE_LENGTH || s.codePointCount(0, s.length) <= MAX_OSM_TAG_VALUE_LENGTH

class LongList {
    private var a = LongArray(8000); private var n = 0
    fun add(v: Long) { if (n == a.size) a = a.copyOf(n * 2); a[n++] = v }
    fun toArray() = a.copyOf(n)
}

/** Read-only List<Long> over a LongArray, so a Way's nodeIds need not box every id up front. */
class LongArrayAsList(private val a: LongArray, private val from: Int = 0, override val size: Int = a.size) : AbstractList<Long>(), RandomAccess {
    override fun get(index: Int): Long {
        if (index < 0 || index >= size) throw IndexOutOfBoundsException("$index of $size")
        return a[from + index]
    }

    /** the id at [index] as a primitive: [get] through `List<Long>` makes an object of each */
    fun long(index: Int): Long {
        if (index < 0 || index >= size) throw IndexOutOfBoundsException("$index of $size")
        return a[from + index]
    }
}

/** Sorted id -> value lookup over per-block arrays in file order (ids ascending across blocks). */
class SortedIdMap<T : Any>(blocks: List<Pair<LongArray, Array<T?>>>) {
    private val nonEmpty = blocks.filter { it.first.isNotEmpty() }
    private val firstIds = LongArray(nonEmpty.size) { nonEmpty[it].first[0] }
    val size: Long = nonEmpty.sumOf { it.first.size.toLong() }

    operator fun get(id: Long): T? {
        var bi = firstIds.binarySearch(id)
        if (bi < 0) bi = -bi - 2
        if (bi < 0) return null
        val (ids, values) = nonEmpty[bi]
        val i = ids.binarySearch(id)
        return if (i >= 0) values[i] else null
    }
}

fun <T> parallelMap(from: Int, until: Int, f: (Int) -> T): List<T> =
    IntStream.range(from, until).parallel().mapToObj { f(it) }.toList()

/** [f] of 0 until [size] on all threads: a free thread takes the lowest index not yet taken for which
 *  [ready] holds, and waits while none does. [ready] is asked under a lock that is taken after each [f]
 *  returns, so it may read what an earlier [f] wrote; some index must always be ready or running, or a
 *  thread waits for ever. [parallelMap] splits its range between threads, so an index late in it may
 *  start first. */
fun <T> parallelWhenReady(size: Int, ready: (Int) -> Boolean, f: (Int) -> T): List<T> = ReadyPool.run(size, ready, f)

/** The threads behind [parallelWhenReady], shared by every caller: several cities' area runs may be
 *  under way at once (AreaPass, `-Dopenquests.areaCities`), and a thread free of one city's runs takes
 *  another's instead of waiting. Jobs are served in the order they came. */
private object ReadyPool {
    private class Job(val size: Int, val ready: (Int) -> Boolean, val f: (Int) -> Any?) {
        val taken = BooleanArray(size)
        var left = size
        var running = 0
        var failure: Throwable? = null
        val out = arrayOfNulls<Any?>(size)
        val over get() = running == 0 && (left == 0 || failure != null)
    }

    private val lock = Object()
    private val jobs = ArrayList<Job>()
    private var started = false

    @Suppress("UNCHECKED_CAST")
    fun <T> run(size: Int, ready: (Int) -> Boolean, f: (Int) -> T): List<T> {
        if (size == 0) return emptyList()
        val job = Job(size, ready, f)
        synchronized(lock) {
            if (!started) {
                started = true
                repeat(java.util.concurrent.ForkJoinPool.getCommonPoolParallelism() + 1) { i ->
                    Thread({ work() }, "ready-$i").apply { isDaemon = true }.start()
                }
            }
            jobs += job
            lock.notifyAll()
            while (!job.over) lock.wait()
            jobs -= job
        }
        job.failure?.let { throw it }
        return List(size) { job.out[it] as T }
    }

    private fun work() {
        while (true) {
            var job: Job? = null
            var k = -1
            synchronized(lock) {
                while (true) {
                    for (j in jobs) {
                        if (j.left == 0 || j.failure != null) continue
                        k = (0 until j.size).firstOrNull { !j.taken[it] && j.ready(it) } ?: -1
                        if (k >= 0) { job = j; j.taken[k] = true; j.left--; j.running++; break }
                    }
                    if (job != null) break
                    lock.wait()
                }
            }
            val j = job!!
            var result: Any? = null
            var failure: Throwable? = null
            try { result = j.f(k) } catch (t: Throwable) { failure = t }
            synchronized(lock) {
                j.out[k] = result
                if (failure != null && j.failure == null) j.failure = failure
                j.running--
                lock.notifyAll()
            }
        }
    }
}

/** First blob index whose kind is >= [kind]; kinds are monotonic in a Type_then_ID sorted file. */
fun lowerBound(blobs: List<ByteArray>, kind: BlockKind): Int {
    var lo = 0; var hi = blobs.size
    while (lo < hi) {
        val mid = (lo + hi) ushr 1
        if (decodeBlock(blobs[mid]).kind() < kind) lo = mid + 1 else hi = mid
    }
    return lo
}

/** Log lines of the current thread held back by [logTogether] */
private val heldLog = ThreadLocal<StringBuilder?>()

fun log(msg: String) {
    val held = heldLog.get()
    if (held != null) held.append(msg).append('\n') else System.err.println(msg)
}

/** [f] with this thread's log lines written in one piece at its end, so that the lines of things done
 *  at once (cities' area runs) do not mix. */
fun <T> logTogether(f: () -> T): T {
    val held = StringBuilder()
    heldLog.set(held)
    try { return f() } finally {
        heldLog.set(null)
        if (held.isNotEmpty()) synchronized(System.err) { System.err.print(held); System.err.flush() }
    }
}
