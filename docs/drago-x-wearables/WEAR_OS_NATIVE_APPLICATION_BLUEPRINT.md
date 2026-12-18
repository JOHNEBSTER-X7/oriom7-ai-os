# DRAGO X PROTOCOL — Wear OS Native Application Blueprint

**Platform decision:** Wear OS first.
**Implementation status:** Native starter scaffold committed; build and emulator validation remain outstanding.
**Product:** DRAGO X PROTOCOL Smart Watch Collection.
**Intelligence layer:** ORIOM7.

## 1. Platform and engineering decisions

- Native watch application: Kotlin.
- UI: Jetpack Compose for Wear OS and Wear OS Material components.
- Navigation: Wear OS navigation with shallow, glanceable flows.
- Architecture target: MVVM with repositories and use cases; unidirectional UI state.
- Network target: HTTPS to ORIOM7/DRAGO X APIs using short-lived, scoped credentials.
- Phone/watch communication: Wearable Data Layer API for paired Android devices only.
- Local preferences target: DataStore. Structured cache: Room only when a reviewed use case requires it.
- Deferred sync target: WorkManager. User-initiated long-running activity: foreground service plus Ongoing Activity where applicable.
- Fitness: Health Services APIs for supported health/exercise experiences.
- Backend remains the existing ORIOM7 FastAPI service and approved DRAGO X domain services.

Compose for Wear OS is the recommended UI toolkit. The watch experience must be designed around seconds-long tasks rather than porting the web application to a small screen.

## 2. Current native scaffold

A first native project scaffold now exists at `apps/wear-os/`:
- Standalone Gradle project with an Android app module.
- Kotlin launcher activity using Jetpack Compose for Wear OS.
- Initial glanceable home screen for ORIOM7, treasury and FX/trade concepts.
- UI labels itself as a prototype and demo mode.

**Validation status:** The files have been committed, but no Android SDK/Gradle build, emulator launch, physical-watch test or CI build has yet been run. Dependency/plugin compatibility must be confirmed in Android Studio before treating the scaffold as build-verified.

**Not implemented:** Authentication, backend connectivity, ORIOM7 API calls, live account/treasury/FX/trade data, Data Layer pairing, health permissions, watch complications, tiles, notifications, wallet functions or financial actions. The visible cards are static placeholders and their click handlers are intentionally inert.

## 3. Device and connectivity model

Use a hybrid model:
- Essential, non-sensitive app shell and selected user preferences remain available on the watch.
- Live business data is fetched from approved cloud APIs over HTTPS.
- The paired Android phone can assist with setup and synchronisation.
- The Wearable Data Layer API is used only for watch-to-Android-phone communication and small state transfers; it is not a general internet transport.
- For watches paired with iOS, the Data Layer API is unavailable. A future iOS companion must use the cloud API path directly when network connectivity is available.

Do not place long-lived bearer tokens, refresh tokens, wallet keys, payment credentials or full financial records in Data Layer payloads or watch storage. Prefer a short-lived, revocable, device-bound session established through a reviewed authentication flow.

## 4. Native watch information architecture

### Primary app navigation
1. Home — time, connection state, priority alerts.
2. ORIOM7 — concise general questions and source-grounded answers when retrieval is authorised.
3. Treasury — read-only balance/liquidity summary with source and freshness.
4. FX — timestamped quote with rate type and provider.
5. Trade — purchase-order, shipment and escrow status.
6. Activity — personal fitness summary and user-selected goals.
7. Settings — privacy, notifications, pairing, accessibility and sign out.

### Wear OS surfaces
- Complication: one high-value, user-selected glanceable item, such as an unread priority alert or connection status. Avoid continuously exposing sensitive balances on the watch face.
- Tile: quick summary of selected treasury/FX/trade status.
- Notification: contextual priority alerts, such as a shipment event or payment status change, without exposing unnecessary sensitive data.
- App: full watch interaction for short tasks.
- Companion phone: detailed financial records, document contents, account administration and security-sensitive workflows.

The app should keep navigation shallow and optimise all critical tasks for a few seconds of interaction. Use notifications for contextual high-value events, tiles for predictable quick access, and complications for a single glanceable item.

## 5. Initial MVP scope

### Release 0 — Native foundation
- Kotlin/Compose Wear OS project.
- App shell, navigation, design system and accessibility.
- Emulator build and automated UI/unit tests.
- API client abstraction, error states and offline/unknown states.
- No real account data.

### Release 1 — ORIOM7 wearable
- General assistant requests routed through the existing bounded wearable assistant endpoint.
- Search requests routed through the existing wearable search endpoint.
- Typed input first; evaluate native voice input after privacy and permission design.
- Compact response presentation, citations where available, retry and cancel.
- No private memory, tool execution or financial actions.

### Release 2 — Read-only business intelligence
- Connect one approved authoritative service at a time.
- Begin with FX quote or a non-sensitive business overview after API owner, data contract and access controls are confirmed.
- Add source identity, timestamp, freshness state and tenant/resource authorisation.
- Test cross-tenant denial and stale/offline states.

### Release 3 — Treasury and trade summaries
- Read-only treasury summary.
- Payment and escrow status.
- Purchase orders and shipment tracking.
- Notification preferences and secure companion handoff.
- Each domain requires its own approved source contract and audit controls.

### Release 4 — Health and differentiated fitness
- Health Services integration on supported devices.
- User-consented exercise and activity experiences.
- Fitness data kept separate from business/financial authorisation.
- A proprietary DRAGO X fitness experience can be designed after hardware sensor availability and target OEM capabilities are verified.

## 6. Security and privacy requirements

- Authenticate using a trusted identity provider; never accept a user or tenant ID from an untrusted client field.
- Use short-lived credentials, revocation and device/session management.
- Keep business data read-only in the first releases.
- Mask account identifiers and beneficiary details.
- Do not store payment instructions, wallet signing keys, recovery phrases or credentials on the watch.
- Require companion-app re-authentication for sensitive records.
- No payment initiation, approval, escrow release, FX execution, wallet signing or beneficiary changes from the watch.
- No model-generated action execution.
- Do not send private records to ORIOM7 unless the user is authorised and the retrieval path is tenant-scoped.
- Log access and security events without logging secrets or unnecessary personal data.
- Provide explicit permission, microphone and health-data controls.

## 7. Native project structure

```text
apps/
  wear-os/
    app/
      src/main/
        java/com/dragoxprotocol/wear/
          MainActivity.kt
          navigation/
          ui/
            home/
            assistant/
            treasury/
            fx/
            trade/
            activity/
            settings/
          data/
            api/
            auth/
            local/
            repository/
          domain/
            model/
            usecase/
          sync/
          notifications/
          health/
      src/test/
      src/androidTest/
    build.gradle.kts
    settings.gradle.kts
```

The current scaffold is intentionally smaller than this target structure. Feature packages are to be introduced as their corresponding functionality is implemented.

## 8. Backend contracts to consume

Existing feature-branch endpoints:
- `POST /v1/wearable/assistant` — general AI only; no retrieval, memory, tools or actions.
- `POST /v1/wearable/search` — authenticated owned-index search with compact source-linked results.

Proposed but not implemented:
- `GET /v1/wearable/business/overview`
- `GET /v1/wearable/treasury/summary`
- `GET /v1/wearable/fx/quotes`
- `GET /v1/wearable/payments/{payment_id}/status`
- `GET /v1/wearable/escrows/{escrow_id}/status`
- `GET /v1/wearable/orders/{order_id}/summary`
- `GET /v1/wearable/shipments/{shipment_id}/tracking`

The native client must not call proposed endpoints until the corresponding backend implementation, source integration, authentication, tenant isolation and tests exist.

## 9. Acceptance criteria for the first native milestone

- Project opens and builds in a current stable Android Studio installation with the selected Wear OS emulator image.
- App launches and renders the primary home experience.
- No production credentials or secrets are committed.
- API errors, no network, stale data and unauthenticated states are handled explicitly before any live API integration.
- Assistant and search requests use the existing server contracts and do not persist prompts or responses unless a separately approved retention design exists.
- Accessibility, touch target, text scaling and ambient-mode behaviour are tested.
- Battery/network use is measured; no aggressive polling or always-on network loop.
- CI builds the native app and runs unit tests before any release candidate.

## 10. Decisions still needed

- Companion phone launch scope: Android first, or Android and iOS together.
- First real business data source and API owner.
- First Wear OS test device/OEM and hardware sensor profile.
- App identity, signing ownership and Play Console release account.
- Whether the first pilot uses emulator-only testing or physical watch hardware.

## 11. Official Android references

- Create and run a Wear OS app: https://developer.android.com/training/wearables/get-started/creating
- Wear OS principles and surfaces: https://developer.android.com/training/wearables/principles
- Wear OS UI: https://developer.android.com/training/wearables/user-interfaces
- Data Layer API: https://developer.android.com/training/wearables/data/overview
- Health Services: https://developer.android.com/health-and-fitness/health-services
- Power and battery: https://developer.android.com/training/wearables/apps/power
