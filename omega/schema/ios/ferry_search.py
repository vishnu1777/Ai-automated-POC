from pydantic import BaseModel, Field
from typing import List, Optional, Union
from datetime import datetime


class LocationSearchParams(BaseModel):
    sourceBp: Optional[str] = None
    isExactMatch: Optional[bool] = None
    dpId: Optional[int] = None
    destinationDp: Optional[str] = None
    bpId: Optional[int] = None


class Param42(BaseModel):
    persuasion: Optional[str] = None
    open_gate_time: Optional[str] = None
    min_adult_age: Optional[int] = None
    max_infant_age: Optional[int] = None
    max_child_age: Optional[int] = None
    close_gate_time: Optional[str] = None
    LocationSearchParams: Optional[LocationSearchParams] = None  # Changed from location_search_params


class BoardingPoint(BaseModel):
    vBpName: Optional[str] = None
    time: Optional[str] = None
    name: Optional[str] = None
    longitude: Optional[str] = None
    latitude: Optional[str] = None
    landmark: Optional[str] = None
    contactNumber: Optional[str] = None
    caddress: Optional[str] = None
    bpdptime: Optional[int] = None
    bpIdentifier: Optional[str] = None
    bpId: Optional[int] = None
    address: Optional[str] = None


class DroppingPoint(BaseModel):
    vBpName: Optional[str] = None
    time: Optional[str] = None
    name: Optional[str] = None
    longitude: Optional[str] = None
    latitude: Optional[str] = None
    landmark: Optional[str] = None
    contactNumber: Optional[str] = None
    caddress: Optional[str] = None
    bpdptime: Optional[int] = None
    bpIdentifier: Optional[str] = None
    bpId: Optional[int] = None
    address: Optional[str] = None


class FareList(BaseModel):
    vendorDiscount: Optional[float] = None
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


class RouteList(BaseModel):
    routeid: Optional[int] = None
    deptime: Optional[str] = None
    avSeats: Optional[int] = None


class SearchResponseItem(BaseModel):
    isTwoTxn: Optional[bool] = None
    avServices: Optional[int] = None
    firstferry: Optional[str] = None
    cancellationPolicy: Optional[str] = None
    reschedulePolicy: Optional[str] = None
    param42: Optional[Param42] = None
    dpList: Optional[List[DroppingPoint]] = None
    lastUpdated: Optional[str] = None
    avSeats: Optional[int] = None
    amenties: Optional[str] = None
    arrTime: Optional[str] = None
    maxSeatsPerTransaction: Optional[int] = None
    ferryType: Optional[str] = None
    timeZone: Optional[str] = None
    routeId: Optional[int] = None
    sourceId: Optional[int] = None
    vendorId: Optional[int] = None
    fareList: Optional[List[FareList]] = None
    destinationId: Optional[int] = None
    isFerryExact: Optional[bool] = None
    noReview: Optional[str] = None
    depTimeZone: Optional[str] = None
    arrTimeZone: Optional[str] = None
    serviceId: Optional[str] = None
    vendorAutoSeatLayout: Optional[bool] = None
    serviceName: Optional[str] = None
    notes: Optional[str] = None
    busTypeId: Optional[int] = None
    lastferry: Optional[str] = None
    busTag: Optional[str] = None
    journeyDuration: Optional[int] = None
    bpList: Optional[List[BoardingPoint]] = None
    depTime: Optional[str] = None
    travelsName: Optional[str] = None
    destinationName: Optional[str] = None
    vehicleType: Optional[str] = None
    rbPrefCode: Optional[str] = None
    sourceName: Optional[str] = None
    rating: Optional[float] = None
    routeList: Optional[List[RouteList]] = None


class FerrySearchResponse(BaseModel):
    oopsMsg: Optional[str] = None
    SrcCountry: Optional[str] = None
    SearchResponse: Optional[List[SearchResponseItem]] = None
    DesCountry: Optional[str] = None