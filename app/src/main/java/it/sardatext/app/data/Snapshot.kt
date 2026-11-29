package it.sardatext.app.data

/**
 * Modello immutabile dello `snapshot.json` pubblicato dalla pipeline.
 *
 * I nomi dei campi ricalcano il contratto in `docs/data-contract.md`; il parser
 * (`SnapshotParser`) è l'unico punto in cui il JSON viene interpretato.
 */
data class Snapshot(
    val schemaVersion: Int,
    val generatedAt: String,
    val season: String,
    val stale: Boolean,
    val competitions: List<Competition>,
    val sardinia: Sardinia,
) {
    fun competition(id: String): Competition? =
        competitions.firstOrNull { it.id == id }
}

data class Competition(
    val id: String,
    val name: String,
    val shortName: String,
    val pages: Map<String, Int>,
    val status: String,
    val source: String,
    val updatedAt: String,
    val standings: List<Standing>,
    val lastRound: Round?,
    val nextRound: Round?,
    val note: String?,
)

data class Standing(
    val rank: Int,
    val team: String,
    val shortName: String,
    val played: Int,
    val won: Int,
    val drawn: Int,
    val lost: Int,
    val goalsFor: Int,
    val goalsAgainst: Int,
    val goalDifference: Int,
    val points: Int,
    val sardinian: Boolean,
)

data class Round(
    val number: Int,
    val matches: List<Match>,
)

data class Match(
    val home: String,
    val away: String,
    val homeShort: String,
    val awayShort: String,
    val homeGoals: Int?,
    val awayGoals: Int?,
    val status: String,
    val date: String?,
    val kickoff: String?,
)

data class Sardinia(
    val teams: List<SardiniaTeam>,
)

data class SardiniaTeam(
    val competitionId: String,
    val team: String,
    val shortName: String,
    val rank: Int,
    val points: Int,
    val played: Int,
    val lastMatch: SardiniaLastMatch?,
    val next: SardiniaNextMatch?,
)

data class SardiniaLastMatch(
    val round: Int,
    val home: String,
    val away: String,
    val homeShort: String,
    val awayShort: String,
    val homeGoals: Int,
    val awayGoals: Int,
    val venue: String,
    val opponent: String,
    val opponentShort: String,
    val score: String,
    val outcome: String,
    val text: String,
    val date: String?,
    val kickoff: String?,
)

data class SardiniaNextMatch(
    val round: Int,
    val team: String,
    val teamShort: String,
    val opponent: String,
    val opponentShort: String,
    val venue: String,
    val text: String,
    val date: String?,
    val kickoff: String?,
)
