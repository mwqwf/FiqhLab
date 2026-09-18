// المحرك كوتلن نقية على JVM الآن (D-015)، بلا أي واجهة Android أو JVM خاصة
// في الشيفرة، فيبقى نقله إلى Kotlin Multiplatform (commonMain) للويب نقلاً آلياً.
plugins {
    id("org.jetbrains.kotlin.jvm")
}

java {
    sourceCompatibility = JavaVersion.VERSION_17
    targetCompatibility = JavaVersion.VERSION_17
}

kotlin {
    compilerOptions {
        jvmTarget.set(org.jetbrains.kotlin.gradle.dsl.JvmTarget.JVM_17)
    }
}

dependencies {
    testImplementation("junit:junit:4.13.2")
}
