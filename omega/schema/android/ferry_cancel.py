from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any, Union
from datetime import datetime

class FerryCancellationResponse(BaseModel):
    vendorPnr: str
    routeId: int
    responseCode: str
    respCode: str
    refundAmount: float
    pnr: str
    errorDesc: str
    errorCode: str
    cancellationCharges: float
    cancelTktJson: str
    CNR: str

    class Config:
        # Allow extra fields that might be present in the response
        extra = "allow"
        # Use enum values for serialization
        use_enum_values = True