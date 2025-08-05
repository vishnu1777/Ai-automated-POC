from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any, Union
from datetime import datetime

class RestStopItem(BaseModel):
    # Define fields as needed when rest stops are present
    pass

class MandateFields(BaseModel):
    OR: List[Dict[str, List[int]]]
    AND: List[int]

class AgeParams(BaseModel):
    min_child_age: int
    max_child_age: int

class ServiceNotes(BaseModel):
    TAXPOL: str
    CHILD: str
    CBTP: str

class Param42Extended(BaseModel):
    restStopList: List[RestStopItem]
    persuasion: str
    min_senior_age: int
    mim: bool
    max_child_age: int
    mandateFields: MandateFields
    isRestStop: int
    ageParams: AgeParams
    ServiceNotes: ServiceNotes

class FerryTerminalExtended(BaseModel):
    vBpName: str
    time: str
    name: str
    longitude: str
    latitude: str
    landmark: str
    contactNumber: str
    caddress: str
    bpKey: Optional[str] = ""
    bpIdentifier: str
    bpId: int
    bpAmenities: Optional[str] = ""
    address: str
    bpdptime: Optional[int] = None
    boardingPassEnabled: Optional[bool] = None

class FareDetailsExtended(BaseModel):
    vendorDiscount: float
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
    infantFare: float
    ferryClass: str
    currencyType: str
    confirmationFee: float
    childFare: float
    batamTerminalFee: float
    basicFare: float
    baseInfantPrice: float
    baseChildPrice: float
    amount: float

class JourneyParams(BaseModel):
    journeyId: str
    ClParam3: str
    ClParam2: str
    ClParam1: str

class OperatorContact(BaseModel):
    contact: List[int]
    Email: List[str]

class FerryRouteDetailResponse(BaseModel):
    isRescheduleableFromApi: bool
    cancellationPolicy: str
    reschedulePolicy: str
    param42: Param42Extended
    dpList: List[FerryTerminalExtended]
    lastUpdated: str
    avSeats: int
    rp: float
    journeyDurationInMin: int
    totalSeats: int
    isSeater: bool
    amenties: str
    arrTime: str
    maxSeatsPerTransaction: int
    ferryType: str
    timeZone: str
    isMpaxEnabled: bool
    routeId: int
    isAc: bool
    isCancellableFromApi: bool
    gds: str
    vendorAvailableSeats: int
    arrLocalTime: str
    slId: int
    sourceId: int
    vendorId: int
    sourceState: str
    fareList: List[FareDetailsExtended]
    destinationId: int
    jprm: JourneyParams
    noReview: str
    seatStatus: List[Any]
    depTimeZone: str
    firstBpTime: str
    arrTimeZone: str
    destCountry: str
    serviceId: str
    vendorAutoSeatLayout: bool
    serviceName: str
    isSoldout: bool
    notes: str
    destinationState: str
    ferryTypeId: int
    isSleeper: bool
    busTag: str
    bpList: List[FerryTerminalExtended]
    depTime: str
    travelsName: str
    isBoardingPass: bool
    subbustype: str
    isAggregator: int
    srcCountry: str
    destinationName: str
    vehicleType: str
    rbPrefCode: str
    avWindowSeats: int
    sourceName: str
    isOfferBus: bool
    rating: float
    operatorDetails: OperatorContact

    class Config:
        # Allow extra fields that might be present in the response
        extra = "allow"
        # Use enum values for serialization
        use_enum_values = True