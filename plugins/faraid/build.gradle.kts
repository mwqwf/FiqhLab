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

// MW.4: اختبارُ التصدير (`DifferentialExportTest`) يقرأ المسائلَ المولَّدة والذهبية ويكتب ناتجه للمقارنة
// التفاضلية في المصنع. يُعلَن مدخلاً ومخرجاً كي لا يُتخطّى الاختبارُ «محدَّثاً» وقد تغيّرت المسائل أو حُذف الناتج.
tasks.named<Test>("test") {
    inputs.file(rootProject.file("qa/fixtures/faraid_diff/problems.jsonl"))
    inputs.file(rootProject.file("qa/fixtures/faraid_diff/munasakhat.jsonl"))
    inputs.file(rootProject.file("qa/fixtures/faraid_golden/cases.jsonl"))
    outputs.file(layout.buildDirectory.file("faraid_diff/kotlin.jsonl"))
    outputs.file(layout.buildDirectory.file("faraid_diff/kotlin_munasakhat.jsonl"))
}
