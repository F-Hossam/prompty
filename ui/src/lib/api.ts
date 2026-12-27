export type Classification = {
  category: "billing" | "technical" | "account" | "general";
  summary: string;
};

const apiBaseURL = process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://localhost:8000";

export async function classifyEmail(body: string, signal: AbortSignal): Promise<Classification> {
  let response: Response;
  try {
    response = await fetch(`${apiBaseURL.replace(/\/+$/, "")}/email-classification`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ body }),
      signal,
    });
  } catch (error) {
    if (signal.aborted) throw error;
    throw new Error("Could not reach the classification service. Please try again.");
  }

  const data: unknown = await response.json().catch(() => null);
  if (!response.ok) {
    const detail = data && typeof data === "object" && "detail" in data ? data.detail : null;
    throw new Error(typeof detail === "string" ? detail : response.status === 422
      ? "Enter an email between 1 and 20,000 characters."
      : "Classification failed. Please try again.");
  }
  if (!data || typeof data !== "object" || !("category" in data) || !("summary" in data)
    || !["billing", "technical", "account", "general"].includes(String(data.category))
    || typeof data.summary !== "string" || !data.summary.trim()) {
    throw new Error("The service returned an invalid classification. Please try again.");
  }
  return { category: data.category as Classification["category"], summary: data.summary };
}
