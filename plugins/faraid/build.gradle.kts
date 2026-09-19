// إضافة حزمة المواريث (M5.1): منطق الباب في حزمته لا في المحرك (INV-05).
// كوتلن نقية على JVM كالمحرك (D-015)، فتُنقل إلى commonMain آلياً عند M14.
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
    implementation(project(":engine"))
    testImplementation(project(":engine"))
    testImplementation("junit:junit:4.13.2")
}
