from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any, Union
from datetime import datetime

class RtInformation(BaseModel):
    serviceNo: str
    noOfchilds: int
    noOfadults: int
    journeyDateStr: str
    bookingId: str
    boardingPoint: str

class CustomerPriceBreakUpItem(BaseModel):
    value: float
    type: str
    refundableValue: float
    componentName: str
    displayName: str
    cancellationHandling: str

class CustomerPriceBreakUp(BaseModel):
    customerPriceBreakUp: List[CustomerPriceBreakUpItem]

class PaxArrItem(BaseModel):
    paxStNo: str
    paxName: str
    paxAge: int
    customerPriceBreakUp: CustomerPriceBreakUp

class PaxArr(BaseModel):
    paxArr: List[PaxArrItem]

class CommonFrBreakUp(BaseModel):
    rtInformation: RtInformation
    paxArr: PaxArr

class CommonFrBrkUp(BaseModel):
    totalFare: float
    respCode: str
    commonFrBreakUp: CommonFrBreakUp

class FerryBookingResponse(BaseModel):
    txnID: str
    totalFare: float
    tentativeExpiresAt: int
    tempBookingKey: str
    routeId: int
    respCode: str
    integrationType: str
    errorCode: str
    commonFrBrkUp: CommonFrBrkUp
    commission: float
    commPerCentage: float
    blockTime: int
    SourceId: int
    Param42: Dict[str, Any]
    DestId: int

    class Config:
        # Allow extra fields that might be present in the response
        extra = "allow"
        # Use enum values for serialization
        use_enum_values = True