// التطبيق (M6): واجهة Compose بسيطة (INV-10) فوق المحرك. الإصدارات نفسها المخزّنة من «مصحفك».
plugins {
    id("com.android.application")
    id("org.jetbrains.kotlin.plugin.compose")
}

android {
    namespace = "app.fiqhlab"
    compileSdk = 36

    defaultConfig {
        // ⚠️ معرّف المتجر دائم بعد النشر. ثُبِّت 2026-09-30 على com.ali.fiqhlab لأن app.fiqhlab محجوز في Play، ويبقى namespace كما هو.
        applicationId = "com.ali.fiqhlab"
        // ⛔ 24 لا 23: «الحماية التلقائية» في Play (مفعّلة على التطبيق) ترفض الحزمة دون 24 — الشوط 40029174298 (2026-10-23)
        minSdk = 24
        targetSdk = 36
        // 0.3.0 (6): هويّةٌ بصريّة جديدة (D-173) وتقليصُ الحجم بـR8 (D-174)؛ 0.2.2 (5) لم يُرفع.
        versionCode = 6
        versionName = "0.3.0"
        testInstrumentationRunner = "androidx.test.runner.AndroidJUnitRunner"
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

    // M6.9 / INV-07: مبدّل اللغة الداخلي يعمل بلا تنزيل موارد إضافية من Play.
    bundle {
        language { enableSplit = false }
    }

    // ⚖️ الخفّة (D-174): كان الإصدارُ يُشحن بلا R8 فيحمل 24 م.ب من dex خام (10.2 م.ب APK). التقليصُ
    //    والتحسينُ يحذفان ما لا يُستدعى من Compose والفوترة والمكتبات. ولا انعكاسَ في الشيفرة (المحلّل
    //    `engine.Json` يدويّ)، والنصوصُ المقروءة بالاسم محفوظةٌ في `res/raw/keep.xml`، وقواعدُ الفوترة
    //    تأتي مع مكتبتها؛ وأرقامُ الأسطر تبقى لقراءة تتبّع الأعطال (`proguard-rules.pro`).
    buildTypes {
        getByName("release") {
            isMinifyEnabled = true
            isShrinkResources = true
            proguardFiles(getDefaultProguardFile("proguard-android-optimize.txt"), "proguard-rules.pro")
        }
    }

    // MC.6: لقطاتٌ على JVM بـRobolectric — تحتاج موارد أندرويد في اختبار الوحدة.
    // ⛔ وRoborazzi **معطَّلٌ افتراضاً** (‏`captureRoboImage` لا تكتب شيئاً) حتى يُطلب صراحةً
    //    تسجيلٌ أو تحقّق — فسكوتُه كان يُوهم أن اللقطات تُلتقط وهي لا تُلتقط.
    //    `FIQHLAB_RECORD=1` يسجّل المرجعية **بعلم**، وبدونه **يُتحقَّق** منها فيسقط الفحصُ عند الفرق.
    testOptions {
        unitTests {
            isIncludeAndroidResources = true
            all {
                it.systemProperty("robolectric.graphicsMode", "NATIVE")
                val record = System.getenv("FIQHLAB_RECORD") == "1"
                it.systemProperty("roborazzi.test.record", record.toString())
                it.systemProperty("roborazzi.test.verify", (!record).toString())
                it.systemProperty("roborazzi.output.dir", rootDir.resolve("qa/screenshots").path)
                // ⛔ اسمُ الاختبار الساقط وسببُه في السجلّ نفسه: كان الشوط 36701214488 يقول «21 tests
                //    completed, 1 failed» ولا يقول أيّها، والتقريرُ HTML على المشغّل لا يُقرأ من الجلسة.
                it.testLogging {
                    events("failed")
                    exceptionFormat = org.gradle.api.tasks.testing.logging.TestExceptionFormat.FULL
                }
            }
        }
    }

    // الحزم المُصرَّفة تُضمَّن أصولاً (manifest.json + graph.jsonl)، وgraph.sqlite لأدوات المكتب فقط.
    sourceSets["main"].assets.directories.add(rootDir.resolve("packs").path)
    // ⛔ حزمةُ التطوير (dev والمعاينات) أصلٌ لـdebug وحده: كانت في packs/ فيُسقط الحارسُ كلَّ بناء إصدار
    //    ولو بُنيت الحزمة الحقيقية بجوارها (تدقيق Play 2026-09-30). الاختباراتُ واللقطاتُ تبقى عليها.
    sourceSets["debug"].assets.directories.add(rootDir.resolve("packs_dev").path)
    // و`chunks/` قطعُ التحديث عن بُعد: يجلبها `PackUpdater` إلى ملفّات التطبيق ولا يقرؤها من الأصول،
    // فتضمينُها نسخةٌ ثانيةٌ من الرسم (≈1.3MB) بلا قارئ (معيار الخفّة)
    androidResources { ignoreAssetsPattern = "!graph.sqlite:!.gitignore:!<dir>chunks" }

    compileOptions {
        // java.time مستخدمة في التطبيق، وتحتاج دعم المكتبة على Android 24 و25.
        isCoreLibraryDesugaringEnabled = true
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }
}

dependencies {
    coreLibraryDesugaring("com.android.tools:desugar_jdk_libs:2.1.5")
    implementation(project(":engine"))
    implementation(project(":plugins:faraid"))
    implementation(project(":plugins:zakat"))   // حاسبةُ الزكاة (§ك · D-199)
    val composeBom = platform("androidx.compose:compose-bom:2026.06.00")
    implementation(composeBom)
    implementation("androidx.compose.material3:material3")
    implementation("androidx.activity:activity-compose:1.13.0")
    // مثبّتة كما في «مصحفك» لتُحلّ من الكاش بلا شبكة
    implementation("androidx.lifecycle:lifecycle-runtime-compose:2.10.0")
    // ⛔ أُزيلت lifecycle-viewmodel-compose (2026-09-30): لا `viewModel()` في الشيفرة، ولا تسحبها مكتبةٌ أخرى.
    //    وتبقى runtime-compose مثبّتةً: تسحبها material3 وactivity بإصدارٍ أقدم، فرفعُها يغيّر المحلول.
    implementation("org.jetbrains.kotlinx:kotlinx-coroutines-android:1.10.2")
    testImplementation("junit:junit:4.13.2")   // اختبارات JVM لدوالّ التطبيق الخالصة
    // MC.6 · لقطاتُ الشاشة على JVM بلا محاكٍ ولا جهاز (‏`testDebugUnitTest` لا `androidTest`)
    testImplementation("org.robolectric:robolectric:4.16")
    testImplementation("androidx.test:core-ktx:1.7.0")
    testImplementation("androidx.test.ext:junit:1.3.0")
    testImplementation("io.github.takahirom.roborazzi:roborazzi:1.53.0")
    testImplementation("io.github.takahirom.roborazzi:roborazzi-compose:1.53.0")
    testImplementation(platform("androidx.compose:compose-bom:2026.06.00"))
    testImplementation("androidx.compose.ui:ui-test-junit4")
    debugImplementation("androidx.compose.ui:ui-test-manifest")
    androidTestImplementation("androidx.test.ext:junit:1.3.0")
    androidTestImplementation("androidx.test:runner:1.7.0")
    androidTestImplementation(platform("androidx.compose:compose-bom:2026.06.00"))
    androidTestImplementation("androidx.compose.ui:ui-test-junit4")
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
