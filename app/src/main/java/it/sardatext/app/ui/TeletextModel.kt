package it.sardatext.app.ui

import androidx.compose.ui.graphics.Color
import it.sardatext.app.data.Snapshot
import java.time.LocalDate
import java.time.LocalDateTime
import java.time.OffsetDateTime
import java.time.format.DateTimeFormatter

const val COLUMNS = 40
const val ROWS = 25
const val BODY_ROWS = ROWS - 2

object TtColor {
    val Black = Color(0xFF000000)
    val Red = Color(0xFFFF0000)
    val Green = Color(0xFF00FF00)
    val Yellow = Color(0xFFFFFF00)
    val Blue = Color(0xFF0000FF)
    val Magenta = Color(0xFFFF00FF)
    val Cyan = Color(0xFF00FFFF)
    val White = Color(0xFFFFFFFF)
}

sealed interface TeletextAction {
    data class Page(val number: Int) : TeletextAction
    data object Keypad : TeletextAction
    data object Refresh : TeletextAction
    data class Subpage(val delta: Int) : TeletextAction
}

/** Cosa si sta digitando nel tastierino: una pagina o una sottopagina. */
enum class TeletextKeypadMode {
    Page,
    Subpage,
}

/** Quante cifre servono per completare la digitazione. */
fun keypadDigitCount(mode: TeletextKeypadMode, subpageCount: Int): Int =
    if (mode == TeletextKeypadMode.Page) {
        3
    } else {
        subpageCount.toString().length.coerceAtLeast(1)
    }

/**
 * Converte le cifre digitate nel numero selezionato.
 * Restituisce `null` se l'input è incompleto o non disponibile.
 */
fun keypadTarget(
    mode: TeletextKeypadMode,
    digits: String,
    subpageCount: Int,
): Int? {
    if (digits.length != keypadDigitCount(mode, subpageCount)) return null
    val value = digits.toIntOrNull() ?: return null
    return when (mode) {
        TeletextKeypadMode.Page -> value.takeIf { it in PAGE_SEQUENCE }
        TeletextKeypadMode.Subpage -> value.takeIf { it in 1..subpageCount }
    }
}

data class TeletextSpan(
    val text: String,
    val color: Color = TtColor.White,
    val background: Color? = null,
    val action: TeletextAction? = null,
)

data class TeletextLine(
    val spans: List<TeletextSpan> = emptyList(),
    val doubleHeight: Boolean = false,
) {
    val columns: Int
        get() = spans.sumOf { it.text.length }
}

fun ttLine(vararg spans: TeletextSpan): TeletextLine =
    TeletextLine(spans.toList())

fun ttText(
    text: String,
    color: Color = TtColor.White,
): TeletextLine = TeletextLine(listOf(TeletextSpan(text, color)))

fun ttBlank(): TeletextLine = TeletextLine()

data class TeletextPage(
    val number: Int,
    val subpage: Int,
    val subpageCount: Int,
    val title: String,
    val lines: List<TeletextLine>,
) {
    /** Linea che occupa una certa riga dello schermo (le doppie ne occupano 2). */
    fun lineAt(row: Int): TeletextLine? {
        var current = 0
        for (line in lines) {
            val height = if (line.doubleHeight) 2 else 1
            if (row < current + height) return line
            current += height
        }
        return null
    }

    /** Span alla riga/colonna indicate, per il tap sulle fasttext. */
    fun spanAt(row: Int, column: Int): TeletextSpan? {
        val line = lineAt(row) ?: return null
        var current = 0
        for (span in line.spans) {
            val end = current + span.text.length
            if (column < end) return span
            current = end
        }
        return null
    }
}

sealed interface SnapshotUiState {
    data object Loading : SnapshotUiState

    data class Ready(
        override val snapshot: Snapshot,
        val fromCache: Boolean,
        val refreshing: Boolean,
        val error: String?,
    ) : SnapshotUiState

    data class Failed(val message: String) : SnapshotUiState

    val snapshot: Snapshot?
        get() = (this as? Ready)?.snapshot
}

private val DATE_FORMAT = DateTimeFormatter.ofPattern("dd/MM")
private val TIME_FORMAT = DateTimeFormatter.ofPattern("HH:mm")
private val STAMP_FORMAT = DateTimeFormatter.ofPattern("dd/MM HH:mm")
private val CLOCK_FORMAT = DateTimeFormatter.ofPattern("dd/MM HH:mm")

fun formatShortDate(value: String?): String {
    if (value.isNullOrBlank()) return "--/--"
    return runCatching {
        LocalDate.parse(value).format(DATE_FORMAT)
    }.getOrElse { value.take(5) }
}

fun formatKickoffTime(value: String?): String {
    if (value.isNullOrBlank()) return "--:--"
    return runCatching {
        OffsetDateTime.parse(value).format(TIME_FORMAT)
    }.getOrElse {
        value.substringAfter('T', "").take(5).ifEmpty { "--:--" }
    }
}

fun formatStamp(value: String?): String {
    if (value.isNullOrBlank()) return "--/-- --:--"
    return runCatching {
        OffsetDateTime.parse(value).format(STAMP_FORMAT)
    }.getOrElse {
        runCatching {
            LocalDateTime.parse(value).format(STAMP_FORMAT)
        }.getOrElse { "--/-- --:--" }
    }
}

fun formatClock(value: LocalDateTime): String = value.format(CLOCK_FORMAT)

fun ordinal(number: Int): String = "${number}ª"

fun center(text: String, width: Int = COLUMNS): String {
    val visible = text.take(width)
    val padding = (width - visible.length).coerceAtLeast(0) / 2
    return " ".repeat(padding) + visible
}

/** Spezza un testo in righe da al massimo [width] colonne. */
fun wrap(
    text: String,
    width: Int = COLUMNS,
    maxLines: Int = 3,
): List<String> {
    if (maxLines <= 0) return emptyList()
    val words = text.trim().split(Regex("\\s+")).filter { it.isNotEmpty() }
    if (words.isEmpty()) return emptyList()

    val lines = mutableListOf<String>()
    var current = StringBuilder()

    fun flush() {
        if (current.isNotEmpty() && lines.size < maxLines) {
            lines += current.toString()
            current = StringBuilder()
        }
    }

    for (word in words) {
        if (lines.size >= maxLines) break
        val candidate = if (current.isEmpty()) word else "$current $word"
        if (candidate.length <= width) {
            current = StringBuilder(candidate)
            continue
        }

        flush()
        if (lines.size >= maxLines) break

        if (word.length <= width) {
            current = StringBuilder(word)
        } else {
            var rest = word
            while (rest.length > width && lines.size < maxLines) {
                lines += rest.take(width)
                rest = rest.drop(width)
            }
            if (lines.size < maxLines && rest.isNotEmpty()) {
                current = StringBuilder(rest)
            }
        }
    }

    if (lines.size < maxLines && current.isNotEmpty()) {
        lines += current.toString()
    }
    return lines.take(maxLines)
}
