import { NextRequest, NextResponse } from "next/server";

type Context = { params: Promise<{ path: string[] }> };

export async function GET(request: NextRequest, context: Context) {
  const apiOrigin = process.env.ORIOM7_API_URL;
  if (!apiOrigin) return NextResponse.json({ error: "ORIOM7_API_URL is not configured." }, { status: 503 });
  const { path } = await context.params;
  const joined = path.join("/");
  let target: string | null = null;
  if (joined === "stats") target = "/v1/global-ai/stats";
  else if (joined === "entities") target = "/v1/global-ai/entities" + request.nextUrl.search;
  else {
    const match = joined.match(/^entities\/([a-z0-9-]{2,120})$/);
    if (match) target = "/v1/global-ai/entities/" + match[1];
  }
  if (!target) return NextResponse.json({ error: "Unknown global AI registry endpoint." }, { status: 404 });
  try {
    const upstream = await fetch(new URL(target, apiOrigin), {
      method: "GET", headers: { Accept: "application/json" }, cache: "no-store",
    });
    const payload = await upstream.json().catch(() => ({ error: "Invalid API response." }));
    return NextResponse.json(payload, { status: upstream.status });
  } catch {
    return NextResponse.json({ error: "ORIOM7 API is unavailable." }, { status: 502 });
  }
}
