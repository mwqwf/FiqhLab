package app.fiqhlab

import android.app.Activity
import android.os.Bundle
import android.widget.TextView
import app.fiqhlab.engine.EngineInfo

/** شاشة مؤقتة في M0 تثبت أن التطبيق يرى المحرك. تُستبدل في M6. */
class MainActivity : Activity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        setContentView(TextView(this).apply { text = EngineInfo.NAME })
    }
}
