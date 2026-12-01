package it.sardatext.app.ui

import it.sardatext.app.data.Competition
import it.sardatext.app.data.Match
import it.sardatext.app.data.Round
import it.sardatext.app.data.Sardinia
import it.sardatext.app.data.SardiniaLastMatch
import it.sardatext.app.data.SardiniaNextMatch
import it.sardatext.app.data.SardiniaTeam
import it.sardatext.app.data.Snapshot
import it.sardatext.app.data.Standing
import org.junit.Assert.assertEquals
import org.junit.Assert.assertNotNull
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test
import java.time.LocalDateTime

class TeletextPagesTest {
    private val now = LocalDateTime.of(2026, 11, 29, 16, 0)
    private val snapshot = testSnapshot()
    private val ready = SnapshotUiState.Ready(
        snapshot = snapshot,
        fromCache = false,
        refreshing = false,
        error = null,
    )

    @Test
    fun everyPageAndSubpageFitsTheGrid() {
        for (page in PAGE_SEQUENCE) {
            for (subpage in 1..subpageCount(page)) {
                val model = buildTeletextPage(ready, page, subpage, now)

                assertEquals(page, model.number)
                assertEquals(subpage, model.subpage)
                assertEquals(subpageCount(page), model.subpageCount)

                var rows = 0
                for (line in model.lines) {
                    assertTrue(
                        "pagina $page/$subpage: ${line.columns} colonne in " +
                            line.spans.joinToString("|") { it.text },
                        line.columns <= COLUMNS,
                    )
                    rows += if (line.doubleHeight) 2 else 1
                }
                assertEquals("pagina $page/$subpage: righe", ROWS, rows)
            }
        }
    }

    @Test
    fun indexAndFasttextExposeNavigationActions() {
        val page = buildTeletextPage(ready, 100, 1, now)

        assertEquals(TeletextAction.Keypad, page.spanAt(0, 0)?.action)

        val menu = page.lines
            .flatMap { it.spans }
            .firstOrNull { it.text == "202" }
        assertEquals(TeletextAction.Page(202), menu?.action)

        assertEquals(TeletextAction.Page(888), page.spanAt(24, 0)?.action)
        assertEquals(TeletextAction.Keypad, page.spanAt(24, 39)?.action)
    }

    @Test
    fun subpagesHaveTheirOwnLinksAndTitles() {
        val first = buildTeletextPage(ready, 250, 1, now)
        val second = buildTeletextPage(ready, 250, 2, now)

        assertEquals("SARDEGNA - ULTIMI", first.title)
        assertEquals("SARDEGNA - PROSSIMI", second.title)
        assertEquals(TeletextAction.Subpage(1), first.spanAt(24, 20)?.action)

        val allText = first.lines.flatMap { it.spans }.map { it.text }.toSet()
        for (team in snapshot.sardinia.teams) {
            val expected = team.shortName.take(12)
            assertTrue("manca $expected", allText.any { it.contains(expected) })
        }

        val nextText = second.lines.flatMap { it.spans }.map { it.text }.toSet()
        for (team in snapshot.sardinia.teams) {
            val expected = team.next?.text?.take(22) ?: continue
            assertTrue("manca $expected", nextText.any { it.contains(expected) })
        }
    }

    @Test
    fun failedLoadOffersRetryAndMissingSnapshotIsMarkedStale() {
        val failed = buildTeletextPage(SnapshotUiState.Failed("offline"), 100, 1, now)
        val retry = failed.lines
            .flatMap { it.spans }
            .firstOrNull { it.action == TeletextAction.Refresh }
        assertNotNull(retry)

        val credits = buildTeletextPage(SnapshotUiState.Failed("offline"), 888, 1, now)
        assertTrue(credits.lines.any { line -> line.spans.any { it.text.contains("DATI IN CACHE") } })

        val freshCredits = buildTeletextPage(ready, 888, 1, now)
        assertTrue(
            freshCredits.lines.any { line ->
                line.spans.any { it.text.contains("STATO: AGGIORNATO") }
            },
        )
    }

    @Test
    fun staleCompetitionTurnsTheClockYellow() {
        val stale = snapshot.copy(stale = true)
        val page = buildTeletextPage(
            ready.copy(snapshot = stale),
            202,
            1,
            now,
        )
        val stamp = page.lines.first().spans.last()
        assertEquals("29/11 16:00", stamp.text)
        assertEquals(TtColor.Yellow, stamp.color)
    }

    @Test
    fun textHelpersRespectTheTeletextGrid() {
        assertEquals("13ª", ordinal(13))
        val centered = center("SARDATEXT")
        assertTrue(centered.length <= COLUMNS)
        assertEquals("SARDATEXT", centered.trim())
        assertEquals((COLUMNS - "SARDATEXT".length) / 2, centered.indexOf("SARDATEXT"))

        val wrapped = wrap("una due tre quattro cinque", width = 10, maxLines = 2)
        assertEquals(2, wrapped.size)
        assertTrue(wrapped.all { it.length <= 10 })

        val longWord = wrap("abcdefghijklmno", width = 5, maxLines = 2)
        assertEquals(listOf("abcde", "fghij"), longWord)

        assertEquals("29/11", formatShortDate("2026-11-29"))
        assertEquals("--/--", formatShortDate(null))
        assertEquals("20:45", formatKickoffTime("2026-11-30T20:45:00+01:00"))
        assertEquals("29/11 16:00", formatStamp("2026-11-29T16:00:00+01:00"))
    }

    @Test
    fun standingsShowGoalsForAndAgainstWithPointsBeforePlayed() {
        val page = buildTeletextPage(ready, 203, 1, now)
        val lines = page.lines.map { line ->
            line.spans.joinToString("") { it.text }
        }

        val header = lines.first { "GF" in it && "GS" in it }
        val headerTokens = header.trim().split(Regex("\\s+"))
        assertEquals(
            listOf("#", "SQUADRA", "PT", "G", "V", "N", "P", "GF", "GS"),
            headerTokens,
        )
        assertTrue("DR" !in headerTokens)
        assertEquals(39, header.length)
        assertEquals(16, header.indexOf("PT"))
        assertEquals(21, header.indexOf("G"))
        assertEquals(33, header.indexOf("GF"))
        assertEquals(37, header.indexOf("GS"))

        val first = lines.first { "SQUADRA 01" in it }
        assertEquals(
            listOf("1", "SQUADRA", "01", "24", "13", "7", "3", "3", "20", "10"),
            first.trim().split(Regex("\\s+")),
        )
        assertEquals(39, first.length)
        assertEquals(16, first.indexOf("24"))
        assertEquals(20, first.indexOf("13"))
        assertEquals(33, first.indexOf("20"))
        assertEquals(37, first.indexOf("10"))
    }

    @Test
    fun creditsListSourcesAndFont() {
        val page = buildTeletextPage(ready, 888, 1, now)
        val text = page.lines.flatMap { it.spans }.joinToString("\n") { it.text }
        assertTrue(text.contains("WIKIPEDIA - CC BY-SA"))
        assertTrue(text.contains("DIARIO SPORTIVO SARDEGNA"))
        assertTrue(text.contains("FONT BEDSTEAD - CC0"))
        assertTrue(text.contains("GITHUB.COM/FASTFAB/SARDATEXT"))
    }

    @Test
    fun keypadDigitCountDependsOnPageOrSubpage() {
        assertEquals(3, keypadDigitCount(TeletextKeypadMode.Page, subpageCount = 2))
        assertEquals(1, keypadDigitCount(TeletextKeypadMode.Subpage, subpageCount = 2))
        assertEquals(2, keypadDigitCount(TeletextKeypadMode.Subpage, subpageCount = 12))
    }

    @Test
    fun keypadOnlyAcceptsAvailableTargets() {
        assertEquals(202, keypadTarget(TeletextKeypadMode.Page, "202", subpageCount = 2))
        assertNull(keypadTarget(TeletextKeypadMode.Page, "999", subpageCount = 2))
        assertNull(keypadTarget(TeletextKeypadMode.Page, "20", subpageCount = 2))

        assertEquals(1, keypadTarget(TeletextKeypadMode.Subpage, "1", subpageCount = 2))
        assertEquals(2, keypadTarget(TeletextKeypadMode.Subpage, "2", subpageCount = 2))
        assertNull(keypadTarget(TeletextKeypadMode.Subpage, "3", subpageCount = 2))
        assertNull(keypadTarget(TeletextKeypadMode.Subpage, "0", subpageCount = 2))
        assertNull(keypadTarget(TeletextKeypadMode.Subpage, "1", subpageCount = 12))

        assertEquals(12, keypadTarget(TeletextKeypadMode.Subpage, "12", subpageCount = 12))
    }

    @Test
    fun unavailablePageIsCenteredAndHasNoActions() {
        val page = buildTeletextPage(ready, 999, 1, now)
        assertEquals("PAGINA NON DISPONIBILE", page.title)
        assertNull(page.spanAt(3, 20)?.action)
        assertTrue(page.lines.any { line -> line.spans.any { it.text.contains("PAGINA NON DISPONIBILE") } })
    }
}

private fun testSnapshot(): Snapshot = Snapshot(
    schemaVersion = 1,
    generatedAt = "2026-11-29T16:00:00+01:00",
    season = "2026/27",
    stale = false,
    competitions = listOf(
        testCompetition("serie-a", "SERIE A", 13, 13, teams = 20),
        testCompetition("serie-b", "SERIE B", 14, 14, teams = 20),
        testCompetition("serie-c-b", "SERIE C/B", 16, 16, teams = 20),
        testCompetition("serie-d-g", "SERIE D/G", 14, 15, teams = 18),
    ),
    sardinia = Sardinia(
        teams = listOf(
            testTeam("serie-a", "Cagliari", 10),
            testTeam("serie-c-b", "Torres", 5),
            testTeam("serie-d-g", "Budoni", 15),
            testTeam("serie-d-g", "COS Sarrabus Ogliastra", 17),
            testTeam("serie-d-g", "Latte Dolce", 12),
            testTeam("serie-d-g", "Monastir", 2),
            testTeam("serie-d-g", "Ossese", 7),
        ),
    ),
)

private fun testCompetition(
    id: String,
    name: String,
    lastRound: Int,
    nextRound: Int,
    teams: Int,
): Competition {
    val standings = (1..teams).map { rank ->
        Standing(
            rank = rank,
            team = "Squadra $rank",
            shortName = "SQUADRA ${rank.toString().padStart(2, '0')}",
            played = 13,
            won = 7,
            drawn = 3,
            lost = 3,
            goalsFor = 20,
            goalsAgainst = 10,
            goalDifference = 10,
            points = (teams + 5 - rank).coerceAtLeast(0),
            sardinian = rank == 1,
        )
    }
    val matchCount = if (teams == 18) 9 else 10
    val matches = (1..matchCount).map { index ->
        Match(
            home = "Casa $index",
            away = "Ospite $index",
            homeShort = "CASA $index",
            awayShort = "OSPITE $index",
            homeGoals = if (index == 1) 2 else null,
            awayGoals = if (index == 1) 1 else null,
            status = if (index == 1) "finished" else "scheduled",
            date = "2026-11-29",
            kickoff = "2026-11-29T15:00:00+01:00",
        )
    }
    return Competition(
        id = id,
        name = name,
        shortName = name,
        pages = mapOf("results" to 202, "standings" to 203, "fixtures" to 204),
        status = "ok",
        source = "test",
        updatedAt = "2026-11-29T16:00:00+01:00",
        standings = standings,
        lastRound = Round(lastRound, matches),
        nextRound = Round(nextRound, matches),
        note = null,
    )
}

private fun testTeam(competitionId: String, name: String, rank: Int): SardiniaTeam {
    val shortName = name.uppercase()
    return SardiniaTeam(
        competitionId = competitionId,
        team = name,
        shortName = shortName,
        rank = rank,
        points = 20,
        played = 13,
        lastMatch = SardiniaLastMatch(
            round = 13,
            home = "Casa",
            away = "Ospite",
            homeShort = "CASA",
            awayShort = "OSPITE",
            homeGoals = 2,
            awayGoals = 1,
            venue = "home",
            opponent = "Ospite",
            opponentShort = "OSPITE",
            score = "2-1",
            outcome = "V",
            text = "CASA-OSPITE 2-1",
            date = "2026-11-23",
            kickoff = null,
        ),
        next = SardiniaNextMatch(
            round = 14,
            team = name,
            teamShort = shortName,
            opponent = "Milan",
            opponentShort = "MILAN",
            venue = "home",
            text = "$shortName-MILAN",
            date = "2026-11-30",
            kickoff = "2026-11-30T20:45:00+01:00",
        ),
    )
}
