pluginManagement {
    repositories {
        google()
        mavenCentral()
        gradlePluginPortal()
    }
    // إصدارات الإضافات هنا لا في build.gradle.kts، فلا يُحلّ AGP إلا إذا طلبه مشروع فعلاً
    // (‏`apply false` في الجذر كان يُنزّله دائماً، فيتعذّر بناء المحرك حيث لا وصول إلى google()).
    plugins {
        id("com.android.application") version "9.3.1"
        id("org.jetbrains.kotlin.plugin.compose") version "2.2.20"
        id("org.jetbrains.kotlin.jvm") version "2.2.20"
        id("org.jetbrains.kotlin.android") version "2.2.20"
    }
}

dependencyResolutionManagement {
    repositoriesMode.set(RepositoriesMode.FAIL_ON_PROJECT_REPOS)
    repositories {
        google()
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
