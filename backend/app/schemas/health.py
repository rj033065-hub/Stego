from pydantic import BaseModel, Field


class HealthResponse(BaseModel):
    status: str = Field(..., json_schema_extra={"example": "ok"}, description="Current backend health status")
    application: str = Field(..., json_schema_extra={"example": "AI-Powered Steganography Platform"}, description="Application name")
    version: str = Field(..., json_schema_extra={"example": "1.0.0"}, description="API version")

