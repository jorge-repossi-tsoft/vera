/** Cuerpo JSON de una respuesta de la API local. */
export type ApiPayload = Record<string, any>;

/** Lee la respuesta como JSON y, si no lo es, explica qué devolvió la API. */
export async function readApiPayload(response: Response): Promise<ApiPayload> {
  const body = await response.text();
  try {
    return JSON.parse(body) as ApiPayload;
  } catch {
    throw new Error(
      response.ok
        ? "La API devolvió una respuesta inválida."
        : `La API respondió HTTP ${response.status} sin un error JSON.`,
    );
  }
}

/** Envía un cuerpo JSON con el método indicado. */
export function sendJson(
  method: "POST" | "DELETE",
  url: string,
  body: unknown,
): Promise<Response> {
  return fetch(url, {
    method,
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
}

export function postJson(url: string, body: unknown): Promise<Response> {
  return sendJson("POST", url, body);
}
