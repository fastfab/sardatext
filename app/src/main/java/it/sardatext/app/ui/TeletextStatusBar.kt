package it.sardatext.app.ui

import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.text.BasicText
import androidx.compose.runtime.Composable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.TextStyle
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp

/**
 * Barra inferiore sempre visibile con pagina e sottopagina correnti.
 * Le due aree sono cliccabili e aprono il tastierino nella modalità giusta.
 */
@Composable
fun TeletextStatusBar(
    page: Int,
    subpage: Int,
    subpageCount: Int,
    onPageClick: () -> Unit,
    onSubpageClick: () -> Unit,
    modifier: Modifier = Modifier,
) {
    Column(
        modifier = modifier
            .fillMaxWidth()
            .background(TtColor.Black),
    ) {
        Box(
            modifier = Modifier
                .fillMaxWidth()
                .height(2.dp)
                .background(TtColor.Blue),
        )
        Row(
            modifier = Modifier
                .fillMaxWidth()
                .height(48.dp),
            verticalAlignment = Alignment.CenterVertically,
        ) {
            StatusItem(
                label = "PAGINA",
                value = page.toString().padStart(3, '0'),
                valueColor = TtColor.Yellow,
                onClick = onPageClick,
                modifier = Modifier.weight(1f),
            )
            Box(
                modifier = Modifier
                    .width(1.dp)
                    .height(26.dp)
                    .background(TtColor.Blue),
            )
            StatusItem(
                label = "SOTTOPAGINA",
                value = "$subpage/$subpageCount",
                valueColor = if (subpageCount > 1) TtColor.Cyan else TtColor.White,
                onClick = onSubpageClick,
                modifier = Modifier.weight(1f),
            )
        }
    }
}

@Composable
private fun StatusItem(
    label: String,
    value: String,
    valueColor: Color,
    onClick: () -> Unit,
    modifier: Modifier = Modifier,
) {
    Row(
        modifier = modifier
            .height(48.dp)
            .clickable(onClickLabel = "Apri tastierino $label", onClick = onClick)
            .padding(horizontal = 12.dp),
        verticalAlignment = Alignment.CenterVertically,
    ) {
        BasicText(
            text = label,
            style = TextStyle(
                fontFamily = BedsteadFont,
                fontSize = 12.sp,
                color = TtColor.White,
            ),
        )
        BasicText(
            text = value,
            modifier = Modifier.padding(start = 8.dp),
            style = TextStyle(
                fontFamily = BedsteadFont,
                fontSize = 20.sp,
                color = valueColor,
            ),
        )
    }
}
