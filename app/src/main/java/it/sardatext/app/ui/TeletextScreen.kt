package it.sardatext.app.ui

import android.graphics.Paint
import android.graphics.Typeface
import androidx.compose.foundation.Canvas
import androidx.compose.foundation.background
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.runtime.Composable
import androidx.compose.runtime.remember
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.nativeCanvas
import androidx.compose.ui.graphics.toArgb
import androidx.compose.ui.semantics.contentDescription
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.tooling.preview.Preview
import java.time.LocalDateTime
import java.time.format.DateTimeFormatter

private const val COLUMNS = 40
private const val ROWS = 25

private object TeletextPalette {
    val blue = Color(0xFF0000FF)
    val cyan = Color(0xFF00FFFF)
    val green = Color(0xFF00FF00)
    val yellow = Color(0xFFFFFF00)
    val white = Color(0xFFFFFFFF)
}

private data class TeletextLine(
    val text: String,
    val color: Color = TeletextPalette.white,
    val doubleHeight: Boolean = false,
)

@Composable
fun TeletextScreen(now: LocalDateTime? = null) {
    val timestamp = now ?: remember { LocalDateTime.now() }
    val lines = remember(timestamp) { page100(timestamp) }
    val accessibleText = remember(lines) {
        lines.joinToString("\n") { it.text.trimEnd() }.trim()
    }

    Canvas(
        modifier = Modifier
            .fillMaxSize()
            .background(Color.Black)
            .semantics { contentDescription = accessibleText },
    ) {
        val cellWidth = size.width / COLUMNS
        val cellHeight = size.height / ROWS
        val paint = Paint().apply {
            typeface = Typeface.MONOSPACE
            isAntiAlias = false
            textAlign = Paint.Align.LEFT
        }

        var row = 0
        for (line in lines) {
            if (row >= ROWS) break
            val span = if (line.doubleHeight) 2 else 1

            paint.color = line.color.toArgb()
            paint.textSize = if (line.doubleHeight) cellHeight * 1.45f else cellHeight * 0.82f
            paint.textScaleX = 1f
            val naturalWidth = paint.measureText("M")
            paint.textScaleX = if (naturalWidth > 0f) {
                (cellWidth / naturalWidth).coerceIn(0.05f, 1.8f)
            } else {
                1f
            }

            val baseline = (row + span) * cellHeight - cellHeight * 0.18f
            drawContext.canvas.nativeCanvas.drawText(
                line.text.take(COLUMNS),
                0f,
                baseline,
                paint,
            )
            row += span
        }
    }
}

private fun page100(now: LocalDateTime): List<TeletextLine> {
    val stamp = now.format(DateTimeFormatter.ofPattern("dd/MM/yyyy  HH:mm"))
    val updated = "AGG. --:--"
    val dateLine = buildString {
        append(stamp)
        append(" ".repeat((COLUMNS - stamp.length - updated.length).coerceAtLeast(1)))
        append(updated)
    }
    val header = "SARDATEXT" + " ".repeat(COLUMNS - "SARDATEXT".length - 3) + "100"

    return buildList {
        add(TeletextLine(header, TeletextPalette.cyan, doubleHeight = true))
        add(TeletextLine(dateLine))
        add(TeletextLine("-".repeat(COLUMNS), TeletextPalette.blue))
        add(TeletextLine(""))
        add(TeletextLine(center("IL CALCIO SARDO"), TeletextPalette.yellow))
        add(TeletextLine(center("PAGINA PER PAGINA")))
        add(TeletextLine(""))

        add(TeletextLine(menu("202", "SERIE A", "RISULTATI"), TeletextPalette.green))
        add(TeletextLine(menu("203", "SERIE A", "CLASSIFICA"), TeletextPalette.green))
        add(TeletextLine(menu("204", "SERIE A", "PROSSIMO TURNO"), TeletextPalette.green))
        add(TeletextLine(menu("209", "SERIE B", "RISULTATI"), TeletextPalette.green))
        add(TeletextLine(menu("210", "SERIE B", "CLASSIFICA"), TeletextPalette.green))
        add(TeletextLine(menu("211", "SERIE B", "PROSSIMO TURNO"), TeletextPalette.green))
        add(TeletextLine(menu("215", "SERIE C/B", "RISULT./CLASS."), TeletextPalette.green))
        add(TeletextLine(menu("250", "SARDEGNA", "SQUADRE SARDE"), TeletextPalette.green))
        add(TeletextLine(menu("257", "SERIE D/G", "RISULT./CLASS."), TeletextPalette.green))
        add(TeletextLine(menu("888", "FONTI", "CREDITI E INFO"), TeletextPalette.green))

        add(TeletextLine(""))
        add(TeletextLine("-".repeat(COLUMNS), TeletextPalette.blue))
        add(TeletextLine("  DATI NON ANCORA CARICATI", TeletextPalette.yellow))
        add(TeletextLine("  PREMI UN NUMERO O SCORRI"))
        add(TeletextLine(""))
        add(TeletextLine(""))
        add(TeletextLine(" 1 SCEGLI   2 AGGIORNA   3 INFO", TeletextPalette.cyan))
    }
}

private fun center(text: String): String {
    val padding = ((COLUMNS - text.length).coerceAtLeast(0)) / 2
    return " ".repeat(padding) + text
}

private fun menu(page: String, competition: String, label: String): String {
    val prefix = " $page  ${competition.padEnd(11)}"
    return prefix + label.take(COLUMNS - prefix.length)
}

@Preview(
    showBackground = true,
    backgroundColor = 0xFF000000,
    widthDp = 400,
    heightDp = 640,
)
@Composable
private fun Page100Preview() {
    TeletextScreen(now = LocalDateTime.of(2026, 11, 27, 18, 42))
}
