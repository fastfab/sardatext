package it.sardatext.app.ui

import android.graphics.Paint
import android.graphics.Typeface
import androidx.compose.foundation.Canvas
import androidx.compose.foundation.background
import androidx.compose.foundation.gestures.awaitEachGesture
import androidx.compose.foundation.gestures.awaitFirstDown
import androidx.compose.foundation.layout.BoxWithConstraints
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.runtime.Composable
import androidx.compose.runtime.remember
import androidx.compose.ui.Modifier
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.nativeCanvas
import androidx.compose.ui.graphics.toArgb
import androidx.compose.ui.input.pointer.PointerInputChange
import androidx.compose.ui.input.pointer.pointerInput
import androidx.compose.ui.input.pointer.positionChange
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.platform.LocalDensity
import androidx.compose.ui.unit.dp
import androidx.core.content.res.ResourcesCompat
import it.sardatext.app.R
import kotlin.math.abs
import kotlin.math.min

enum class SwipeDirection {
    Left,
    Right,
    Up,
    Down,
}

/**
 * Disegna una pagina Teletext 40×25.
 *
 * La griglia mantiene il rapporto del carattere Teletext e viene centrata:
 * su schermi molto alti restano bande nere sopra e sotto, come su un TV.
 * Il tap sulle fasttext viene risolto con la stessa geometria del disegno.
 */
@Composable
fun TeletextCanvas(
    page: TeletextPage,
    onAction: (TeletextAction) -> Unit,
    onSwipe: (SwipeDirection) -> Unit,
    modifier: Modifier = Modifier,
) {
    val context = LocalContext.current
    val ttTypeface = remember(context) {
        ResourcesCompat.getFont(context, R.font.bedstead) ?: Typeface.MONOSPACE
    }

    BoxWithConstraints(
        modifier = modifier
            .fillMaxSize()
            .background(TtColor.Black),
    ) {
        val density = LocalDensity.current
        val widthPx = with(density) { maxWidth.toPx() }
        val heightPx = with(density) { maxHeight.toPx() }

        val cellHeight = min(
            heightPx / ROWS,
            widthPx / COLUMNS / CELL_ASPECT,
        )
        val cellWidth = cellHeight * CELL_ASPECT
        val originX = (widthPx - cellWidth * COLUMNS) / 2f
        val originY = (heightPx - cellHeight * ROWS) / 2f

        Canvas(
            modifier = Modifier
                .fillMaxSize()
                .pointerInput(page, cellWidth, cellHeight, originX, originY) {
                    val swipeThreshold = 48.dp.toPx()
                    awaitEachGesture {
                        val down = awaitFirstDown(requireUnconsumed = false)
                        var total = Offset.Zero
                        var up: PointerInputChange? = null

                        while (true) {
                            val event = awaitPointerEvent()
                            val change = event.changes.firstOrNull {
                                it.id == down.id
                            } ?: break
                            total += change.positionChange()
                            if (!change.pressed) {
                                up = change
                                break
                            }
                            change.consume()
                        }

                        if (total.getDistance() < viewConfiguration.touchSlop) {
                            val position = up?.position ?: down.position
                            val column = ((position.x - originX) / cellWidth).toInt()
                            val row = ((position.y - originY) / cellHeight).toInt()
                            if (row in 0 until ROWS && column in 0 until COLUMNS) {
                                page.spanAt(row, column)?.action?.let(onAction)
                            }
                        } else if (abs(total.x) > abs(total.y)) {
                            if (abs(total.x) >= swipeThreshold) {
                                if (total.x < 0) {
                                    onSwipe(SwipeDirection.Left)
                                } else {
                                    onSwipe(SwipeDirection.Right)
                                }
                            }
                        } else {
                            if (abs(total.y) >= swipeThreshold) {
                                if (total.y < 0) {
                                    onSwipe(SwipeDirection.Up)
                                } else {
                                    onSwipe(SwipeDirection.Down)
                                }
                            }
                        }
                    }
                },
        ) {
            val paint = Paint().apply {
                typeface = ttTypeface
                isAntiAlias = true
                textAlign = Paint.Align.LEFT
                style = Paint.Style.FILL
            }
            val canvas = drawContext.canvas.nativeCanvas

            var row = 0
            for (line in page.lines) {
                val spanRows = if (line.doubleHeight) 2 else 1
                if (row >= ROWS) break
                var column = 0

                for (span in line.spans) {
                    if (span.text.isEmpty()) continue
                    val available = COLUMNS - column
                    if (available <= 0) break
                    val text = if (span.text.length > available) {
                        span.text.take(available)
                    } else {
                        span.text
                    }

                    val left = originX + column * cellWidth
                    val top = originY + row * cellHeight
                    val right = left + text.length * cellWidth
                    val bottom = originY + (row + spanRows) * cellHeight

                    span.background?.let { background ->
                        paint.color = background.toArgb()
                        canvas.drawRect(left, top, right, bottom, paint)
                    }

                    paint.color = span.color.toArgb()
                    paint.textSize = if (line.doubleHeight) {
                        cellHeight * 2f * 0.82f
                    } else {
                        cellHeight * 0.82f
                    }
                    paint.textScaleX = 1f
                    val naturalWidth = paint.measureText("M")
                    paint.textScaleX = if (naturalWidth > 0f) {
                        cellWidth / naturalWidth
                    } else {
                        1f
                    }

                    val metrics = paint.fontMetrics
                    val textHeight = metrics.descent - metrics.ascent
                    val baseline = top +
                        ((spanRows * cellHeight) - textHeight) / 2f -
                        metrics.ascent
                    canvas.drawText(text, left, baseline, paint)

                    column += text.length
                }
                row += spanRows
            }
        }
    }
}
