package it.sardatext.app.ui

import androidx.activity.ComponentActivity
import androidx.compose.foundation.background
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.WindowInsets
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.safeDrawing
import androidx.compose.foundation.layout.windowInsetsPadding
import androidx.compose.runtime.Composable
import androidx.compose.runtime.DisposableEffect
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableIntStateOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.runtime.setValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.platform.LocalContext
import androidx.lifecycle.Lifecycle
import androidx.lifecycle.LifecycleEventObserver
import it.sardatext.app.data.SnapshotRepository
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.delay
import kotlinx.coroutines.withContext
import java.time.LocalDateTime

@Composable
fun TeletextScreen() {
    val context = LocalContext.current
    val repository = remember(context) {
        SnapshotRepository(context.applicationContext)
    }
    val activity = context as? ComponentActivity

    var state by remember { mutableStateOf<SnapshotUiState>(SnapshotUiState.Loading) }
    var refreshToken by remember { mutableIntStateOf(0) }
    var lastRefreshAt by remember { mutableStateOf(0L) }
    var page by rememberSaveable { mutableIntStateOf(100) }
    var subpage by rememberSaveable { mutableIntStateOf(1) }
    var keypadOpen by rememberSaveable { mutableStateOf(false) }
    var keypadMode by rememberSaveable { mutableStateOf(TeletextKeypadMode.Page) }
    var now by remember { mutableStateOf(LocalDateTime.now()) }

    fun openKeypad(mode: TeletextKeypadMode) {
        keypadMode = mode
        keypadOpen = true
    }

    // Orologio del Teletext: si aggiorna, i dati no.
    LaunchedEffect(Unit) {
        while (true) {
            delay(30_000)
            now = LocalDateTime.now()
        }
    }

    LaunchedEffect(refreshToken) {
        lastRefreshAt = System.currentTimeMillis()

        val cached = withContext(Dispatchers.IO) { repository.readCache() }
        state = if (cached != null) {
            SnapshotUiState.Ready(
                snapshot = cached,
                fromCache = true,
                refreshing = true,
                error = null,
            )
        } else {
            SnapshotUiState.Loading
        }

        val result = withContext(Dispatchers.IO) {
            runCatching { repository.fetch() }
        }
        state = result.fold(
            onSuccess = { snapshot ->
                SnapshotUiState.Ready(
                    snapshot = snapshot,
                    fromCache = false,
                    refreshing = false,
                    error = null,
                )
            },
            onFailure = { error ->
                if (cached != null) {
                    SnapshotUiState.Ready(
                        snapshot = cached,
                        fromCache = true,
                        refreshing = false,
                        error = error.message ?: error.javaClass.simpleName,
                    )
                } else {
                    SnapshotUiState.Failed(
                        error.message ?: "Impossibile scaricare i dati",
                    )
                }
            },
        )
    }

    // Rientrando nell'app dopo almeno un minuto, i dati vengono aggiornati.
    DisposableEffect(activity) {
        if (activity == null) {
            onDispose { }
        } else {
            val observer = LifecycleEventObserver { _, event ->
                if (event == Lifecycle.Event.ON_START) {
                    val current = System.currentTimeMillis()
                    if (lastRefreshAt > 0 && current - lastRefreshAt > 60_000) {
                        refreshToken += 1
                    }
                }
            }
            activity.lifecycle.addObserver(observer)
            onDispose { activity.lifecycle.removeObserver(observer) }
        }
    }

    val pageModel = remember(state, page, subpage, now) {
        buildTeletextPage(state, page, subpage, now)
    }

    Column(
        modifier = Modifier
            .fillMaxSize()
            .background(Color.Black)
            .windowInsetsPadding(WindowInsets.safeDrawing),
    ) {
        TeletextCanvas(
            page = pageModel,
            onAction = { action ->
                when (action) {
                    is TeletextAction.Page -> {
                        page = action.number
                        subpage = 1
                    }
                    TeletextAction.Keypad -> openKeypad(TeletextKeypadMode.Page)
                    TeletextAction.Refresh -> refreshToken += 1
                    is TeletextAction.Subpage -> {
                        val count = subpageCount(page)
                        if (count > 1) {
                            subpage = ((subpage - 1 + action.delta) % count + count) % count + 1
                        }
                    }
                }
            },
            onSwipe = { direction ->
                when (direction) {
                    SwipeDirection.Left -> {
                        val index = PAGE_SEQUENCE.indexOf(page).coerceAtLeast(0)
                        page = PAGE_SEQUENCE[(index + 1) % PAGE_SEQUENCE.size]
                        subpage = 1
                    }
                    SwipeDirection.Right -> {
                        val index = PAGE_SEQUENCE.indexOf(page).coerceAtLeast(0)
                        page = PAGE_SEQUENCE[
                            (index - 1 + PAGE_SEQUENCE.size) % PAGE_SEQUENCE.size
                        ]
                        subpage = 1
                    }
                    SwipeDirection.Up -> {
                        val count = subpageCount(page)
                        if (count > 1) subpage = (subpage % count) + 1
                    }
                    SwipeDirection.Down -> {
                        val count = subpageCount(page)
                        if (count > 1) subpage = if (subpage <= 1) count else subpage - 1
                    }
                }
            },
            modifier = Modifier
                .weight(1f)
                .fillMaxWidth(),
        )
        TeletextStatusBar(
            page = pageModel.number,
            subpage = pageModel.subpage,
            subpageCount = pageModel.subpageCount,
            onPageClick = { openKeypad(TeletextKeypadMode.Page) },
            onSubpageClick = { openKeypad(TeletextKeypadMode.Subpage) },
        )
    }

    if (keypadOpen) {
        TeletextKeypad(
            mode = keypadMode,
            currentPage = pageModel.number,
            currentSubpage = pageModel.subpage,
            subpageCount = pageModel.subpageCount,
            onDismiss = { keypadOpen = false },
            onGoToPage = { target ->
                page = target
                subpage = 1
            },
            onGoToSubpage = { target ->
                subpage = target.coerceIn(1, subpageCount(page))
            },
        )
    }
}
