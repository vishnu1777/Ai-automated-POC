from typing import TypedDict
from enum import Enum

class InventoryAlias(Enum):
    """
    Enum for Inventory Alias.
    """
    INV = "inventories"
    PVBINV = "pvbInventory"
    REDDEALBOOST = "rdBoostedInv"

class perzKafkaSchema(TypedDict):
    srcId: int
    dstId: int
    mriSessionId:str
    doj:str
    rbUserId:str
    routeIdList:list[int]
    modelOutput:list[float]


class perzRoutesSchema(TypedDict):
    parentSrcCityId:int
    parentDstCityId:int
    inventories: list[dict]

