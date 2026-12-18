# DRAGO X PROTOCOL — Wear OS app

**Status:** Native starter scaffold; not a production application.
**Package:** `com.dragoxprotocol.wear`
**Stack:** Kotlin, Android Gradle Plugin, Jetpack Compose for Wear OS.

## Run locally

Open this directory in Android Studio, install the Android SDK platform/build tools for API 35, then sync Gradle and run the `:app` configuration on a Wear OS emulator.

## Current scope

- Native Wear OS launcher activity and Compose-based glanceable home screen.
- Clearly labelled demo/prototype content.
- No account login, backend connection, ORIOM7 API call, live treasury/FX data, health permissions, wallet, payment, escrow or trade execution.
- Placeholder click handlers are intentionally inert.

## Next engineering gates

1. Add a supported Gradle wrapper and verify dependency/plugin versions in Android Studio CI.
2. Add UI/unit tests and emulator smoke tests.
3. Implement reviewed authentication and tenant-scoped read-only ORIOM7 integration.
4. Add one approved business-data provider only after API ownership, data contracts, privacy and security review.
5. Add Health Services only after the fitness experience and permissions are specified.

Do not present this scaffold as a functioning commercial smartwatch or connected financial service.
