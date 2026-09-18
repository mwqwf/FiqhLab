// هيكل التطبيق فقط في M0؛ الواجهة (Compose) تدخل في M6.
plugins {
    id("com.android.application")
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
        versionName = "0.0.1"
    }

    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }
}

dependencies {
    implementation(project(":engine"))
}
