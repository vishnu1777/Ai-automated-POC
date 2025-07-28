from pydantic import BaseModel
from typing import Optional


class FerryCancelResponse(BaseModel):
    vendorPnr: Optional[str] = None
    routeId: Optional[int] = None
    responseCode: Optional[str] = None
    respCode: Optional[str] = None
    refundAmount: Optional[float] = None
    pnr: Optional[str] = None
    errorDesc: Optional[str] = None
    errorCode: Optional[str] = None
    cancellationCharges: Optional[float] = None
    cancelTktJson: Optional[str] = None
    CNR: Optional[str]