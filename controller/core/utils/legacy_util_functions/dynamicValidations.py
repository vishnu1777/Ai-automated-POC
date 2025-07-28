import requests
from utils.global_store import LocalStore
from constants.framework_constants.all_configs import UrlConfig
from constants.common_keys import OmegaKeys, WalletKeys
from utils.common_utils import UtilityFunctions
from manager.logger_manager import LoggerManager

# instance of local store class
class Instances:
    local_store = LocalStore()
    utility_functions = UtilityFunctions()
class PreBookingFunctions:
    def __init__(self):
        self.logger = LoggerManager(__class__.__name__)
    def match_ads_routes_and_oi(self,jsonResponse):

        if jsonResponse.get("inventories")!=None:
            src_id = str(jsonResponse.get("parentSrcCityId"))
            dst_id = str(jsonResponse.get("parentDstCityId"))
            op_ids = set([item.get("operatorId") for item in jsonResponse.get("inventories", [])])
            adx_url = UrlConfig.ADX_URL.value

            Instances.local_store.set_value("op_ids",op_ids)

            try:
                response = Instances.utility_functions.call_adx(adx_url,src_id,dst_id,list(op_ids))
            except Exception as e:
                self.logger.log_info(f"❌ error (Routes) :",e)
                print(f"❌ error (Routes) :" , e)
            adx_op_ids = int(next(iter(response.get('data', {})), 0))
            if adx_op_ids not in op_ids:
                self.logger.log_info(f"❌ OpIds does not match Adx - Routes ❌")
                print(f"❌ OpIds does not match  Adx - Routes ❌")
                return False
        else:
            try:
                oi_bo_id =  next(item["id"] for item in jsonResponse["cards"]["0"]["cd"] if item["cardType"] == "BO_AD")
            except Exception as e:
                self.logger.log_info(f"❌ error (Oi) :" , e)
                print("❌ error (Oi) :" , e)
            op_ids = self.local_store.get_value("op_ids")
            if oi_bo_id not in op_ids:
                self.logger.log_info(f"❌ OpIds does not match in OI -> Routes ❌")
                print(f"❌ OpIds does not match OI -> Routes ❌")
                return False
        self.logger.log_info(f"✅ OpIds match success") 
        print(f"✅ OpIds match success") 
        return True


    # This function matches filtered volvo services of routes response with omega response
    def volvo_filter_match(self,jsonResponse):
        doj = Instances.local_store.get_value("doj")
        volvo_routes = []
        requestURL =str(UrlConfig.OMEGA_ROUTES)+"122/123/"+doj
        volvoList = OmegaKeys.VOLVOLIST.value
        try:
            response = requests.get(requestURL)
            data = response.json()[OmegaKeys.INVENTORIES.value]
            for inv in data:
                if volvoList in inv and inv[volvoList][0] == "volvo" and len(inv["fareList"])>0:
                    volvo_routes.append(inv["routeId"])
            route_ids = [inv["routeId"] for inv in jsonResponse["inventories"]]
            for routeid in volvo_routes:
                if routeid not in route_ids:
                    return False
        except requests.exceptions.RequestException as e:
            self.logger.log_info("Request failed:", e)
            print("Request failed:", e)
        except Exception as e:
            self.logger.log_info("Error while processing data:", e)
            print("Error while processing data:", e)
        print(f"✅ volvo filter match success")
        return True

    # Funtion to validate primo offer - orderinfo + payment
    def primoday_validation(jsonResponse,api_name):
        if api_name == "oi":
            try:
                Instances.local_store.set_value("discount_percentage",jsonResponse["primoInlineFilter"]["discountPercent"])
                Instances.local_store.set_value("max_discount",jsonResponse["primoInlineFilter"]["maxDiscount"])
            except Exception as e:
                print(f"❌ Error setting local store values for primoday: {e}")
            return True
        elif api_name == "orderinfo":
            try:
                Instances.local_store.set_value("totalPayable",jsonResponse["orderFareSplit"]["totalPayable"])
            except Exception as e:
                print(f"❌ Error setting offer code in local store: {e}")
            discount_percentage=Instances.local_store.get_value("discount_percentage")
            max_discount=Instances.local_store.get_value("max_discount")
            offer_code=Instances.local_store.get_value("offer_code")
            return Instances.utility_functions.validate_orderinfo(jsonResponse,discount_percentage,max_discount)
        elif api_name == "payment":
            if float(jsonResponse["PIAmt"]) != float(Instances.local_store.get_value("totalPayable")):
                print(f"❌ Error -> Total Payable Mismatch in Payment API (with offer - PRIMODAY)")
                return False
            return True
        else:
            pass

        
    ''' 
        function to check for min no of services for preferred bpdp
        and to validate the sort of the object
    '''
    def preferred_bpdp_validation(jsonResponse):
        try:
            preferredBpDp = jsonResponse["personalizedFilters"]["preferredBpDp"]
        except Exception as e:
            print(f"❌ Error fetching preferredBpDp: {e}")
            return False
        previous_bpdp_count = preferredBpDp[0]["count"]
        for bpdp in preferredBpDp:
            if bpdp["count"] > 10:
                if bpdp["count"] <= previous_bpdp_count:
                    previous_bpdp_count = bpdp["count"]
                else:
                    print(f"❌ Error -> Sorting is not proper ( should be desc sort ):")
                    return False
                return True
            else:
                print(f"❌ Error -> Found bpdp with less than 10 count:")
                return False
            
            
    '''function to validate the apply new user offer code changes in SRP'''
    def apply_offercode_srp_validation(jsonResponse,api_name):
        if api_name == "routes-newuser":
            inventories = jsonResponse.get("inventories", [])
            fare_mismatch = False
            try:
                for item in inventories:
                    base_fare = 0
                    if item.get("operatorOfferCampaign", {}).get("CmpgList", []):
                        cmpg_list = item["operatorOfferCampaign"]["CmpgList"]
                        if cmpg_list[0].get("DiscountedPrices", []):    
                            base_fare = item["operatorOfferCampaign"]["CmpgList"][0]["DiscountedPrices"][0]
                    if not base_fare:
                        base_fare = item["fareList"][0]
                    offer_fare = base_fare*0.5 if base_fare*0.5 <=50 else 50
                    if item["rbOffer"]["offerFare"] != base_fare - offer_fare:
                        fare_mismatch = True
                        print(f"routeId : {item['routeId']} - Expected : {base_fare - offer_fare} - Actual : {item['rbOffer']['offerFare']} - Base Fare : {base_fare}")
                if fare_mismatch:
                    print("❌ Error -> Fare mismatch in apply offer code SRP validation -> Routes")
                    return False
            except Exception as e:
                print(f"❌ Error in apply offer code SRP validation -> Routes: {e}")
                return False
            print("🎉 SUCCESS 🎉 -> Routes validation successful for apply offer code SRP")
            return True
        elif api_name == "oofarebreakup-newuser":
            try:
                discount_value = jsonResponse["rbOffer"]["DiscVal"]
                try:
                    doj = Instances.local_store.get_value("doj")
                    routeid = Instances.local_store.get_value("inventory_data_newuser.routeId")
                except Exception as e:
                    print(f"❌ Error fetching routeId or doj from local store: {e}")
                    return False
                try:
                    omega_res = Instances.utility_functions.call_omega_seatlayout(routeid,doj)
                except Exception as e:
                    print(f"❌ Error calling omega seat layout: {e}")
                    return False
                if jsonResponse.get(str(routeid)):
                    total_fare = 0
                    for key,val in jsonResponse[str(routeid)]["SLvlFBArr"].items():
                        total_fare += val["DiscFare"]
                else:
                    seat_no = Instances.local_store.get_value("seatData_newuser.seatNo")
                    for index in range(len(omega_res["seatStatus"])):
                        if omega_res["seatStatus"][index]["stVolatile"]["no"] == seat_no:
                            total_fare = omega_res["seatStatus"][index]["stVolatile"]["fare"]["amount"]
                            break
                    else:
                        print(f"❌ Error -> Seat number {seat_no} not found in omega response for route {routeid}")
                        return False
                expected_discount = total_fare * 0.5 if total_fare * 0.5 <= 50 else 50
                if discount_value != expected_discount:
                    print(f"❌ Error -> Discount value mismatch in apply offer code SRP validation -> OOFareBreakup: Expected {expected_discount}, Got {discount_value}")
                    return False
            except Exception as e:
                print(f"❌ Error in apply offer code SRP validation -> OOFareBreakup: {e}")
                return False
            print("🎉 SUCCESS 🎉 -> oOFareBreakUp validation successful for apply offer code SRP")
            return True
        elif api_name == "orderinfo-newuser":
            try:
                result =  Instances.utility_functions.validate_orderinfo(jsonResponse, 50, 50)
                if result:
                    print("🎉 SUCCESS 🎉 -> orderInfo validation successful for apply offer code SRP")
                return result
            except Exception as e:
                print(f"❌ Error in apply offer code SRP validation -> OrderInfo: {e}")
                return False
        elif api_name == "payment-newuser":
            try:
                total_payable = Instances.local_store.get_value("totalPayable_newuser")
                if float(jsonResponse["PIAmt"]) != float(total_payable):
                    print(f"❌ Error -> Total Payable Mismatch in Payment API (with offer - NEW50)")
                    return False
                return True
            except Exception as e:
                print(f"❌ Error in apply offer code SRP validation -> Payment: {e}")
                return False
            
    def wallet_offer_burn(jsonResponse,api_name):
        if api_name == "orderinfo":
            try:
                wallet_offer_percentage = WalletKeys.WALLET_OFFER_PERCENTAGE.value
                order_fare_split = jsonResponse.get("orderFareSplit", {})
                wallet_response = jsonResponse.get("walletResponse", {})
            except Exception as e:
                print(f"❌ Error fetching data: {e}")
                return False
            try:
                offer_cash_usable = order_fare_split["totalBaseFare"] * wallet_offer_percentage / 100
                if wallet_response["walletOffer"]<=offer_cash_usable:
                    offer_cash_usable = wallet_response["walletOffer"]
                if wallet_response["walletOffer"] > WalletKeys.MAX_CAP.value:
                    offer_cash_usable = WalletKeys.MAX_CAP.value
                if wallet_response["walletOfferUsable"] != offer_cash_usable:
                    print(f"❌ Error -> Wallet offer usable amount mismatch in OrderInfo API: Expected {offer_cash_usable}, Got {wallet_response['walletOfferUsable']}")
                    return False
            except Exception as e:
                print(f"❌ Error in wallet offer burn validation -> OrderInfo: {e}")
                return False
            return True
        
    def check_rtc_details_at_neon(jsonResponse,api_name):
        if api_name == "createorder":
            try:
                order_uuid = jsonResponse.get("OrderUUId")
                # Instances.utility_functions.call_neon_orders(order_uuid,"NEON_PROD")
            except Exception as e:
                print(f"❌ Error calling Neon Orders API: {e}")
                return False
            return True
        
    def dynamic_discounting(jsonResponse):
        try:
            amount = jsonResponse.get("PIAmt")
            amountPayable = Instances.local_store.get_value("store_fares.totalPayable")
            if float(amount) != float(amountPayable):
                print(f"❌ Error -> Amount mismatch in dynamic discounting: Expected {amountPayable}, Got {amount}")
                return False
            return True
        except Exception as e:
            print(f"❌ Error in dynamic discounting validation: {e}")
            return False
        
class OfferValidation:

    def __init__(self):
        self.logger = LoggerManager(__class__.__name__)
        self.utility_functions = UtilityFunctions()

    def offer_validation(self,jsonResponse: dict, csvData: dict) -> bool:
        """
        Top‑level dispatcher: pulls out just the Code and orderFareSplit,
        then for each offer:
        1) calls check_total_payable(data, split)
        2) if that passes, calls the offer‑specific helper
        """
        try:
            data  = jsonResponse["offerResponse"]["data"]
            split = jsonResponse["orderFareSplit"]
        except KeyError as e:
            self.logger.log_error(f"❌ Missing expected key:", str(e))
            return False

        code = data.get("Code", "")
        self.logger.log_info(f"Starting offer validation for code: {code}")

        match code:
            case "SUPERHIT":
                # 1) basic totalPayable check
                try:
                    if not self.utility_functions.check_total_payable(jsonResponse):
                        self.logger.log_info(f"❌ Total payable check failed for SUPERHIT offer.")
                        return False
                except Exception as e:
                    self.logger.log_info(f"❌ Exception occurred:", e)
                    print(f"❌ Exception occurred:",e)
                    return False
                # 2) detailed SUPERHIT logic
                is_valid = self.utility_functions._validate_superhit(
                    data,
                    jsonResponse["offerResponse"].get("cashBackData", {}),
                    split
                )

                if is_valid:
                    self.logger.log_info(f"✅ SUPERHIT offer validated successfully.")
                    return True
                else:
                    self.logger.log_info(f"❌ SUPERHIT offer validation failed.")
                    return False
        
            case _:
                # unknown offer code
                if not self.utility_functions.check_total_payable(jsonResponse):
                    self.logger.log_info(f"❌ Total payable check failed for unknown offer code: {code}")
                    return False
                self.logger.log_info(f"✅ Validation passed for unknown offer code: {code}")
                return True

class routes_bp_dp:
    def __init__(self):
        self.logger = LoggerManager(__class__.__name__)

    def routes_with_bp_dp(self, jsonResponse: dict) -> bool:
        """
        Return True if 'prefBpName' does NOT appear anywhere in jsonResponse;
        otherwise return False.
        """
        def has_pref_bp(o):
            if isinstance(o, dict):
                if 'prefBpName' in o:
                    return True
                # check all values in this dict
                return any(has_pref_bp(v) for v in o.values())
            elif isinstance(o, list):
                # check each item in the list
                return any(has_pref_bp(item) for item in o)
            else:
                return False
        # If we find the key anywhere, return False; else True
        return not has_pref_bp(jsonResponse)
    
    def v4filter_with_bp_dp(self, jsonResponse: dict) -> bool:
        """
        Return True if 'prefBpName' does NOT appear anywhere in jsonResponse;
        otherwise return False.
        """
        def has_pref_bp(o):
            if isinstance(o, dict):
                if 'preferredBpDp' in o:
                    return True
                # check all values in this dict
                return any(has_pref_bp(v) for v in o.values())
            elif isinstance(o, list):
                # check each item in the list
                return any(has_pref_bp(item) for item in o)
            else:
                return False
        # If we find the key anywhere, return False; else True
        return not has_pref_bp(jsonResponse)

    
    def oi_with_bp_dp(self, jsonResponse: dict, csvData: dict) -> bool:
        """
        Return True if 'personalizedFilters' does NOT appear anywhere in jsonResponse;
        otherwise return False.
        """
        def has_personalized(o):
            if isinstance(o, dict):
                # If the key is present at this level, we're done
                if 'personalizedFilters' in o:
                    return True
                # Otherwise, scan all values recursively
                return any(has_personalized(v) for v in o.values())
            elif isinstance(o, list):
                # Scan each item in the list
                return any(has_personalized(item) for item in o)
            else:
                # Primitives can’t contain the key
                return False

        # If we find the key anywhere, return False; otherwise True
        return not has_personalized(jsonResponse)

    
    def routes_with_bp_dp_filter(self,jsonResponse: dict, csvData: dict) -> bool:
        """
        Return True if 'prefBpName' does NOT appear anywhere in jsonResponse;
        otherwise return False.
        """
        def has_pref_bp(o):
            if isinstance(o, dict):
                if 'prefBpName' in o:
                    return True
                # check all values in this dict
                return any(has_pref_bp(v) for v in o.values())
            elif isinstance(o, list):
                # check each item in the list
                return any(has_pref_bp(item) for item in o)
            else:
                return False

        # If we find the key anywhere, return False; else True
        return not has_pref_bp(jsonResponse)

