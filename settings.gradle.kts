pluginManagement {
    val agp = "9.3.1"
    val kotlinVer = "2.2.20"
    repositories {
        google {
            // ⛔ مستودعُ Google لمجموعات أندرويد وحدها: كان يُسأل أوّلاً عن كلّ شيء، فإذا ردّ
            //    `dl.google.com` بـ403 (حاويةٌ محجوبٌ عنها — قيس 2026-09-29) سقط حلُّ
            //    `kotlinx-coroutines` وغيرِه وهو في Maven Central؛ فـ403 عند Gradle فشلٌ لا «غياب».
            content {
                includeGroupByRegex("com\\.android.*")
                includeGroupByRegex("androidx.*")
                includeGroupByRegex("com\\.google\\.android.*")
                includeGroup("com.google.testing.platform")
            }
        }
        mavenCentral()
        gradlePluginPortal()
    }
    // إصدارات الإضافات هنا لا في build.gradle.kts، فلا يُحلّ AGP إلا إذا طلبه مشروع فعلاً
    // (‏`apply false` في الجذر كان يُنزّله دائماً، فيتعذّر بناء المحرك حيث لا وصول إلى google()).
    plugins {
        id("com.android.application") version agp
        id("org.jetbrains.kotlin.plugin.compose") version kotlinVer
        id("org.jetbrains.kotlin.jvm") version kotlinVer
        id("org.jetbrains.kotlin.android") version kotlinVer
    }
    // ⛔ AGP 9 **لا يَنشر علامةَ الإضافة** (`com.android.application.gradle.plugin`) على
    //    مستودع Google: قيس 2026-09-20 فردّت 404 لـ9.3.1 و9.4.1، وردّت بوّابةُ الإضافات
    //    لا شيء — بينما `com.android.tools.build:gradle:9.3.1` **منشورٌ فعلاً**. فكان
    //    البناءُ ينجح على جهاز المالك وحده لأن العلامة في كاشه، ويسقط في كل بيئةٍ نظيفة بـ
    //    `Plugin [id: 'com.android.application', version: '9.3.1'] was not found`
    //    (الشوط 35513849138). فيُربط المعرّفُ بالأداة الحقيقية — ويبقى البناءُ المحليّ
    //    بلا شبكةٍ كما هو لأن الأداة نفسَها في الكاش.
    resolutionStrategy {
        eachPlugin {
            if (requested.id.id.startsWith("com.android")) {
                // ⚠️ `requested.version` يأتي **فارغاً** هنا لأن الإصدار مُعلَنٌ في `plugins{}`
                //    أعلاه لا في نداء التطبيق (فيصير `...:gradle:null`) — فيُثبَّت بالمتغيّر.
                useModule("com.android.tools.build:gradle:$agp")
            }
        }
    }
}

dependencyResolutionManagement {
    repositoriesMode.set(RepositoriesMode.FAIL_ON_PROJECT_REPOS)
    repositories {
        google {
            // ⛔ مستودعُ Google لمجموعات أندرويد وحدها: كان يُسأل أوّلاً عن كلّ شيء، فإذا ردّ
            //    `dl.google.com` بـ403 (حاويةٌ محجوبٌ عنها — قيس 2026-09-29) سقط حلُّ
            //    `kotlinx-coroutines` وغيرِه وهو في Maven Central؛ فـ403 عند Gradle فشلٌ لا «غياب».
            content {
                includeGroupByRegex("com\\.android.*")
                includeGroupByRegex("androidx.*")
                includeGroupByRegex("com\\.google\\.android.*")
                includeGroup("com.google.testing.platform")
            }
        }
        mavenCentral()
    }
}

rootProject.name = "fiqhlab"
// :engine — FiqhLab Engine: كوتلن نقية بلا Android (INV-05). انظر docs/ARCHITECTURE.md.
include(":engine")
// :plugins:faraid — إضافة حزمة المواريث (M5.1): منطق الباب في حزمته (INV-05).
include(":plugins:faraid")
// :app يُستثنى بـ-Pfiqhlab.android=off (بيئة بلا SDK أندرويد، كالجلسات السحابية)،
// فيبقى المحرك مبنيّاً ومُختبَراً حيث لا يمكن بناء التطبيق.
if ((providers.gradleProperty("fiqhlab.android").orNull ?: "on") != "off") {
    include(":app")
}
