pluginManagement {
    repositories {
        google()
        mavenCentral()
        gradlePluginPortal()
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
include(":app")
