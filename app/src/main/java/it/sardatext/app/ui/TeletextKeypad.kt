package it.sardatext.app.ui

import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.text.BasicText
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.TextStyle
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import androidx.compose.ui.window.Dialog
import androidx.compose.ui.window.DialogProperties

@Composable
fun TeletextKeypad(
    mode: TeletextKeypadMode,
    currentPage: Int,
    currentSubpage: Int,
    subpageCount: Int,
    onDismiss: () -> Unit,
    onGoToPage: (Int) -> Unit,
    onGoToSubpage: (Int) -> Unit,
) {
    var digits by remember(mode) { mutableStateOf("") }
    var error by remember(mode) { mutableStateOf<String?>(null) }
    val digitCount = keypadDigitCount(mode, subpageCount)

    fun submit() {
        val target = keypadTarget(mode, digits, subpageCount)
        if (target == null) {
            error = when (mode) {
                TeletextKeypadMode.Page -> "PAGINA NON DISPONIBILE"
                TeletextKeypadMode.Subpage -> "SOTTOPAGINA NON DISPONIBILE"
            }
            digits = ""
            return
        }
        when (mode) {
            TeletextKeypadMode.Page -> onGoToPage(target)
            TeletextKeypadMode.Subpage -> onGoToSubpage(target)
        }
        onDismiss()
    }

    fun pressDigit(value: Char) {
        error = null
        if (digits.length >= digitCount) digits = ""
        digits += value
        if (digits.length == digitCount) submit()
    }

    Dialog(
        onDismissRequest = onDismiss,
        properties = DialogProperties(usePlatformDefaultWidth = false),
    ) {
        Column(
            modifier = Modifier
                .width(320.dp)
                .background(TtColor.Black)
                .border(2.dp, TtColor.Cyan)
                .padding(16.dp),
            horizontalAlignment = Alignment.CenterHorizontally,
        ) {
            BasicText(
                text = when (mode) {
                    TeletextKeypadMode.Page -> "DIGITA LA PAGINA"
                    TeletextKeypadMode.Subpage -> "DIGITA LA SOTTOPAGINA"
                },
                style = keypadStyle(TtColor.Yellow, 18),
            )
            Spacer(Modifier.height(10.dp))
            BasicText(
                text = digits.padEnd(digitCount, '_')
                    .toCharArray()
                    .joinToString(" "),
                style = keypadStyle(TtColor.Cyan, 34),
            )
            Spacer(Modifier.height(6.dp))
            BasicText(
                text = error ?: when (mode) {
                    TeletextKeypadMode.Page -> "PAGINA CORRENTE $currentPage"
                    TeletextKeypadMode.Subpage ->
                        "SOTTOPAGINA CORRENTE $currentSubpage/$subpageCount"
                },
                style = keypadStyle(
                    if (error != null) TtColor.Red else TtColor.Green,
                    12,
                ),
            )
            Spacer(Modifier.height(14.dp))

            KeypadRow(listOf("1", "2", "3")) { pressDigit(it[0]) }
            KeypadRow(listOf("4", "5", "6")) { pressDigit(it[0]) }
            KeypadRow(listOf("7", "8", "9")) { pressDigit(it[0]) }
            KeypadRow(listOf("C", "0", "X")) { key ->
                when (key) {
                    "C" -> {
                        digits = ""
                        error = null
                    }
                    "X" -> onDismiss()
                    else -> pressDigit('0')
                }
            }
        }
    }
}

@Composable
private fun KeypadRow(
    keys: List<String>,
    onKey: (String) -> Unit,
) {
    Row(
        modifier = Modifier.fillMaxWidth(),
        horizontalArrangement = Arrangement.spacedBy(6.dp),
    ) {
        for (key in keys) {
            Box(
                modifier = Modifier
                    .weight(1f)
                    .height(52.dp)
                    .border(1.dp, TtColor.Blue)
                    .clickable { onKey(key) },
                contentAlignment = Alignment.Center,
            ) {
                BasicText(key, style = keypadStyle(TtColor.White, 22))
            }
        }
    }
    Spacer(Modifier.height(6.dp))
}

private fun keypadStyle(color: Color, size: Int): TextStyle = TextStyle(
    fontFamily = BedsteadFont,
    fontSize = size.sp,
    color = color,
)
