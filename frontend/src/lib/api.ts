import {
  AnalysisResponse,
  CapacityResponse,
  ExtractResponse,
  HealthResponse,
} from "@/types";

const API_BASE_URL =
  process.env.NEXT_PUBLIC_API_URL?.replace(/\/+$/, "") || "http://localhost:8000";

export class ApiError extends Error {
  status: number;

  constructor(message: string, status = 500) {
    super(message);
    this.name = "ApiError";
    this.status = status;
  }
}

async function responseErrorMessage(response: Response, fallback: string): Promise<string> {
  try {
    const data: unknown = await response.json();
    if (typeof data === "object" && data !== null && "detail" in data) {
      const detail = data.detail;
      if (typeof detail === "string") return detail;
      if (detail !== undefined) return JSON.stringify(detail);
    }
  } catch {
    return fallback;
  }
  return fallback;
}

export async function checkHealth(): Promise<HealthResponse> {
  try {
    const response = await fetch(`${API_BASE_URL}/api/health`, {
      method: "GET",
      cache: "no-store",
      headers: { Accept: "application/json" },
    });
    if (!response.ok) {
      throw new ApiError(`Health check returned status ${response.status}`, response.status);
    }
    return await response.json();
  } catch (error: unknown) {
    if (error instanceof ApiError) throw error;
    throw new ApiError(error instanceof Error ? error.message : "Failed to connect to backend server", 0);
  }
}

export async function estimateCapacity(
  file: File,
  payload?: { message?: string; payloadFile?: File; password?: string },
): Promise<CapacityResponse> {
  const formData = new FormData();
  formData.append("file", file);
  if (payload?.message) formData.append("message", payload.message);
  if (payload?.payloadFile) formData.append("payload_file", payload.payloadFile);
  if (payload?.password) formData.append("is_encrypted", "true");

  try {
    const response = await fetch(`${API_BASE_URL}/api/steganography/capacity`, {
      method: "POST",
      body: formData,
    });
    if (!response.ok) {
      const message = await responseErrorMessage(response, `Server error (${response.status})`);
      throw new ApiError(message, response.status);
    }
    return await response.json();
  } catch (error: unknown) {
    if (error instanceof ApiError) throw error;
    throw new ApiError(error instanceof Error ? error.message : "Network failure estimating image capacity");
  }
}

export async function embedSecretMessage(
  file: File,
  payload: string | File,
  password?: string,
): Promise<{ blob: Blob; filename: string }> {
  const formData = new FormData();
  formData.append("file", file);
  if (typeof payload === "string") {
    formData.append("message", payload);
  } else {
    formData.append("payload_file", payload);
  }
  if (password) formData.append("password", password);

  try {
    const response = await fetch(`${API_BASE_URL}/api/steganography/embed`, {
      method: "POST",
      body: formData,
    });
    if (!response.ok) {
      const message = await responseErrorMessage(response, `Failed to embed message (${response.status})`);
      throw new ApiError(message, response.status);
    }

    const blob = await response.blob();
    const disposition = response.headers.get("content-disposition");
    let filename = `stego_${file.name.replace(/\.[^/.]+$/, "")}.png`;
    if (disposition?.includes("filename=")) {
      const match = disposition.match(/filename="?([^"]+)"?/);
      if (match?.[1]) filename = match[1];
    }
    return { blob, filename };
  } catch (error: unknown) {
    if (error instanceof ApiError) throw error;
    throw new ApiError(error instanceof Error ? error.message : "Network error during payload embedding");
  }
}

export async function extractSecretMessage(
  file: File,
  password?: string,
): Promise<ExtractResponse> {
  const formData = new FormData();
  formData.append("file", file);
  if (password) formData.append("password", password);

  try {
    const response = await fetch(`${API_BASE_URL}/api/steganography/extract`, {
      method: "POST",
      body: formData,
    });
    if (!response.ok) {
      const message = await responseErrorMessage(response, `Extraction failed (${response.status})`);
      throw new ApiError(message, response.status);
    }
    return await response.json();
  } catch (error: unknown) {
    if (error instanceof ApiError) throw error;
    throw new ApiError(error instanceof Error ? error.message : "Network error during message extraction");
  }
}

export async function checkAnalysisTools(): Promise<Record<string, boolean>> {
  try {
    const response = await fetch(`${API_BASE_URL}/api/analysis/tools`, {
      method: "GET",
      cache: "no-store",
      headers: { Accept: "application/json" },
    });
    if (!response.ok) {
      throw new ApiError(`Forensic tools status returned ${response.status}`, response.status);
    }
    return await response.json();
  } catch (error: unknown) {
    if (error instanceof ApiError) throw error;
    throw new ApiError(error instanceof Error ? error.message : "Network failure checking forensic tools", 0);
  }
}

export async function analyzeCarrier(
  file: File,
  selectedTools?: string[],
): Promise<AnalysisResponse> {
  const formData = new FormData();
  formData.append("file", file);
  if (selectedTools?.length) formData.append("selected_tools", selectedTools.join(","));

  try {
    const response = await fetch(`${API_BASE_URL}/api/analysis/analyze`, {
      method: "POST",
      body: formData,
    });
    if (!response.ok) {
      const message = await responseErrorMessage(response, `Analysis failed (${response.status})`);
      throw new ApiError(message, response.status);
    }
    return await response.json();
  } catch (error: unknown) {
    if (error instanceof ApiError) throw error;
    throw new ApiError(error instanceof Error ? error.message : "Network failure during carrier analysis");
  }
}
