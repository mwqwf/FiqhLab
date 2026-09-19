// التطبيق (M6): واجهة Compose بسيطة (INV-10) فوق المحرك. الإصدارات نفسها المخزّنة من «مصحفك».
plugins {
    id("com.android.application")
    id("org.jetbrains.kotlin.plugin.compose")
}

android {
    namespace = "app.fiqhlab"
    compileSdk = 36

    defaultConfig {
        // ⚠️ معرّف المتجر دائم بعد النشر؛ يُثبَّت بقرار قبل M7.
        applicationId = "app.fiqhlab"
        minSdk = 23
        targetSdk = 36
        versionCode = 1
        versionName = "0.1.0"
    }

    buildFeatures { compose = true }

    // الحزم المُصرَّفة تُضمَّن أصولاً (manifest.json + graph.jsonl)، وgraph.sqlite لأدوات المكتب فقط.
    sourceSets["main"].assets.directories.add(rootDir.resolve("packs").path)
    androidResources { ignoreAssetsPattern = "!graph.sqlite:!.gitignore" }

    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }
}

dependencies {
    implementation(project(":engine"))
    implementation(project(":plugins:faraid"))
    val composeBom = platform("androidx.compose:compose-bom:2026.06.00")
    implementation(composeBom)
    implementation("androidx.compose.material3:material3")
    implementation("androidx.activity:activity-compose:1.13.0")
    // مثبّتة كما في «مصحفك» لتُحلّ من الكاش بلا شبكة
    implementation("androidx.lifecycle:lifecycle-runtime-compose:2.10.0")
    implementation("androidx.lifecycle:lifecycle-viewmodel-compose:2.10.0")
    implementation("org.jetbrains.kotlinx:kotlinx-coroutines-android:1.10.2")
}
