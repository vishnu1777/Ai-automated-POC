from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any, Union
from datetime import datetime

class TicketQRCode(BaseModel):
    QRCode: str
    PNR: str

class Param42Obj(BaseModel):
    ticketQRCode: TicketQRCode

class Param42BookingConfirmation(BaseModel):
    param42Obj: Param42Obj

class FerryBookingConfirmationResponse(BaseModel):
    vendorPnr: str
    seatnames: str
    routeId: int
    rndTrpFrBrkUpJsn: str
    returnSeatNumbers: str
    returnRouteId: str
    returnPnr: str
    returnDoj: str
    respCode: str
    reschdeRefPnr: str
    pnr: str
    param42: Param42BookingConfirmation
    lisErrorCode: str
    fareBreakUp: str
    errorCode: int
    doj: str
    contactNo: str
    cancellationPolicy: str

    class Config:
        # Allow extra fields that might be present in the response
        extra = "allow"
        # Use enum values for serialization
        use_enum_values = True