package com.dragoxprotocol.wear

import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.padding
import androidx.compose.runtime.Composable
import androidx.compose.ui.Modifier
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.wear.compose.material.Card
import androidx.wear.compose.material.Chip
import androidx.wear.compose.material.MaterialTheme
import androidx.wear.compose.material.Scaffold
import androidx.wear.compose.material.ScalingLazyColumn
import androidx.wear.compose.material.Text
import androidx.wear.compose.material.TimeText
import androidx.wear.compose.material.TitleCard
import androidx.wear.compose.material.PositionIndicator
import androidx.wear.compose.material.rememberScalingLazyListState

class MainActivity : ComponentActivity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        setContent { DragoXWearApp() }
    }
}

@Composable
private fun DragoXWearApp() {
    val listState = rememberScalingLazyListState()
    MaterialTheme {
        Scaffold(
            timeText = { TimeText() },
            positionIndicator = { PositionIndicator(scalingLazyListState = listState) }
        ) {
            ScalingLazyColumn(
                modifier = Modifier.fillMaxSize(),
                state = listState,
                contentPadding = androidx.compose.foundation.layout.PaddingValues(
                    horizontal = 12.dp,
                    vertical = 28.dp
                ),
                verticalArrangement = Arrangement.spacedBy(8.dp)
            ) {
                item {
                    Text(
                        text = "DRAGO X",
                        style = MaterialTheme.typography.title2,
                        fontWeight = FontWeight.Bold
                    )
                }
                item {
                    TitleCard(
                        onClick = {},
                        title = { Text("Command centre") },
                        subtitle = { Text("Wear OS preview · Demo mode") }
                    ) {
                        Text("Your business. Your finances. Your command centre.")
                    }
                }
                item { SummaryCard("ORIOM7 AI", "Assistant preview", "Search and explain — no live account data") }
                item { SummaryCard("TREASURY", "Read-only concept", "Connect an approved data source in a later phase") }
                item { SummaryCard("FX & TRADE", "Status preview", "Quotes and order updates are not connected") }
                item {
                    Chip(
                        modifier = Modifier.padding(top = 4.dp),
                        onClick = {},
                        label = { Text("Prototype — demo data only") }
                    )
                }
            }
        }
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
