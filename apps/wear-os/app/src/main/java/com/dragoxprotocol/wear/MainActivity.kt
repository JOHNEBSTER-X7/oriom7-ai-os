package com.dragoxprotocol.wear

import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.PaddingValues
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.text.BasicTextField
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.runtime.setValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.wear.compose.material.Card
import androidx.wear.compose.material.Chip
import androidx.wear.compose.material.MaterialTheme
import androidx.wear.compose.material.PositionIndicator
import androidx.wear.compose.material.Scaffold
import androidx.wear.compose.foundation.lazy.ScalingLazyListScope
import androidx.wear.compose.material.ScalingLazyColumn
import androidx.wear.compose.material.Text
import androidx.wear.compose.material.TimeText
import androidx.wear.compose.material.rememberScalingLazyListState

private enum class WearScreen { HOME, ASSISTANT, SEARCH }

class MainActivity : ComponentActivity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        setContent { DragoXWearApp() }
    }
}

@Composable
private fun DragoXWearApp() {
    var screen by rememberSaveable { mutableStateOf(WearScreen.HOME) }
    MaterialTheme {
        when (screen) {
            WearScreen.HOME -> HomeScreen(
                onAssistant = { screen = WearScreen.ASSISTANT },
                onSearch = { screen = WearScreen.SEARCH }
            )
            WearScreen.ASSISTANT -> AssistantScreen(onBack = { screen = WearScreen.HOME })
            WearScreen.SEARCH -> SearchScreen(onBack = { screen = WearScreen.HOME })
        }
    }
}

@Composable
private fun WearScaffold(content: ScalingLazyListScope.() -> Unit) {
    val listState = rememberScalingLazyListState()
    Scaffold(
        timeText = { TimeText() },
        positionIndicator = { PositionIndicator(scalingLazyListState = listState) }
    ) {
        ScalingLazyColumn(
            modifier = Modifier.fillMaxSize(),
            state = listState,
            contentPadding = PaddingValues(horizontal = 12.dp, vertical = 28.dp),
            verticalArrangement = Arrangement.spacedBy(8.dp)
        ) { content(this) }
    }
}

@Composable
private fun HomeScreen(onAssistant: () -> Unit, onSearch: () -> Unit) {
    WearScaffold {
        item {
            Text("DRAGO X", style = MaterialTheme.typography.title2, fontWeight = FontWeight.Bold)
        }
        item {
            Card(onClick = {}) {
                Text("COMMAND CENTRE", style = MaterialTheme.typography.caption1, fontWeight = FontWeight.Bold)
                Text("Your business. Your finances. Your command centre.")
                Text("Prototype · demo mode", style = MaterialTheme.typography.caption2)
            }
        }
        item { Chip(onClick = onAssistant, label = { Text("ORIOM7 Assistant") }, secondaryLabel = { Text("Ask and explain · demo") }) }
        item { Chip(onClick = onSearch, label = { Text("ORIOM7 Search") }, secondaryLabel = { Text("Search indexed sources · demo") }) }
        item { SummaryCard("TREASURY", "Not connected", "No balances or account data are available.") }
        item { SummaryCard("FX & TRADE", "Not connected", "No live quotes, orders or shipment data.") }
        item { Text("Demo only — no financial actions", style = MaterialTheme.typography.caption2) }
    }
}

@Composable
private fun AssistantScreen(onBack: () -> Unit) {
    WearScaffold {
        item { Text("ORIOM7 AI", style = MaterialTheme.typography.title2, fontWeight = FontWeight.Bold) }
        item {
            Card(onClick = {}) {
                Text("ASSISTANT PREVIEW", style = MaterialTheme.typography.caption1, fontWeight = FontWeight.Bold)
                Text("Ask a business or general knowledge question.")
                Text("This offline preview does not contact ORIOM7 or an AI model.")
            }
        }
        item { Text("Try a sample prompt", style = MaterialTheme.typography.caption1) }
        item { SummaryCard("Trade finance", "Example topic", "Explore the basic stages of a trade-finance transaction.") }
        item { SummaryCard("FX risk", "Example topic", "Learn the difference between spot, forward and settlement risk.") }
        item { Chip(onClick = onBack, label = { Text("Back to command centre") }) }
    }
}

@Composable
private fun SearchScreen(onBack: () -> Unit) {
    var query by rememberSaveable { mutableStateOf("") }
    WearScaffold {
        item { Text("ORIOM7 SEARCH", style = MaterialTheme.typography.title2, fontWeight = FontWeight.Bold) }
        item {
            Card(onClick = {}) {
                Text("SEARCH PREVIEW", style = MaterialTheme.typography.caption1, fontWeight = FontWeight.Bold)
                BasicTextField(
                    value = query,
                    onValueChange = { query = it.take(160) },
                    textStyle = MaterialTheme.typography.body1.copy(color = MaterialTheme.colors.onSurface),
                    decorationBox = { innerTextField ->
                        if (query.isEmpty()) Text("Type a search query…", style = MaterialTheme.typography.body2)
                        innerTextField()
                    }
                )
            }
        }
        item {
            Text(
                if (query.isBlank()) "Enter a query to prepare a demo search."
                else "Query ready: $query",
                style = MaterialTheme.typography.caption2
            )
        }
        item { Text("Search is not connected to the backend yet.", style = MaterialTheme.typography.caption2) }
        item { Chip(onClick = onBack, label = { Text("Back to command centre") }) }
    }
}

@Composable
private fun SummaryCard(title: String, subtitle: String, detail: String) {
    Card(onClick = {}) {
        Text(title, style = MaterialTheme.typography.caption1, fontWeight = FontWeight.Bold)
        Text(subtitle, style = MaterialTheme.typography.title3)
        Text(detail, style = MaterialTheme.typography.body2)
    }
}
