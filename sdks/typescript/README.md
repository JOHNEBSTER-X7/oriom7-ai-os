# @oriom7/sdk

TypeScript SDK starter for ORIOM7. Requires Node.js 18+ or a modern browser with `fetch`.

## Build
```bash
npm install
npm run build
```

## Usage
```ts
import { Oriom7Client } from "@oriom7/sdk";

const client = new Oriom7Client({ apiKey: process.env.ORIOM7_API_KEY! });
const results = await client.searchPrompts("customer support", { limit: 10 });
console.log(results.items);
```

The SDK never persists or prints API keys. Keep credentials in server-side environment variables; do not ship secret API keys in browser bundles. API access depends on account authentication, organisation plan, scopes and backend configuration. The prompt catalogue search endpoint requires a valid ORIOM7 identity and an appropriate API scope. This package is a source starter and is not published to npm.
