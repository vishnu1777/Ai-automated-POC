from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any
from datetime import datetime

class LocationSearchParams(BaseModel):
    sourceBp: str
    isExactMatch: bool
    dpId: int
    destinationDp: str
    bpId: int

class Param42(BaseModel):
    persuasion: str
    open_gate_time: str
    min_adult_age: int
    max_infant_age: int
    max_child_age: int
    close_gate_time: str
    mandateFields: Dict[str, Any]  # Missing field
    LocationSearchParams: LocationSearchParams
class FerryTerminal(BaseModel):
    vBpName: str
    time: str
    name: str
    longitude: str
    latitude: str
    landmark: str
    contactNumber: str
    caddress: str
    bpdptime: int
    bpIdentifier: str
    bpId: int
    address: str

class FareDetails(BaseModel):
    vendorDiscount: float
    tollFee: float  # Missing field
    tax: float
    surCharge: float
    srtFee: float
    serviceCharge: float
    seatType: str
    roundTripInfantFare: float
    roundTripChildFare: float
    roundTripAdultFare: float
    passengerDepartureFee: float
    net: float
    markUp: float
    levyFare: float  # Missing field
    isPricePloy: bool  # Missing field
    infantFare: float
    ferryClass: str
    currencyType: str
    confirmationFee: float
    concession: float  # Missing field
    childFare: float
    batamTerminalFee: float
    basicFare: float
    baseInfantPrice: float
    baseChildPrice: float
    bankTrexAmt: float  # Missing field
    amount: float

class RouteInfo(BaseModel):
    routeId: int  # This should be routeId, not routeid
    depTime: str  # This should be depTime, not deptime
    avSeats: int
class SearchResponseItem(BaseModel):
    isTwoTxn: bool
    avServices: int
    firstferry: str
    cancellationPolicy: str
    reschedulePolicy: str
    param42: Param42
    dpList: List[FerryTerminal]
    lastUpdated: str
    avSeats: int
    amenties: str
    arrTime: str
    maxSeatsPerTransaction: int
    ferryType: str
    timeZone: str
    routeId: int
    sourceId: int
    vendorId: int
    fareList: List[FareDetails]
    destinationId: int
    isFerryExact: bool
    noReview: str
    depTimeZone: str
    arrTimeZone: str
    serviceId: str
    vendorAutoSeatLayout: bool
    serviceName: str
    notes: str
    ferryTypeId: int
    lastferry: str
    busTag: str
    journeyDuration: int
    bpList: List[FerryTerminal]
    depTime: str
    travelsName: str
    destinationName: str
    vehicleType: str
    rbPrefCode: str
    sourceName: str
    rating: float
    routeList: List[RouteInfo]

class FerrySearchResponse(BaseModel):
    oopsMsg: str
    SrcCountry: str
    SearchResponse: List[SearchResponseItem]
    DesCountry: str

    class Config:
        # Allow extra fields that might be present in the response
        extra = "allow"
        # Use enum values for serialization
        use_enum_values = True