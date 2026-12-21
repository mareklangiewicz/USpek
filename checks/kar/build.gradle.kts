plugins {
  kotlin("multiplatform") version "2.5.0"
}

val stagedVersion = providers.gradleProperty("karCheckVersion").get()
val stagedRepo = providers.gradleProperty("karCheckRepo").get()

repositories {
  exclusiveContent {
    forRepository {
      maven {
        url = uri(stagedRepo)
        metadataSources { gradleMetadata() }
      }
    }
    filter { includeGroup("pl.mareklangiewicz") }
  }
  mavenCentral()
}

kotlin {
  jvm()
  js { nodejs() }
  linuxX64()

  sourceSets.jvmMain.dependencies {
    implementation("pl.mareklangiewicz:uspekx-junit4:$stagedVersion")
    implementation("pl.mareklangiewicz:uspekx-junit5:$stagedVersion")
    implementation("junit:junit:4.13.2")
    implementation("org.junit.jupiter:junit-jupiter-api:6.1.3")
  }
  sourceSets.commonMain.dependencies {
    implementation("pl.mareklangiewicz:uspekx:$stagedVersion")
  }
}
