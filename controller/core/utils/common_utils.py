import requests,json
from constants.framework_constants.all_configs import UrlConfig,EndPoints

class UtilityFunctions:
    
    def call_adx(self,url:str, srcId: str,dstId: str,boIds: list):
        requestURL = str(url)+srcId+"-"+dstId
        data = {
            "boId": boIds
        }
        try:
            res = requests.post(requestURL, json=data)
            curl_command = (
            f"curl -X POST {requestURL} "
            f"-H 'Content-Type: application/json' "
            f"-d '{json.dumps(data)}'"
            )
            print(curl_command)
            return res.json()
        except requests.exceptions.RequestException as e:
            print("❌ Request failed:", e)
        except Exception as e:
            print("❌ Error while processing data:", e)


    def call_oore_srp(self,src_id,dst_id,doj):
        request_url = "http://oore-india.redbus.com:6666/srp/?slc=1&isresch=0&chcode=WEB_DIRECT&ctr=IND&s="+str(src_id)+"&d="+str(dst_id)+"&doj="+str(doj)
        try:
            res = requests.get(request_url)
        except requests.exceptions.RequestException as e:
            print("❌ Request failed:", e)
        except Exception as e:
            print("❌ Error while processing data:", e)
        return res.json()
    

    def call_omega_search(self,src_id,dst_id,doj):
        requestURL =str(UrlConfig.OMEGA_ROUTES.value)+str(src_id)+"/"+str(dst_id)+"/"+str(doj)
        try:
            response = requests.get(requestURL)
        except Exception as e:
            print("❌ Request failed:", e)
            return False
        return response.json()

    def call_omega_seatlayout(self,routeid,doj):
        requestURL =str(UrlConfig.OMEGA_SL.value)+str(routeid)+"/"+str(doj)
        try:
            response = requests.get(requestURL)
        except Exception as e:
            print("❌ Request failed:", e)
            return False
        return response.json()

    def get_access_token(self):
        try:
            request_url = "http://neon.intlomsproxy.redbus.in/_token.curl"
            response = requests.get(request_url)
        except Exception as e:
            print("❌ Error while fetching access token:", e)
            return None
        return response.text.strip()


    # please pass endpoint as NEON_PP or NEON_PROD
    def call_neon_orders(self, order_uuid: str, endpoint:str = "NEON_PP"):
        if endpoint == "NEON_PP":
            neon_endpoint = EndPoints.NEON_PP.value
        else:
            neon_endpoint = EndPoints.NEON_PROD.value
            access_token = self.get_access_token()
        requestURL = neon_endpoint +  str(UrlConfig.NEON_ORDERS.value).replace("e23aacb43a05e0069ad0cec801010100", order_uuid)
        try:
            response = requests.get(requestURL)
        except Exception as e:
            print("❌ Request failed:", e)
            return False
        return response.json()

    # util functio to calculate all fare related cases for orderInfo
    def validate_orderinfo(self,jsonResponse,discount_percentage,max_discount):
        offer_response = jsonResponse["offerResponse"]
        order_Split = jsonResponse["orderFareSplit"]
        fare_breakUp = jsonResponse["fareBreakUp"]
        
        total_payable = 0
        for items in fare_breakUp:
            for fare in items["itemFB"]:
                if fare["displayName"] == "redDeal":
                    total_payable -= fare["amount"]
                else:
                    total_payable += fare["amount"]

        # check for offer discount
        total_payable -= order_Split["offerDiscount"]

        if total_payable != order_Split["totalPayable"]:
            print("❌ Total Payable Mismatch ❌")
            return False
            
        if offer_response == None:
            print("❌ Offer Response is Null ❌")
        else:
            data = offer_response["data"]
            if data["Description"] == "INVALID":
                print("❌ Offer Code is Invalid ❌\n Message : ",data["Message"])
                return False
            if data["Code"] == "NEW50":
                return self._validate_new50(data, fare_breakUp, order_Split)
            else:
                discount_value = data["Value"]
                discount_applicable = min(order_Split["totalBaseFare"] * discount_percentage / 100,max_discount)
                if discount_value != discount_applicable:
                    print("❌ Discount Value Mismatch ❌")
                    print(f"Expected: {discount_applicable}, Got: {discount_value}")
                    return False
        return True

    def _validate_new50(self, data: dict, fares: dict ,split: dict) -> bool:
        items = fares.get("itemFB", [])
        if len(items)>2:
            if items[2]["type"] == "RED_DEALS":
                offer_fare = items[0]["amount"] - items[2]["amount"]
                offer_fare = offer_fare/2 if offer_fare <=100 else 50
        else:
            offer_fare = items[0]["amount"] / 2 if items[0]["amount"] <= 100 else 50

        if data["Value"] != offer_fare or split["offerDiscount"] == offer_fare:
            print("❌ Offer Value Mismatch ❌")
            print(f"Expected: {offer_fare}, Got (offer): {data['Value']} || (ordersplit): {split['offerDiscount']}")
            return False
        return True
    
    # Helper Methods for offer validation........

    def check_total_payable(self,jsonResponse: dict) -> bool:
        """
        Validates the total payable amount in the fare breakdown.
        """
        try:
            itemFB= jsonResponse["fareBreakUp"][0]["itemFB"]
            basic_fare = itemFB[0]["amount"]
            service_tax = itemFB[1]["amount"]

            split = jsonResponse["orderFareSplit"]
            totalBaseFare=split["totalBaseFare"]
            totalFare = split["totalFare"]
            totalDiscount=split["totalDiscount"]
            totalWalletUsed=split["totalWalletUsed"]
            totalPayable=split["totalPayable"]

        except (Exception) as e:
            return False
        
        if not(basic_fare ==totalBaseFare):
            return False
        if not((basic_fare+service_tax) == totalFare):
            return False
        if not(totalFare - totalDiscount - totalWalletUsed == totalPayable):
            return False
        
        return True
        


    def _validate_superhit(self,data: dict, cash_back: dict, split: dict) -> bool:
        """
        SUPERHIT logic:
        1) discount = min(totalFare * OType/100, 150)
        2) must match split['offerDiscount']
        3) totalPayable = totalFare - offerDiscount
        4) cashback for SUPERHIT must exist and be 150
        """
        if (
            data.get("Description") == "INVALID" and
            data.get("Response") == "FAILURE"
        ):
            return False
        try:
            pct = float(data.get("OType", 0))
            total = float(split.get("totalFare", 0))
            off = float(split.get("offerDiscount", 0))
            pay = float(split.get("totalPayable", 0))
        except (TypeError, ValueError):
            return False


        # 1) capped discount
        expected = min(total * (pct / 100.0), 150.0)
        if data.get("Value") != expected:
            return False

        # 2) matches split
        if expected != off:
            return False

        # 3) payable math
        if (total - off) != pay:
            return False

        # 4) cashback
        if (cash_back.get("Code") != "SUPERHIT" or
            cash_back.get("Description") != "VALID" or
            cash_back.get("Response") != "SUCCESS" or
            cash_back.get("Value") != 150.0):
            return False

        return True

    #^^^^^^^ Helper Methods for offer validation........