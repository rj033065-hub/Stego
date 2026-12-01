export interface HealthResponse {
  status: string;
  application: string;
  version: string;
}

export interface CapacityResponse {
  width: number;
  height: number;
  total_pixels: number;
  channels_used: number;
  mode: string;
  header_overhead_bytes: number;
  total_capacity_bytes: number;
  max_payload_bytes: number;
  formatted_capacity: string;
  formatted_total_capacity: string;
  payload_size_bytes?: number;
  formatted_payload_size?: string;
  fits_in_image?: boolean;
  remaining_bytes?: number;
  formatted_remaining_bytes?: string;
}

export interface ExtractResponse {
  status: string;
  version: number;
  payload_type: "text" | "file";
  is_encrypted: boolean;
  secret_text: string | null;
  filename: string | null;
  mime_type: string | null;
  payload_length_bytes: number;
  formatted_payload_length: string;
  crc32: string;
  checksum_verified: boolean;
  image_dimensions: string;
  file_data_base64: string | null;
}

export type BackendConnectionState = "checking" | "connected" | "disconnected";

export interface AnalysisFormatInfo {
  filename: string;
  extension: string;
  size_bytes: number;
  formatted_size: string;
  is_png: boolean;
  is_jpeg: boolean;
  is_bmp: boolean;
}

export interface AnalysisResponse {
  format_info: AnalysisFormatInfo;
  tool_availability: Record<string, boolean>;
  exiftool: Record<string, unknown>;
  zsteg: Record<string, unknown>;
  steghide: Record<string, unknown>;
  risk_assessment: {
    risk_level: string;
    summary: string;
    indicator_count: number;
    indicators: Array<Record<string, unknown>>;
    tools_executed: string[];
    tools_unavailable: string[];
    limitations: string[];
  };
}
