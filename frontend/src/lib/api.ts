import { API_BASE } from "@/config/api";

export async function fetchWithAuth(url: string, options: RequestInit = {}) {
  const token = localStorage.getItem("subsync_token");
  const headers = new Headers(options.headers || {});

  if (token) {
    headers.set("Authorization", `Bearer ${token}`);
  }

  const fullUrl = url.startsWith("http") ? url : `${API_BASE}${url}`;
  
  const response = await fetch(fullUrl, {
    ...options,
    headers,
  });

  if (response.status === 401) {
    // Triggers global logout in AuthContext
    window.dispatchEvent(new Event("unauthorized"));
  }

  return response;
}

export type ApiRequestErrorKind =
  | "auth"
  | "authorization"
  | "notFound"
  | "validation"
  | "http"
  | "network";

export class ApiRequestError extends Error {
  constructor(
    message: string,
    readonly kind: ApiRequestErrorKind,
    readonly status?: number,
  ) {
    super(message);
    this.name = "ApiRequestError";
  }
}

export async function requestJsonWithAuth<TData>(
  url: string,
  options: RequestInit = {},
): Promise<TData> {
  let response: Response;
  try {
    response = await fetchWithAuth(url, options);
  } catch {
    throw new ApiRequestError(
      "Could not reach the server. Check your connection and try again.",
      "network",
    );
  }

  if (!response.ok) {
    const errorByStatus: Record<number, { kind: ApiRequestErrorKind; message: string }> = {
      401: { kind: "auth", message: "Your session has expired. Sign in again." },
      403: { kind: "authorization", message: "You are not allowed to change this subscription." },
      404: { kind: "notFound", message: "This subscription no longer exists or is not available to you." },
      422: { kind: "validation", message: "The subscription details are invalid. Review the form and try again." },
    };
    const mapped = errorByStatus[response.status] ?? {
      kind: "http" as const,
      message: `The server could not save this change (HTTP ${response.status}).`,
    };
    throw new ApiRequestError(mapped.message, mapped.kind, response.status);
  }

  if (response.status === 204) {
    return undefined as TData;
  }

  try {
    return (await response.json()) as TData;
  } catch {
    throw new ApiRequestError(
      "The server returned an invalid response. The change may not have been saved.",
      "http",
      response.status,
    );
  }
}

export type GraphQLRequestErrorKind =
  | "auth"
  | "authorization"
  | "graphql"
  | "http"
  | "network";

export class GraphQLRequestError extends Error {
  constructor(message: string, readonly kind: GraphQLRequestErrorKind) {
    super(message);
    this.name = "GraphQLRequestError";
  }
}

interface GraphQLErrorPayload {
  message?: unknown;
  extensions?: { code?: unknown };
}

interface GraphQLResponse<TData> {
  data?: TData | null;
  errors?: GraphQLErrorPayload[];
}

export async function requestGraphQL<TData>(
  query: string,
  variables: Record<string, unknown> = {},
): Promise<TData> {
  let response: Response;
  try {
    response = await fetchWithAuth(`${API_BASE}/graphql`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ query, variables }),
    });
  } catch {
    throw new GraphQLRequestError("Could not reach the GraphQL server.", "network");
  }

  if (response.status === 401) {
    throw new GraphQLRequestError("Your session has expired. Sign in again.", "auth");
  }
  if (response.status === 403) {
    throw new GraphQLRequestError("You are not allowed to perform this operation.", "authorization");
  }
  if (!response.ok) {
    throw new GraphQLRequestError(
      `GraphQL request failed with HTTP ${response.status}.`,
      "http",
    );
  }

  let payload: GraphQLResponse<TData>;
  try {
    const json: unknown = await response.json();
    if (typeof json !== "object" || json === null) {
      throw new Error("Invalid GraphQL response");
    }
    payload = json as GraphQLResponse<TData>;
  } catch {
    throw new GraphQLRequestError("The GraphQL server returned an invalid response.", "http");
  }

  if (Array.isArray(payload.errors) && payload.errors.length > 0) {
    const message = payload.errors
      .map((error) => typeof error.message === "string" ? error.message : "GraphQL operation failed")
      .join("; ");
    const codes = payload.errors.map((error) => error.extensions?.code);
    const kind = codes.some((code) => code === "FORBIDDEN" || code === "UNAUTHENTICATED")
      ? "authorization"
      : "graphql";
    throw new GraphQLRequestError(message, kind);
  }
  if (payload.data === undefined || payload.data === null) {
    throw new GraphQLRequestError("The GraphQL response did not contain data.", "http");
  }
  return payload.data;
}

export function parseJwt(token: string) {
  try {
    const base64Url = token.split('.')[1];
    const base64 = base64Url.replace(/-/g, '+').replace(/_/g, '/');
    const jsonPayload = decodeURIComponent(window.atob(base64).split('').map(function(c) {
        return '%' + ('00' + c.charCodeAt(0).toString(16)).slice(-2);
    }).join(''));

    return JSON.parse(jsonPayload);
  } catch (error) {
    return null;
  }
}
