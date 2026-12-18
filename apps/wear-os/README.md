# DRAGO X PROTOCOL — Wear OS app

**Status:** Native starter scaffold with navigable ORIOM7 UI previews; not a production application.
**Package:** `com.dragoxprotocol.wear`
**Stack:** Kotlin, Android Gradle Plugin, Jetpack Compose for Wear OS.

## Run locally

Open this directory in Android Studio, install the Android SDK platform/build tools for API 35, then sync Gradle and run the `:app` configuration on a Wear OS emulator. The repository CI workflow uses Gradle 8.9 directly; a Gradle wrapper has not yet been committed.

## Current scope

- Native Wear OS launcher activity and Compose-based command-centre screen.
- Navigable ORIOM7 Assistant and ORIOM7 Search preview screens.
- Search screen accepts local typed input (maximum 160 characters) but does not submit it.
- Clearly labelled demo/prototype content.
- No account login, backend connection, ORIOM7 API call, live treasury/FX data, health permissions, wallet, payment, escrow or trade execution.
- Demo actions do not perform network or financial operations.

## Build automation

`.github/workflows/wear-os-android.yml` is configured to compile the debug APK and run unit tests when matching changes are pushed or a pull request is updated. A successful workflow run has not yet been observed, so compilation is not yet verified.

## Next engineering gates

1. Verify Gradle/plugin/dependency compatibility in CI and Android Studio.
2. Add native UI/unit tests and an emulator smoke test.
3. Implement reviewed authentication and tenant-scoped read-only ORIOM7 integration.
4. Add one approved business-data provider only after API ownership, data contracts, privacy and security review.
5. Add Health Services only after the fitness experience and permissions are specified.

Do not present this scaffold as a functioning commercial smartwatch or connected financial service.
