package it.sardatext.app.data

import org.json.JSONArray
import org.json.JSONObject

class SnapshotFormatException(
    message: String,
    cause: Throwable? = null,
) : Exception(message, cause)

/**
 * Parser unico dello snapshot. Usa `org.json`, incluso in Android, per non
 * aggiungere dipendenze e mantenere l'APK piccolo.
 *
 * Il parser è volutamente rigoroso: uno snapshot malformato viene rifiutato e
 * l'app continua a usare la cache precedente.
 */
object SnapshotParser {
    const val SUPPORTED_SCHEMA_VERSION = 1

    fun parse(raw: String): Snapshot {
        try {
            val root = JSONObject(raw)
            val version = root.optInt("schemaVersion", -1)
            if (version != SUPPORTED_SCHEMA_VERSION) {
                throw SnapshotFormatException(
                    "Versione snapshot non supportata: $version",
                )
            }

            val competitionsJson = root.getJSONArray("competitions")
            val competitions = competitionsJson.mapObjects { it.toCompetition() }
            if (competitions.isEmpty()) {
                throw SnapshotFormatException("Nessuna competizione nello snapshot")
            }

            val sardiniaJson = root.optJSONObject("sardinia")
            val teamsJson = sardiniaJson?.optJSONArray("teams") ?: JSONArray()
            val sardinia = Sardinia(teamsJson.mapObjects { it.toSardiniaTeam() })

            return Snapshot(
                schemaVersion = version,
                generatedAt = root.getString("generatedAt"),
                season = root.getString("season"),
                stale = root.optBoolean("stale", false),
                competitions = competitions,
                sardinia = sardinia,
            )
        } catch (error: SnapshotFormatException) {
            throw error
        } catch (error: Exception) {
            throw SnapshotFormatException(
                "Snapshot non valido: ${error.message ?: error.javaClass.simpleName}",
                error,
            )
        }
    }

    private fun JSONObject.toCompetition(): Competition = Competition(
        id = getString("id"),
        name = getString("name"),
        shortName = getString("shortName"),
        pages = optJSONObject("pages")?.toStringIntMap() ?: emptyMap(),
        status = optString("status", "stale"),
        source = optString("source", "unknown"),
        updatedAt = optString("updatedAt", ""),
        standings = getJSONArray("standings").mapObjects { it.toStanding() },
        lastRound = optJSONObject("lastRound")?.toRound(),
        nextRound = optJSONObject("nextRound")?.toRound(),
        note = stringOrNull("note"),
    )

    private fun JSONObject.toStringIntMap(): Map<String, Int> {
        val result = linkedMapOf<String, Int>()
        val keys = keys()
        while (keys.hasNext()) {
            val key = keys.next()
            result[key] = getInt(key)
        }
        return result
    }

    private fun JSONObject.toStanding(): Standing = Standing(
        rank = getInt("rank"),
        team = getString("team"),
        shortName = getString("shortName"),
        played = getInt("played"),
        won = getInt("won"),
        drawn = getInt("drawn"),
        lost = getInt("lost"),
        goalsFor = getInt("goalsFor"),
        goalsAgainst = getInt("goalsAgainst"),
        goalDifference = getInt("goalDifference"),
        points = getInt("points"),
        sardinian = optBoolean("sardinian", false),
    )

    private fun JSONObject.toRound(): Round = Round(
        number = getInt("number"),
        matches = getJSONArray("matches").mapObjects { it.toMatch() },
    )

    private fun JSONObject.toMatch(): Match = Match(
        home = getString("home"),
        away = getString("away"),
        homeShort = getString("homeShort"),
        awayShort = getString("awayShort"),
        homeGoals = intOrNull("homeGoals"),
        awayGoals = intOrNull("awayGoals"),
        status = getString("status"),
        date = stringOrNull("date"),
        kickoff = stringOrNull("kickoff"),
    )

    private fun JSONObject.toSardiniaTeam(): SardiniaTeam = SardiniaTeam(
        competitionId = getString("competitionId"),
        team = getString("team"),
        shortName = getString("shortName"),
        rank = getInt("rank"),
        points = getInt("points"),
        played = getInt("played"),
        lastMatch = optJSONObject("lastMatch")?.toLastMatch(),
        next = optJSONObject("next")?.toNextMatch(),
    )

    private fun JSONObject.toLastMatch(): SardiniaLastMatch = SardiniaLastMatch(
        round = getInt("round"),
        home = getString("home"),
        away = getString("away"),
        homeShort = getString("homeShort"),
        awayShort = getString("awayShort"),
        homeGoals = getInt("homeGoals"),
        awayGoals = getInt("awayGoals"),
        venue = getString("venue"),
        opponent = getString("opponent"),
        opponentShort = getString("opponentShort"),
        score = getString("score"),
        outcome = getString("outcome"),
        text = getString("text"),
        date = stringOrNull("date"),
        kickoff = stringOrNull("kickoff"),
    )

    private fun JSONObject.toNextMatch(): SardiniaNextMatch = SardiniaNextMatch(
        round = getInt("round"),
        team = getString("team"),
        teamShort = getString("teamShort"),
        opponent = getString("opponent"),
        opponentShort = getString("opponentShort"),
        venue = getString("venue"),
        text = getString("text"),
        date = stringOrNull("date"),
        kickoff = stringOrNull("kickoff"),
    )

    private fun JSONObject.stringOrNull(key: String): String? {
        if (!has(key) || isNull(key)) return null
        return optString(key)
    }

    private fun JSONObject.intOrNull(key: String): Int? {
        if (!has(key) || isNull(key)) return null
        return getInt(key)
    }

    private inline fun <T> JSONArray.mapObjects(
        transform: (JSONObject) -> T,
    ): List<T> = (0 until length()).map { index ->
        transform(getJSONObject(index))
    }
}
