pluginManagement {
    val agp = "9.3.1"
    val kotlinVer = "2.2.20"
    repositories {
        mavenCentral {
            // ⛔ Maven Central أوّلاً ومجموعاتُ أندرويد مستثناةٌ منه، وGoogle ثانياً بلا قيد (D-110).
            //    كان قيدُ Google بقائمة مجموعاتٍ (D-095) يُسقط بناء `:app` لأن Play Billing يجرّ
            //    `com.google.firebase:firebase-encoders` وهو في Google وحده (الشوط 36688378348)؛
            //    وبهذا الترتيب لا تُسأل Google عن اعتماديات Central أصلاً فلا يُسقطها 403 الحاوية،
            //    ولا تُنسى مجموعةٌ يحتاجها التطبيق، ولا تُحلّ مجموعاتُ أندرويد من Central.
            content {
                excludeGroupByRegex("com\\.android.*")
                excludeGroupByRegex("androidx.*")
                excludeGroupByRegex("com\\.google\\.android.*")
                excludeGroupByRegex("com\\.google\\.firebase.*")
                excludeGroup("com.google.testing.platform")
            }
        }
        google()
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
        mavenCentral {
            // ⛔ Maven Central أوّلاً ومجموعاتُ أندرويد مستثناةٌ منه، وGoogle ثانياً بلا قيد (D-110).
            //    كان قيدُ Google بقائمة مجموعاتٍ (D-095) يُسقط بناء `:app` لأن Play Billing يجرّ
            //    `com.google.firebase:firebase-encoders` وهو في Google وحده (الشوط 36688378348)؛
            //    وبهذا الترتيب لا تُسأل Google عن اعتماديات Central أصلاً فلا يُسقطها 403 الحاوية،
            //    ولا تُنسى مجموعةٌ يحتاجها التطبيق، ولا تُحلّ مجموعاتُ أندرويد من Central.
            content {
                excludeGroupByRegex("com\\.android.*")
                excludeGroupByRegex("androidx.*")
                excludeGroupByRegex("com\\.google\\.android.*")
                excludeGroupByRegex("com\\.google\\.firebase.*")
                excludeGroup("com.google.testing.platform")
            }
        }
        google()
    }
}

rootProject.name = "fiqhlab"
// :engine — FiqhLab Engine: كوتلن نقية بلا Android (INV-05). انظر docs/ARCHITECTURE.md.
include(":engine")
// :plugins:faraid — إضافة حزمة المواريث (M5.1): منطق الباب في حزمته (INV-05).
include(":plugins:faraid")
// :plugins:zakat — إضافة حزمة الزكاة (MZ · §ك): المحرّك الحسابيّ وجداولُه وأوجهُ الخلاف في حزمته (INV-05).
include(":plugins:zakat")
// :app يُستثنى بـ-Pfiqhlab.android=off (بيئة بلا SDK أندرويد، كالجلسات السحابية)،
// فيبقى المحرك مبنيّاً ومُختبَراً حيث لا يمكن بناء التطبيق.
if ((providers.gradleProperty("fiqhlab.android").orNull ?: "on") != "off") {
    include(":app")
}
