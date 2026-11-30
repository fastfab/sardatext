package it.sardatext.app.ui

import androidx.compose.ui.graphics.Color
import it.sardatext.app.data.Competition
import it.sardatext.app.data.Match
import it.sardatext.app.data.SardiniaTeam
import it.sardatext.app.data.Snapshot
import it.sardatext.app.data.Standing
import java.time.LocalDateTime

val PAGE_SEQUENCE = listOf(100, 202, 203, 204, 209, 210, 211, 215, 250, 257, 888)

fun subpageCount(page: Int): Int = when (page) {
    215, 250, 257 -> 2
    else -> 1
}

fun pageTitle(page: Int, subpage: Int): String = when (page) {
    100 -> "SARDATEXT"
    202 -> "SERIE A - RISULTATI"
    203 -> "SERIE A - CLASSIFICA"
    204 -> "SERIE A - PROSSIMO"
    209 -> "SERIE B - RISULTATI"
    210 -> "SERIE B - CLASSIFICA"
    211 -> "SERIE B - PROSSIMO"
    215 -> if (subpage == 1) "SERIE C/B - RISULTATI" else "SERIE C/B - CLASSIFICA"
    250 -> if (subpage == 1) "SARDEGNA - ULTIMI" else "SARDEGNA - PROSSIMI"
    257 -> if (subpage == 1) "SERIE D/G - RISULTATI" else "SERIE D/G - CLASSIFICA"
    888 -> "FONTI E INFORMAZIONI"
    else -> "PAGINA NON DISPONIBILE"
}

fun buildTeletextPage(
    state: SnapshotUiState,
    pageNumber: Int,
    subpage: Int,
    now: LocalDateTime,
): TeletextPage {
    val snapshot = state.snapshot
    val fromCache = (state as? SnapshotUiState.Ready)?.fromCache == true
    val stale = snapshot == null || snapshot.stale || fromCache
    val count = subpageCount(pageNumber)
    val currentSubpage = subpage.coerceIn(1, count)
    val title = pageTitle(pageNumber, currentSubpage)
    val header = headerLine(
        number = pageNumber,
        subpage = currentSubpage,
        subpageCount = count,
        title = title,
        now = now,
        stale = stale,
    )
    val footer = footerLine(pageNumber, currentSubpage, count)

    val body = when (pageNumber) {
        100 -> page100(state)
        202 -> competitionResults(snapshot, "serie-a", 203, 204)
        203 -> competitionStandings(snapshot, "serie-a")
        204 -> competitionFixtures(snapshot, "serie-a", 203)
        209 -> competitionResults(snapshot, "serie-b", 210, 211)
        210 -> competitionStandings(snapshot, "serie-b")
        211 -> competitionFixtures(snapshot, "serie-b", 210)
        215 -> if (currentSubpage == 1) {
            competitionResults(snapshot, "serie-c-b", null, null)
        } else {
            competitionStandings(snapshot, "serie-c-b")
        }
        250 -> page250(snapshot, currentSubpage)
        257 -> if (currentSubpage == 1) {
            competitionResults(snapshot, "serie-d-g", null, null)
        } else {
            competitionStandings(snapshot, "serie-d-g")
        }
        888 -> page888(snapshot, stale)
        else -> unavailable("PAGINA NON DISPONIBILE")
    }

    return TeletextPage(
        number = pageNumber,
        subpage = currentSubpage,
        subpageCount = count,
        title = title,
        lines = listOf(header) + fitBody(body) + footer,
    )
}

private fun fitBody(lines: List<TeletextLine>): List<TeletextLine> {
    val result = mutableListOf<TeletextLine>()
    var rows = 0
    for (line in lines) {
        val height = if (line.doubleHeight) 2 else 1
        if (rows + height > BODY_ROWS) break
        result += line
        rows += height
    }
    while (rows < BODY_ROWS) {
        result += ttBlank()
        rows += 1
    }
    return result
}

private fun headerLine(
    number: Int,
    subpage: Int,
    subpageCount: Int,
    title: String,
    now: LocalDateTime,
    stale: Boolean,
): TeletextLine {
    val label = buildString {
        append("P")
        append(number.toString().padStart(3, '0'))
        if (subpageCount > 1) append("/").append(subpage)
    }
    val stamp = formatClock(now)
    val titleWidth = (COLUMNS - label.length - 1 - stamp.length).coerceAtLeast(0)
    val titleText = title.take(titleWidth)
    val gap = (COLUMNS - label.length - 1 - titleText.length - stamp.length)
        .coerceAtLeast(0)
    return ttLine(
        TeletextSpan(
            text = "$label ",
            color = TtColor.White,
            background = TtColor.Blue,
            action = TeletextAction.Keypad,
        ),
        TeletextSpan(
            text = titleText,
            color = TtColor.Yellow,
            background = TtColor.Blue,
        ),
        TeletextSpan(
            text = " ".repeat(gap),
            color = TtColor.White,
            background = TtColor.Blue,
        ),
        TeletextSpan(
            text = stamp,
            color = if (stale) TtColor.Yellow else TtColor.Green,
            background = TtColor.Blue,
            action = TeletextAction.Refresh,
        ),
    )
}

private fun footerLine(
    number: Int,
    subpage: Int,
    subpageCount: Int,
): TeletextLine {
    val index = PAGE_SEQUENCE.indexOf(number).coerceAtLeast(0)
    val previous = PAGE_SEQUENCE[(index - 1 + PAGE_SEQUENCE.size) % PAGE_SEQUENCE.size]
    val following = PAGE_SEQUENCE[(index + 1) % PAGE_SEQUENCE.size]
    val left = "<$previous"
    val right = "$following>"
    val middle = if (subpageCount > 1) {
        "  $subpage/$subpageCount SU/GIU"
    } else {
        "  100 INDICE"
    }
    val keypad = "123"
    val gap = (
        COLUMNS - left.length - 2 - right.length - middle.length - keypad.length
        ).coerceAtLeast(1)
    return ttLine(
        TeletextSpan(left, TtColor.Green, TtColor.Blue, TeletextAction.Page(previous)),
        TeletextSpan("  ", TtColor.White, TtColor.Blue),
        TeletextSpan(right, TtColor.Green, TtColor.Blue, TeletextAction.Page(following)),
        TeletextSpan(
            text = middle,
            color = TtColor.Cyan,
            background = TtColor.Blue,
            action = if (subpageCount > 1) {
                TeletextAction.Subpage(1)
            } else {
                TeletextAction.Page(100)
            },
        ),
        TeletextSpan(" ".repeat(gap), TtColor.White, TtColor.Blue),
        TeletextSpan(keypad, TtColor.Yellow, TtColor.Blue, TeletextAction.Keypad),
    )
}

private fun separator(): TeletextLine =
    ttText("-".repeat(COLUMNS), TtColor.Blue)

private data class MenuEntry(
    val page: Int,
    val competition: String,
    val label: String,
)

private val MENU = listOf(
    MenuEntry(202, "SERIE A", "RISULTATI"),
    MenuEntry(203, "SERIE A", "CLASSIFICA"),
    MenuEntry(204, "SERIE A", "PROSSIMO TURNO"),
    MenuEntry(209, "SERIE B", "RISULTATI"),
    MenuEntry(210, "SERIE B", "CLASSIFICA"),
    MenuEntry(211, "SERIE B", "PROSSIMO TURNO"),
    MenuEntry(215, "SERIE C/B", "RISULTATI/CLASSIFICA"),
    MenuEntry(250, "SARDEGNA", "SQUADRE SARDE"),
    MenuEntry(257, "SERIE D/G", "RISULTATI/CLASSIFICA"),
    MenuEntry(888, "FONTI", "FONTI E CREDITI"),
)

private fun menuLine(page: Int, competition: String, label: String): TeletextLine {
    val pageText = page.toString()
    val maxLabel = COLUMNS - (1 + 3 + 2 + 11 + 1)
    return ttLine(
        TeletextSpan(" ", TtColor.White),
        TeletextSpan(
            text = pageText,
            color = TtColor.Green,
            action = TeletextAction.Page(page),
        ),
        TeletextSpan("  ", TtColor.White),
        TeletextSpan(competition.take(11).padEnd(11), TtColor.White),
        TeletextSpan(" ", TtColor.White),
        TeletextSpan(
            text = label.take(maxLabel),
            color = TtColor.Cyan,
            action = TeletextAction.Page(page),
        ),
    )
}

private fun page100(state: SnapshotUiState): List<TeletextLine> {
    val lines = mutableListOf<TeletextLine>()
    lines += ttBlank()
    lines += TeletextLine(
        spans = listOf(TeletextSpan(center("SARDATEXT"), TtColor.Cyan)),
        doubleHeight = true,
    )
    lines += ttText(center("IL CALCIO SARDO PAGINA PER PAGINA"), TtColor.Yellow)
    lines += separator()
    for (entry in MENU) {
        lines += menuLine(entry.page, entry.competition, entry.label)
    }
    lines += ttBlank()
    lines += separator()

    when (state) {
        SnapshotUiState.Loading -> {
            lines += ttText("AGGIORNAMENTO IN CORSO...", TtColor.Yellow)
            lines += ttText("ATTENDERE PREGO", TtColor.White)
            lines += ttBlank()
            lines += ttText("SCORRI O DIGITA LA PAGINA", TtColor.White)
            lines += ttLine(
                TeletextSpan(
                    text = "TOCCA 123 PER LA TASTIERA",
                    color = TtColor.Green,
                    action = TeletextAction.Keypad,
                ),
            )
            lines += ttBlank()
        }

        is SnapshotUiState.Failed -> {
            lines += ttText("DATI NON DISPONIBILI", TtColor.Red)
            val errorLines = wrap(state.message, COLUMNS, 2).take(2)
            if (errorLines.isEmpty()) {
                lines += ttBlank()
                lines += ttBlank()
            } else {
                for (errorLine in errorLines) {
                    lines += ttText(errorLine, TtColor.Yellow)
                }
                repeat(2 - errorLines.size) { lines += ttBlank() }
            }
            lines += ttText("CONTROLLA LA CONNESSIONE", TtColor.Yellow)
            lines += ttLine(
                TeletextSpan(
                    text = "TOCCA QUI PER RIPROVARE".padEnd(COLUMNS),
                    color = TtColor.Green,
                    action = TeletextAction.Refresh,
                ),
            )
            lines += ttBlank()
        }

        is SnapshotUiState.Ready -> {
            val snapshot = state.snapshot
            val cacheMarker = snapshot.stale || state.fromCache
            lines += ttLine(
                TeletextSpan("AGG. ", TtColor.White),
                TeletextSpan(
                    text = formatStamp(snapshot.generatedAt),
                    color = if (cacheMarker) TtColor.Yellow else TtColor.Green,
                ),
                TeletextSpan(if (cacheMarker) " *" else "", TtColor.Yellow),
            )
            val detail = when {
                state.refreshing -> "AGGIORNAMENTO IN CORSO..."
                state.fromCache && state.error != null -> "DATI IN CACHE - OFFLINE"
                state.fromCache -> "DATI IN CACHE"
                snapshot.stale -> "ALCUNE FONTI NON AGGIORNATE"
                else -> "${snapshot.competitions.size} CAMPIONATI - " +
                    "${snapshot.sardinia.teams.size} SQUADRE SARDE"
            }
            lines += ttText(
                text = detail,
                color = if (cacheMarker) TtColor.Yellow else TtColor.White,
            )
            lines += ttBlank()
            lines += ttText("SCORRI O DIGITA LA PAGINA", TtColor.White)
            lines += ttLine(
                TeletextSpan(
                    text = "TOCCA 123 PER LA TASTIERA",
                    color = TtColor.Green,
                    action = TeletextAction.Keypad,
                ),
            )
            lines += ttBlank()
        }
    }
    return lines
}

private fun competitionResults(
    snapshot: Snapshot?,
    competitionId: String,
    standingsPage: Int?,
    nextPage: Int?,
): List<TeletextLine> {
    val competition = snapshot?.competition(competitionId)
        ?: return unavailable("COMPETIZIONE NON DISPONIBILE")
    val round = competition.lastRound
        ?: return unavailable("NESSUNA GIORNATA DISPONIBILE")

    val lines = mutableListOf<TeletextLine>()
    lines += roundLine(round.number, competition)
    lines += separator()
    val matches = round.matches.take(10)
    for (match in matches) {
        lines += resultLine(match)
    }
    repeat(10 - matches.size) { lines += ttBlank() }
    lines += ttBlank()

    val notes = buildList {
        val scheduled = round.matches.count { it.status != "finished" }
        if (scheduled > 0) {
            add("TURNO IN CORSO: $scheduled PARTITE DA GIOCARE")
        }
        competition.note?.let { add(it) }
    }
    val noteLines = notes.flatMap { wrap(it, COLUMNS, 2) }.take(2)
    lines += noteLines.getOrNull(0)?.let { ttText(it, TtColor.Yellow) } ?: ttBlank()
    lines += noteLines.getOrNull(1)?.let { ttText(it, TtColor.Yellow) } ?: ttBlank()
    lines += ttBlank()

    if (standingsPage != null) {
        lines += ttLine(
            TeletextSpan("CLASSIFICA: ", TtColor.White),
            TeletextSpan(
                text = standingsPage.toString(),
                color = TtColor.Green,
                action = TeletextAction.Page(standingsPage),
            ),
        )
    } else {
        lines += ttLine(
            TeletextSpan(
                text = "SOTTOPAGINA 2: CLASSIFICA",
                color = TtColor.Green,
                action = TeletextAction.Subpage(1),
            ),
        )
    }

    if (nextPage != null) {
        lines += ttLine(
            TeletextSpan("PROSSIMO TURNO: ", TtColor.White),
            TeletextSpan(
                text = nextPage.toString(),
                color = TtColor.Green,
                action = TeletextAction.Page(nextPage),
            ),
        )
    } else {
        lines += ttLine(
            TeletextSpan(
                text = "SCORRI SU/GIU PER LA CLASSIFICA",
                color = TtColor.Cyan,
                action = TeletextAction.Subpage(1),
            ),
        )
    }
    return lines
}

private fun competitionFixtures(
    snapshot: Snapshot?,
    competitionId: String,
    standingsPage: Int,
): List<TeletextLine> {
    val competition = snapshot?.competition(competitionId)
        ?: return unavailable("COMPETIZIONE NON DISPONIBILE")
    val round = competition.nextRound
        ?: return unavailable("NESSUNA PARTITA PROGRAMMATA")

    val lines = mutableListOf<TeletextLine>()
    lines += roundLine(round.number, competition)
    lines += separator()
    val matches = round.matches.filter { it.status != "finished" }.take(10)
    for (match in matches) {
        lines += fixtureLine(match)
    }
    repeat(10 - matches.size) { lines += ttBlank() }
    lines += ttBlank()

    val noteLines = competition.note
        ?.let { wrap(it, COLUMNS, 2) }
        ?: emptyList()
    lines += noteLines.getOrNull(0)?.let { ttText(it, TtColor.Yellow) } ?: ttBlank()
    lines += noteLines.getOrNull(1)?.let { ttText(it, TtColor.Yellow) } ?: ttBlank()
    lines += ttBlank()
    lines += ttLine(
        TeletextSpan("CLASSIFICA: ", TtColor.White),
        TeletextSpan(
            text = standingsPage.toString(),
            color = TtColor.Green,
            action = TeletextAction.Page(standingsPage),
        ),
    )
    return lines
}

private fun competitionStandings(
    snapshot: Snapshot?,
    competitionId: String,
): List<TeletextLine> {
    val competition = snapshot?.competition(competitionId)
        ?: return unavailable("COMPETIZIONE NON DISPONIBILE")

    val lines = mutableListOf<TeletextLine>()
    lines += standingsHeaderLine(competition)
    lines += separator()
    lines += standingsColumns()
    for (standing in competition.standings.take(20)) {
        lines += standingLine(standing)
    }
    return lines
}

private fun roundLine(number: Int, competition: Competition): TeletextLine {
    val left = "${ordinal(number)} GIORNATA"
    val right = "AGG. ${formatStamp(competition.updatedAt)}"
    val gap = (COLUMNS - left.length - right.length).coerceAtLeast(1)
    return ttLine(
        TeletextSpan(left, TtColor.Yellow),
        TeletextSpan(" ".repeat(gap), TtColor.White),
        TeletextSpan(
            text = right,
            color = if (competition.status == "ok") TtColor.Green else TtColor.Yellow,
        ),
    )
}

private fun standingsHeaderLine(competition: Competition): TeletextLine {
    val left = "CLASSIFICA"
    val right = "AGG. ${formatStamp(competition.updatedAt)}"
    val gap = (COLUMNS - left.length - right.length).coerceAtLeast(1)
    return ttLine(
        TeletextSpan(left, TtColor.Yellow),
        TeletextSpan(" ".repeat(gap), TtColor.White),
        TeletextSpan(
            text = right,
            color = if (competition.status == "ok") TtColor.Green else TtColor.Yellow,
        ),
    )
}

private fun resultLine(match: Match): TeletextLine {
    val home = match.homeShort.take(12).padEnd(12)
    val away = match.awayShort.take(12)
    val score: String
    val color: Color
    when (match.status) {
        "finished" -> {
            score = "${match.homeGoals ?: 0}-${match.awayGoals ?: 0}"
            color = TtColor.Yellow
        }
        "postponed" -> {
            score = "RINV"
            color = TtColor.Red
        }
        else -> {
            score = "-"
            color = TtColor.Cyan
        }
    }
    return ttLine(
        TeletextSpan("  ", TtColor.White),
        TeletextSpan(home, TtColor.White),
        TeletextSpan(score.padStart(5), color),
        TeletextSpan(" ", TtColor.White),
        TeletextSpan(away, TtColor.White),
    )
}

private fun fixtureLine(match: Match): TeletextLine {
    val date = formatShortDate(match.date)
    val time = formatKickoffTime(match.kickoff)
    val home = match.homeShort.take(12)
    val away = match.awayShort.take(12)
    return ttLine(
        TeletextSpan(
            text = "$date $time ",
            color = if (match.status == "postponed") TtColor.Red else TtColor.Green,
        ),
        TeletextSpan(home, TtColor.White),
        TeletextSpan("-", TtColor.Blue),
        TeletextSpan(away, TtColor.White),
    )
}

private fun standingsColumns(): TeletextLine {
    val text = buildString {
        append(" ")
        append("#".padStart(2))
        append(" ")
        append("SQUADRA".padEnd(13))
        append("PT".padStart(3))
        append(" ")
        append("G".padStart(2))
        append(" ")
        append("V".padStart(2))
        append(" ")
        append("N".padStart(2))
        append(" ")
        append("P".padStart(2))
        append(" ")
        append("GF".padStart(3))
        append(" ")
        append("GS".padStart(3))
    }
    return ttText(text, TtColor.Cyan)
}

private fun standingLine(standing: Standing): TeletextLine {
    val rank = standing.rank.toString().padStart(2)
    val name = standing.shortName.take(13).padEnd(13)
    val stats = buildString {
        append(standing.played.toString().padStart(2))
        append(" ")
        append(standing.won.toString().padStart(2))
        append(" ")
        append(standing.drawn.toString().padStart(2))
        append(" ")
        append(standing.lost.toString().padStart(2))
        append(" ")
        append(standing.goalsFor.toString().padStart(3))
        append(" ")
        append(standing.goalsAgainst.toString().padStart(3))
    }
    return ttLine(
        TeletextSpan(" ", TtColor.White),
        TeletextSpan(rank, TtColor.Cyan),
        TeletextSpan(" ", TtColor.White),
        TeletextSpan(
            text = name,
            color = if (standing.sardinian) TtColor.Yellow else TtColor.White,
        ),
        TeletextSpan(standing.points.toString().padStart(3), TtColor.Yellow),
        TeletextSpan(" ", TtColor.White),
        TeletextSpan(stats, TtColor.White),
    )
}

private fun page250(snapshot: Snapshot?, subpage: Int): List<TeletextLine> {
    val teams = snapshot?.sardinia?.teams ?: emptyList()
    if (teams.isEmpty()) return unavailable("SQUADRE SARDE NON DISPONIBILI")

    val lines = mutableListOf<TeletextLine>()
    val title = if (subpage == 1) "ULTIMI RISULTATI" else "PROSSIMO TURNO"
    val count = "${teams.size} SQUADRE"
    lines += ttLine(
        TeletextSpan(title, TtColor.Yellow),
        TeletextSpan(" ".repeat((COLUMNS - title.length - count.length).coerceAtLeast(1)), TtColor.White),
        TeletextSpan(count, TtColor.Green),
    )
    lines += separator()
    for (team in teams) {
        lines += sardiniaTeamLine(team)
        lines += if (subpage == 1) sardiniaLastLine(team) else sardiniaNextLine(team)
    }
    lines += ttBlank()
    lines += ttText(
        text = if (subpage == 1) {
            "V VITTORIA  N PAREGGIO  P SCONFITTA"
        } else {
            "DATE E ORARI ITALIANI"
        },
        color = TtColor.Cyan,
    )
    lines += ttBlank()
    lines += ttText(
        text = "SCORRI SU/GIU PER L'ALTRA SOTTOPAGINA",
        color = TtColor.Green,
    )
    lines += ttBlank()
    lines += ttBlank()
    lines += ttBlank()
    return lines
}

private fun sardiniaTeamLine(team: SardiniaTeam): TeletextLine {
    val competition = when (team.competitionId) {
        "serie-a" -> "SERIE A"
        "serie-b" -> "SERIE B"
        "serie-c-b" -> "SERIE C"
        "serie-d-g" -> "SERIE D"
        else -> "?"
    }
    return ttLine(
        TeletextSpan("${team.rank.toString().padStart(2)} ", TtColor.Cyan),
        TeletextSpan(team.shortName.take(12).padEnd(12), TtColor.Yellow),
        TeletextSpan(" ", TtColor.White),
        TeletextSpan(competition.padEnd(7), TtColor.Green),
        TeletextSpan(" ", TtColor.White),
        TeletextSpan("${team.points.toString().padStart(2)} PT", TtColor.White),
    )
}

private fun sardiniaLastLine(team: SardiniaTeam): TeletextLine {
    val match = team.lastMatch
        ?: return ttText("   - ULTIMO RISULTATO N.D.", TtColor.Yellow)
    val outcomeColor = when (match.outcome) {
        "V" -> TtColor.Green
        "N" -> TtColor.Yellow
        else -> TtColor.Red
    }
    return ttLine(
        TeletextSpan("   ", TtColor.White),
        TeletextSpan(match.outcome, outcomeColor),
        TeletextSpan(" ", TtColor.White),
        TeletextSpan(match.text.take(24).padEnd(24), TtColor.White),
        TeletextSpan(" ", TtColor.White),
        TeletextSpan(formatShortDate(match.date), TtColor.Cyan),
    )
}

private fun sardiniaNextLine(team: SardiniaTeam): TeletextLine {
    val match = team.next
        ?: return ttText("   - PROSSIMA PARTITA N.D.", TtColor.Yellow)
    val whenText = buildString {
        append(formatShortDate(match.date))
        if (match.kickoff != null) {
            append(" ")
            append(formatKickoffTime(match.kickoff))
        }
    }
    return ttLine(
        TeletextSpan("   ", TtColor.White),
        TeletextSpan(">", TtColor.Green),
        TeletextSpan(" ", TtColor.White),
        TeletextSpan(match.text.take(22).padEnd(22), TtColor.White),
        TeletextSpan(" ", TtColor.White),
        TeletextSpan(whenText, TtColor.Cyan),
    )
}

private fun page888(snapshot: Snapshot?, stale: Boolean): List<TeletextLine> {
    val season = snapshot?.season ?: "2026/27"
    val generated = snapshot?.let { formatStamp(it.generatedAt) } ?: "--/-- --:--"
    return listOf(
        ttText("FONTI E INFORMAZIONI", TtColor.Yellow),
        separator(),
        ttText("FONTI DATI", TtColor.Cyan),
        ttText("WIKIPEDIA - CC BY-SA", TtColor.White),
        ttText("DIARIO SPORTIVO SARDEGNA", TtColor.White),
        ttText("USO PERSONALE", TtColor.Yellow),
        ttBlank(),
        ttText("AGGIORNAMENTO", TtColor.Cyan),
        ttText("SNAPSHOT $generated", TtColor.White),
        ttText("STAGIONE $season", TtColor.White),
        ttText("OGNI 15 MINUTI", TtColor.White),
        ttBlank(),
        ttText("CREDITI", TtColor.Cyan),
        ttText("FONT BEDSTEAD - CC0", TtColor.White),
        ttText("PROGETTO PERSONALE", TtColor.White),
        ttText("NON AFFILIATO A LEGA/FICG", TtColor.White),
        ttBlank(),
        ttText("CODICE E DATI", TtColor.Cyan),
        ttText("GITHUB.COM/FASTFAB/SARDATEXT", TtColor.White),
        ttBlank(),
        ttText(
            text = if (stale) "STATO: DATI IN CACHE" else "STATO: AGGIORNATO",
            color = if (stale) TtColor.Yellow else TtColor.Green,
        ),
        ttText("DATI NON UFFICIALI", TtColor.Yellow),
        ttText("VERIFICARE SEMPRE LE FONTI", TtColor.White),
    )
}

private fun unavailable(message: String): List<TeletextLine> = listOf(
    ttBlank(),
    ttText(center(message), TtColor.Red),
    ttBlank(),
    ttText(center("PREMI 100 PER L'INDICE"), TtColor.Yellow),
)
