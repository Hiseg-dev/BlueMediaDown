package com.bluemedia.down

import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import com.bluemedia.down.ui.MainScreen
import com.bluemedia.down.ui.theme.BlueMediaDownTheme

class MainActivity : ComponentActivity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        setContent {
            BlueMediaDownTheme {
                MainScreen()
            }
        }
    }
}
