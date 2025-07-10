import requests

class UtilityFunctions:

    def call_adx(url:str, srcId: str,dstId: str,boIds: list):
        requestURL = str(url)+srcId+"-"+dstId
        data = {
            "boId": boIds
        }
        try:
            res = requests.post(requestURL, json=data)
            return res.json()
        except requests.exceptions.RequestException as e:
            print("Request failed:", e)
        except Exception as e:
            print("Error while processing data:", e)