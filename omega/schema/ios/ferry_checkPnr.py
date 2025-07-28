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
    CNR: Optional[str] = None


class TicketQRCode(BaseModel):
    QRCode: Optional[str] = None
    PNR: Optional[str] = None


class Param42Obj(BaseModel):
    ticketQRCode: Optional[TicketQRCode] = None


class Param42(BaseModel):
    param42Obj: Optional[Param42Obj] = None


class FerryConfirmationResponse(BaseModel):
    vendorPnr: Optional[str] = None
    seatnames: Optional[str] = None
    routeId: Optional[int] = None
    rndTrpFrBrkUpJsn: Optional[str] = None
    returnSeatNumbers: Optional[str] = None
    returnRouteId: Optional[str] = None
    returnPnr: Optional[str] = None
    returnDoj: Optional[str] = None
    respCode: Optional[str] = None
    reschdeRefPnr: Optional[str] = None
    pnr: Optional[str] = None
    param42: Optional[Param42] = None
    lisErrorCode: Optional[str] = None
    fareBreakUp: Optional[str] = None
    errorCode: Optional[int] = None
    doj: Optional[str] = None
    contactNo: Optional[str] = None
    cancellationPolicy: Optional[str] = None