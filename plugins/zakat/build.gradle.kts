// إضافة حزمة الزكاة (MZ · §ك من PLAN_FIQH_MUSHAFAK): منطق الباب في حزمته لا في المحرك (INV-05).
// كوتلن نقية على JVM كالمحرك وحزمة المواريث (D-015)، فتُنقل إلى commonMain آلياً عند M14.
// ⛔ لا تعتمد على `:plugins:faraid`: كلُّ حزمةٍ مستقلّةٌ بحسابها (والكسرُ هنا نسخةٌ خاصّةٌ بها).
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

// اختبارُ التصدير (`DifferentialExportTest`) يقرأ المسائلَ المولَّدة والذهبيّة ويكتب ناتجه للمقارنة التفاضليّة
// في المصنع (`zakat_diff compare`). يُعلَن مدخلاً ومخرجاً كي لا يُتخطّى «محدَّثاً» وقد تغيّرت المسائل أو حُذف الناتج.
// وحارسُ INV-05 (`EngineIsolationTest`) يقرأ مصدرَ المحرّك، فيُعلَن مدخلاً كذلك.
tasks.named<Test>("test") {
    inputs.file(rootProject.file("qa/fixtures/zakat_diff/problems.jsonl"))
    inputs.file(rootProject.file("qa/fixtures/zakat_golden/cases.jsonl"))
    inputs.dir(rootProject.file("engine/src"))
    inputs.file(rootProject.file("engine/build.gradle.kts"))
    outputs.file(layout.buildDirectory.file("zakat_diff/kotlin.jsonl"))
    outputs.file(layout.buildDirectory.file("zakat_diff/umlat.jsonl"))
}
