import { NextRequest, NextResponse } from "next/server";

const apiOrigin = process.env.ORIOM7_API_URL;

async function forward(request: NextRequest, context: { params: Promise<{ path: string[] }> }) {
  if (!apiOrigin) return NextResponse.json({ error: "ORIOM7_API_URL is not configured." }, { status: 503 });
  const { path } = await context.params;
  if (!path?.length || path.some(part => part === "." || part === "..")) {
    return NextResponse.json({ error: "Invalid API path." }, { status: 400 });
  }
  const namespace = path[0] === "enterprise" ? "enterprise" : path[0] === "catalogue" ? "prompt-catalogue" : path[0] === "oauth" ? "oauth" : path[0] === "global-scale" ? "global-scale" : path[0] === "ai-economics" ? "ai-economics" : path[0] === "agents" ? "agents" : path[0] === "mcp" ? "mcp" : path[0] === "connectors" ? "connectors" : path[0] === "technology-intelligence" ? "technology-intelligence" : path[0] === "patent-intelligence" ? "patent-intelligence" : "developer";
  const resourcePath = namespace === "enterprise" || namespace === "prompt-catalogue" || namespace === "oauth" || namespace === "ai-economics" || namespace === "agents" || namespace === "mcp" || namespace === "connectors" || namespace === "technology-intelligence" || namespace === "patent-intelligence" ? path.slice(1) : namespace === "global-scale" ? path.slice(1) : path;
  if (!resourcePath.length) return NextResponse.json({ error: "Invalid API path." }, { status: 400 });
  const upstreamPath = "/v1/" + namespace + "/" + resourcePath.map(part => encodeURIComponent(part)).join("/");
  const target = new URL(upstreamPath, apiOrigin);
  target.search = request.nextUrl.search;
  const headers = new Headers({ Accept: "application/json" });
  for (const name of ["cookie", "authorization", "content-type"]) {
    const value = request.headers.get(name);
    if (value) headers.set(name, value);
  }
  const method = request.method;
  const body = ["GET", "HEAD"].includes(method) ? undefined : await request.text();
  try {
    const upstream = await fetch(target, { method, headers, body, cache: "no-store", redirect: "manual" });
    const raw = await upstream.text();
    return new NextResponse(raw, { status: upstream.status,
      headers: { "content-type": upstream.headers.get("content-type") || "application/json",
        "cache-control": "no-store" } });
  } catch {
    return NextResponse.json({ error: "ORIOM7 API is unavailable." }, { status: 502 });
  }
}
export const GET = forward;
export const POST = forward;
export const PATCH = forward;
export const DELETE = forward;
