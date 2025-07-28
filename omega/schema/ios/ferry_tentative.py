from pydantic import BaseModel
from typing import List, Optional, Dict, Any


class CustomerPriceBreakUpItem(BaseModel):
    value: Optional[float] = None
    type: Optional[str] = None
    refundableValue: Optional[float] = None
    componentName: Optional[str] = None
    displayName: Optional[str] = None
    cancellationHandling: Optional[str] = None


class CustomerPriceBreakUp(BaseModel):
    customerPriceBreakUp: Optional[List[CustomerPriceBreakUpItem]] = None


class PaxArrItem(BaseModel):
    paxStNo: Optional[str] = None
    paxName: Optional[str] = None
    paxAge: Optional[int] = None
    customerPriceBreakUp: Optional[CustomerPriceBreakUp] = None


class PaxArr(BaseModel):
    paxArr: Optional[List[PaxArrItem]] = None


class RtInformation(BaseModel):
    serviceNo: Optional[str] = None
    noOfchilds: Optional[int] = None
    noOfadults: Optional[int] = None
    journeyDateStr: Optional[str] = None
    bookingId: Optional[str] = None
    boardingPoint: Optional[str] = None


class CommonFrBreakUp(BaseModel):
    rtInformation: Optional[RtInformation] = None
    paxArr: Optional[PaxArr] = None


class CommonFrBrkUp(BaseModel):
    totalFare: Optional[float] = None
    respCode: Optional[str] = None
    commonFrBreakUp: Optional[CommonFrBreakUp] = None


class FerryBookingResponse(BaseModel):
    txnID: Optional[str] = None
    totalFare: Optional[float] = None
    tentativeExpiresAt: Optional[int] = None
    tempBookingKey: Optional[str] = None
    routeId: Optional[int] = None
    respCode: Optional[str] = None
    integrationType: Optional[str] = None
    errorCode: Optional[str] = None
    commonFrBrkUp: Optional[CommonFrBrkUp] = None
    commission: Optional[float] = None
    commPerCentage: Optional[float] = None
    blockTime: Optional[int] = None
    SourceId: Optional[int] = None
    Param42: Optional[Dict[str, Any]] = None
    DestId: Optional[int]