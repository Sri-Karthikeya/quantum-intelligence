export const runtime = "nodejs";
export const dynamic = "force-dynamic";

type RouteContext = { params: Promise<{ path: string[] }> };

function isLocalFrontendOrigin(origin: string): boolean {
  try {
    const url = new URL(origin);
    return url.protocol === "http:" && ["localhost", "127.0.0.1"].includes(url.hostname);
  } catch {
    return false;
  }
}

async function proxy(request: Request, context: RouteContext): Promise<Response> {
  const origin = request.headers.get("origin");
  if ((origin && !isLocalFrontendOrigin(origin)) || request.headers.get("sec-fetch-site") === "cross-site") {
    return Response.json({ detail: "Cross-origin requests are not allowed" }, { status: 403 });
  }

  const baseUrl = process.env.BACKEND_API_URL?.replace(/\/+$/, "");
  const apiKey = process.env.BACKEND_API_KEY;
  if (!baseUrl || !apiKey) {
    return Response.json({ detail: "Remote backend proxy is not configured" }, { status: 503 });
  }

  try {
    const { path } = await context.params;
    const target = `${baseUrl}/${path.map(encodeURIComponent).join("/")}${new URL(request.url).search}`;
    const headers = new Headers({
      Authorization: `Bearer ${apiKey}`,
      Accept: request.headers.get("accept") || "application/json",
    });
    const contentType = request.headers.get("content-type");
    if (contentType) headers.set("Content-Type", contentType);
    const body = request.method === "GET" || request.method === "HEAD" ? undefined : await request.arrayBuffer();
    const upstream = await fetch(target, {
      method: request.method,
      headers,
      body,
      cache: "no-store",
      redirect: "manual",
    });
    const responseHeaders = new Headers();
    for (const name of ["content-type", "cache-control", "x-accel-buffering", "retry-after"]) {
      const value = upstream.headers.get(name);
      if (value) responseHeaders.set(name, value);
    }
    return new Response(upstream.body, { status: upstream.status, headers: responseHeaders });
  } catch {
    return Response.json({ detail: "Could not reach the configured Hugging Face Space API" }, { status: 502 });
  }
}

export const GET = proxy;
export const POST = proxy;
