from pydantic import BaseModel
from typing import List, Optional, Dict, Any, Union


class AgeParams(BaseModel):
    min_child_age: Optional[int] = None
    max_child_age: Optional[int] = None


class MandateFields(BaseModel):
    OR: Optional[List[Dict[str, List[int]]]] = None
    AND: Optional[List[int]] = None


class ServiceNotes(BaseModel):
    TAXPOL: Optional[str] = None
    CHILD: Optional[str] = None
    CBTP: Optional[str] = None


class Param42(BaseModel):
    restStopList: Optional[List] = None
    persuasion: Optional[str] = None
    min_senior_age: Optional[int] = None
    mim: Optional[bool] = None
    max_child_age: Optional[int] = None
    mandateFields: Optional[MandateFields] = None
    isRestStop: Optional[int] = None
    ageParams: Optional[AgeParams] = None
    ServiceNotes: Optional[ServiceNotes] = None


class DroppingPoint(BaseModel):
    vBpName: Optional[str] = None
    time: Optional[str] = None
    name: Optional[str] = None
    longitude: Optional[str] = None
    latitude: Optional[str] = None
    landmark: Optional[str] = None
    contactNumber: Optional[str] = None
    caddress: Optional[str] = None
    bpKey: Optional[str] = None
    bpIdentifier: Optional[str] = None
    bpId: Optional[int] = None
    bpAmenities: Optional[str] = None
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


class Jprm(BaseModel):
    journeyId: Optional[str] = None
    ClParam3: Optional[str] = None
    ClParam2: Optional[str] = None
    ClParam1: Optional[str] = None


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
    bpKey: Optional[str] = None
    bpIdentifier: Optional[str] = None
    bpId: Optional[int] = None
    bpAmenities: Optional[str] = None
    boardingPassEnabled: Optional[bool] = None
    address: Optional[str] = None


class OperatorDetails(BaseModel):
    contact: Optional[List[int]] = None
    Email: Optional[List[str]] = None


class FerryDetailsResponse(BaseModel):
    isRescheduleableFromApi: Optional[bool] = None
    cancellationPolicy: Optional[str] = None
    reschedulePolicy: Optional[str] = None
    param42: Optional[Param42] = None
    dpList: Optional[List[DroppingPoint]] = None
    lastUpdated: Optional[str] = None
    avSeats: Optional[int] = None
    rp: Optional[float] = None
    journeyDurationInMin: Optional[int] = None
    totalSeats: Optional[int] = None
    isSeater: Optional[bool] = None
    amenties: Optional[str] = None
    arrTime: Optional[str] = None
    maxSeatsPerTransaction: Optional[int] = None
    ferryType: Optional[str] = None
    timeZone: Optional[str] = None
    isMpaxEnabled: Optional[bool] = None
    routeId: Optional[int] = None
    isAc: Optional[bool] = None
    isCancellableFromApi: Optional[bool] = None
    gds: Optional[str] = None
    vendorAvailableSeats: Optional[int] = None
    arrLocalTime: Optional[str] = None
    slId: Optional[int] = None
    sourceId: Optional[int] = None
    vendorId: Optional[int] = None
    sourceState: Optional[str] = None
    fareList: Optional[List[FareList]] = None
    destinationId: Optional[int] = None
    jprm: Optional[Jprm] = None
    noReview: Optional[str] = None
    seatStatus: Optional[List] = None
    depTimeZone: Optional[str] = None
    firstBpTime: Optional[str] = None
    arrTimeZone: Optional[str] = None
    destCountry: Optional[str] = None
    serviceId: Optional[str] = None
    vendorAutoSeatLayout: Optional[bool] = None
    serviceName: Optional[str] = None
    isSoldout: Optional[bool] = None
    notes: Optional[str] = None
    destinationState: Optional[str] = None
    busTypeId: Optional[int] = None
    isSleeper: Optional[bool] = None
    busTag: Optional[str] = None
    bpList: Optional[List[BoardingPoint]] = None
    depTime: Optional[str] = None
    travelsName: Optional[str] = None
    isBoardingPass: Optional[bool] = None
    subbustype: Optional[str] = None
    isAggregator: Optional[int] = None
    srcCountry: Optional[str] = None
    destinationName: Optional[str] = None
    vehicleType: Optional[str] = None
    rbPrefCode: Optional[str] = None
    avWindowSeats: Optional[int] = None
    sourceName: Optional[str] = None
    isOfferBus: Optional[bool] = None
    rating: Optional[float] = None
    operatorDetails: Optional[OperatorDetails]