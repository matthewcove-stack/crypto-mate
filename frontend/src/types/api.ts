/** API response envelope types. */

export interface APIResponse<T> {
  success: boolean;
  data: T;
  message: string;
}

export interface APIError {
  success: false;
  error: string;
  detail: string | null;
}

export interface HealthStatus {
  status: "ok" | "degraded" | "error";
  version: string;
  trading_mode: "paper" | "live";
  services: Record<string, string>;
}
