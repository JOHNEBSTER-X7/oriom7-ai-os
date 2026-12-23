# ORIOM7 Web Application

Next.js, React and TypeScript application targeting Vercel.

## Run locally

```bash
npm install
cp .env.example .env.local
npm run dev
```

Set `ORIOM7_API_URL` to the FastAPI origin. The app uses same-origin Next.js route handlers to proxy accessibility profile requests. The API must receive the authenticated session or bearer token and must have trusted authentication middleware configured.

## Current UI

The first page contains an interactive accessibility preference screen with display, reading, interaction, content and sensory settings. It requires a signed-in session to persist account preferences. The page can still be used to explore settings without signing in, but the current settings are not stored locally between reloads.

The controls configure preferences; they do not themselves provide microphone capture, speech synthesis, switch-device support or full screen-reader certification. Those capabilities require the corresponding adapters and testing.

Keep provider credentials and orchestration logic server-side; never embed secrets in client bundles.


## Developer console

Open `/developer` after signing in with an identity recognised by the API. The page loads organisations from `/v1/enterprise/organisations` and uses same-origin proxy routes for developer and enterprise APIs. The organisation must have the relevant database migrations applied. API key creation and webhook management require owner/admin membership. Webhook endpoints are configuration-only until a secure dispatcher and worker are deployed.


## Interactive API explorer

The `/developer` dashboard includes a read-only API playground for the approved prompt catalogue search and developer plan catalogue. Enter an existing API key for a single request; the key is held in page memory only and is not written to local storage. Requests are sent through a same-origin Next.js proxy, which forwards the bearer credential to the FastAPI service. Do not paste production secrets into shared or untrusted devices.

## SDKs

- JavaScript starter: `sdks/javascript`
- Python starter: `sdks/python`
- TypeScript starter: `sdks/typescript`

The TypeScript package can be built with `npm install && npm run build` from `sdks/typescript`. SDK source is not yet published to a package registry or release-verified.
