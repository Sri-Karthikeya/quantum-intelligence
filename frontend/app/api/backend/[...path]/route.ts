export const runtime = "nodejs";
export const dynamic = "force-dynamic";

type RouteContext = { params: Promise<{ path: string[] }> };

function isAllowedFrontendOrigin(origin: string): boolean {
  try {
    const url = new URL(origin);
    if (url.origin !== origin || url.username || url.password || url.pathname !== "/" || url.search || url.hash) return false;

    const isLoopback = url.protocol === "http:" && ["localhost", "127.0.0.1"].includes(url.hostname);
    if (isLoopback) return true;

    const configuredOrigins = (process.env.FRONTEND_ALLOWED_ORIGINS || "")
      .split(",")
      .map((value) => value.trim())
      .filter(Boolean);

    return configuredOrigins.some((configuredOrigin) => {
      try {
        const configuredUrl = new URL(configuredOrigin);
        const isSecureOrigin = configuredUrl.protocol === "https:";
        const isConfiguredLoopback = configuredUrl.protocol === "http:" &&
          ["localhost", "127.0.0.1"].includes(configuredUrl.hostname);
        return configuredUrl.origin === configuredOrigin &&
          !configuredUrl.username && !configuredUrl.password &&
          configuredUrl.pathname === "/" && !configuredUrl.search && !configuredUrl.hash &&
          (isSecureOrigin || isConfiguredLoopback) && configuredUrl.origin === origin;
      } catch {
        return false;
      }
    });
  } catch {
    return false;
  }
}

async function proxy(request: Request, context: RouteContext): Promise<Response> {
  const origin = request.headers.get("origin");
  if ((origin && !isAllowedFrontendOrigin(origin)) || request.headers.get("sec-fetch-site") === "cross-site") {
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
