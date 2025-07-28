from pydantic import BaseModel
from typing import List, Optional


class OnwardFareList(BaseModel):
    vendorDiscount: Optional[float] = None
    tollFee: Optional[float] = None
    tax: Optional[float] = None
    surCharge: Optional[float] = None
    srtFee: Optional[float] = None
    serviceCharge: Optional[float] = None
    seatType: Optional[str] = None
    roundTripInfantFare: Optional[float] = None
    roundTripChildFare: Optional[float] = None
    roundTripAdultFare: Optional[float] = None
    passengerDepartureFee: Optional[float] = None
    net: Optional[float] = None
    markUp: Optional[float] = None
    infantFare: Optional[float] = None
    ferryClass: Optional[str] = None
    currencyType: Optional[str] = None
    confirmationFee: Optional[float] = None
    childFare: Optional[float] = None
    batamTerminalFee: Optional[float] = None
    basicFare: Optional[float] = None
    baseInfantPrice: Optional[float] = None
    baseChildPrice: Optional[float] = None
    amount: Optional[float] = None


class OnwardResponseItem(BaseModel):
    vehicleType: Optional[str] = None
    travelTime: Optional[str] = None
    routeid: Optional[int] = None
    isTwoTxn: Optional[bool] = None
    isRtDiscount: Optional[bool] = None
    farelist: Optional[List[OnwardFareList]] = None
    deptime: Optional[str] = None
    depTimeZone: Optional[str] = None
    depCountry: Optional[str] = None
    avSeats: Optional[int] = None
    arrtime: Optional[str] = None
    arrTimeZone: Optional[str] = None
    arrLocalTime: Optional[str] = None
    arrCountry: Optional[str] = None


class OnwardReturnSearchResponse(BaseModel):
    ReturnResponse: Optional[List] = None
    OnwardResponse: Optional[List[OnwardResponseItem]] = None