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

    // ☁️ توقيعُ الإصدار من بيئة التشغيل (MC.10 · D-049): لا مفتاحَ ولا كلمةَ سرٍّ في المستودع،
    // ولا على جهازٍ بعينه. المسارُ السحابيّ يفكّ السرَّ إلى ملفٍّ مؤقّت ويمرّره بهذه المتغيّرات.
    // وبغيابها يبقى `bundleRelease` غيرَ موقّع (يُبنى ولا يُرفع) فلا يتعطّل عملٌ محليّ.
    val keystore = System.getenv("FIQHLAB_KEYSTORE")
    if (!keystore.isNullOrBlank()) {
        signingConfigs.create("upload") {
            storeFile = file(keystore)
            storePassword = System.getenv("FIQHLAB_KEYSTORE_PASSWORD")
            keyAlias = System.getenv("FIQHLAB_KEY_ALIAS") ?: "upload"
            keyPassword = System.getenv("FIQHLAB_KEY_PASSWORD")
        }
        buildTypes.getByName("release") { signingConfig = signingConfigs.getByName("upload") }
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
    testImplementation("junit:junit:4.13.2")   // اختبارات JVM لدوالّ التطبيق الخالصة
    implementation("com.android.billingclient:billing-ktx:8.0.0")   // M7.2 (مخزّنة محلياً من «مصحفك»)
}

/**
 * حارس الإصدار (M7): لا يُشحن بناءٌ فيه حزمة تطوير (`dev: true`) ولا حزمةٌ بلا بصمة.
 * يعمل على `release` وحده، فبناء `debug` يبقى بحزمة dev كما هو (D-019).
 */
val releasePackGuard = tasks.register("releasePackGuard") {
    val packsDir = rootDir.resolve("packs")
    doLast {
        val manifests = packsDir.walkTopDown().filter { it.name == "manifest.json" }.toList()
        require(manifests.isNotEmpty()) { "لا حزمة في packs/ — لا يُبنى إصدار بلا محتوى" }
        val dev = manifests.filter { """"dev"\s*:\s*true""".toRegex().containsMatchIn(it.readText()) }
        require(dev.isEmpty()) {
            "⛔ حزمة تطوير في بناء الإصدار: ${dev.joinToString { it.parentFile.name }} — تُبنى الحزمة الحقيقية أولاً (M7)"
        }
    }
}

tasks.matching { it.name == "assembleRelease" || it.name == "bundleRelease" }.configureEach {
    dependsOn(releasePackGuard)
}
