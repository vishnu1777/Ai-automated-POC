import requests
from utils.global_store import LocalStore
from constants.framework_constants.all_configs import UrlConfig
from constants.common_keys import OmegaKeys
from utils.common_utils import UtilityFunctions
from utils.legacy_util_functions.common_utils import RegionOperatorPricing, TimeSlabPricing, PeakDojPricing
from manager.logger_manager import LoggerManager
from datetime import datetime


def parse_journey_date(date_string):
    """
    Utility function to parse journey date from various formats
    Supports: YYYY-MM-DD, YYYY-MM-DDTHH:MM:SS, YYYY-MM-DD HH:MM:SS, boarding point times, etc.
    """
    if not date_string or not isinstance(date_string, str):
        return None
    
    # List of common date formats to try (including boarding point time formats)
    date_formats = [
        "%Y-%m-%d %H:%M:%S",     # 2025-07-27 10:30:00 (most common for boarding times)
        "%Y-%m-%dT%H:%M:%S",     # 2025-07-27T10:30:00
        "%Y-%m-%dT%H:%M:%SZ",    # 2025-07-27T10:30:00Z
        "%Y-%m-%d",              # 2025-07-27
        "%d-%m-%Y %H:%M:%S",     # 27-07-2025 10:30:00
        "%d-%m-%Y",              # 27-07-2025
        "%d/%m/%Y %H:%M:%S",     # 27/07/2025 10:30:00
        "%d/%m/%Y",              # 27/07/2025
        "%m/%d/%Y %H:%M:%S",     # 07/27/2025 10:30:00
        "%m/%d/%Y",              # 07/27/2025
        "%H:%M:%S",              # 10:30:00 (time only - will use today's date)
        "%H:%M",                 # 10:30 (time only - will use today's date)
    ]
    
    for date_format in date_formats:
        try:
            parsed_date = datetime.strptime(date_string, date_format)
            
            # If it's time-only format, combine with today's date as fallback
            if date_format in ["%H:%M:%S", "%H:%M"]:
                today = datetime.now().date()
                parsed_date = datetime.combine(today, parsed_date.time())
            
            return parsed_date
        except ValueError:
            continue
    
    return None

class Instances:
    local_store = LocalStore()
    utility_functions = UtilityFunctions()

class rg_dynamic_pricing_validation:
    def __init__(self):
        self.logger = LoggerManager(__class__.__name__)

    def rg_dynamic_pricing_validation(self, jsonResponse: dict, api_name: str) -> bool:
        """
        Validate the dynamic pricing for the given API.
        """
        self.logger.log_info(f"Validating dynamic pricing for API: {api_name}")

        try:
            # Map API names to their corresponding LocalStore keys for basicFare
            api_to_store_key_mapping = {
                "getaddons_cat_a1": "store_basicFare_a1.basicFare",
                "getaddons_cat_a2": "store_basicFare_a2.basicFare",
                "getaddons_cat_b1": "store_basicFare_b1.basicFare",
                "getaddons_cat_b2": "store_basicFare_b2.basicFare",
                "getaddons_cat_c1": "store_basicFare_c1.basicFare",
                "getaddons_cat_c2": "store_basicFare_c2.basicFare"
            }
            
            # Get the appropriate store key based on api_name
            store_key = api_to_store_key_mapping.get(api_name)
            
            if not store_key:
                self.logger.log_error(f"❌ No mapping found for API: {api_name}")
                return False
            
            # Access the seatMaxFare that was used in the getaddons request
            seat_max_fare = Instances.local_store.get_value(store_key)
            
            if not seat_max_fare:
                self.logger.log_error(f"❌ seatMaxFare not found in local store for key: {store_key}")
                return False

            self.logger.log_info(f"📊 Using seatMaxFare: {seat_max_fare} for RG pricing calculations (key: {store_key})")

        except Exception as e:
            self.logger.log_error(f"❌ Error retrieving seatMaxFare: {e}")
            return False
        
        # Determine region based on API name, local store, or other context
        # Default to peru if not specified
        region = "colombia"  # Default region
        
        try:
            # Try to get region from local store first
            stored_region = Instances.local_store.get_value("region")
            if stored_region:
                region = stored_region.lower()
                self.logger.log_info(f"🌍 Using region from local store: {region}")
            else:
                # Try to get country from local store as fallback
                stored_country = Instances.local_store.get_value("country")
                if stored_country:
                    # Map country codes/names to regions
                    country_to_region_mapping = {
                        "per": "peru",
                        "peru": "peru",
                        "col": "colombia", 
                        "colombia": "colombia",
                        "co": "colombia"
                    }
                    region = country_to_region_mapping.get(stored_country.lower(), "colombia")
                    self.logger.log_info(f"🌍 Using region based on country '{stored_country}': {region}")
                else:
                    self.logger.log_info(f"🌍 Using default region: {region}")
        except Exception as e:
            self.logger.log_warning(f"⚠️ Could not determine region from local store, using default: {region}. Error: {e}")
        
        # Perform validation logic here using dynamic region
        try:
            if api_name == "getaddons_cat_a1" or api_name == "getaddons_cat_a2":
                # Get operator category A pricing for the determined region
                operator_percentage = RegionOperatorPricing.get_pricing_by_region_category(region, "a")
                operator_based_price = operator_percentage * seat_max_fare / 100.0
                self.logger.log_info(f"🏢 Operator Category A pricing for {region}: {operator_percentage}%")
            elif api_name == "getaddons_cat_b1" or api_name == "getaddons_cat_b2":
                # Get operator category B pricing for the determined region
                operator_percentage = RegionOperatorPricing.get_pricing_by_region_category(region, "b")
                operator_based_price = operator_percentage * seat_max_fare / 100.0
                self.logger.log_info(f"🏢 Operator Category B pricing for {region}: {operator_percentage}%")
            elif api_name == "getaddons_cat_c1" or api_name == "getaddons_cat_c2":
                # Get operator category C pricing for the determined region
                operator_percentage = RegionOperatorPricing.get_pricing_by_region_category(region, "c")
                operator_based_price = operator_percentage * seat_max_fare / 100.0
                self.logger.log_info(f"🏢 Operator Category C pricing for {region}: {operator_percentage}%")
            else:
                self.logger.error(f"Unknown API for dynamic pricing validation: {api_name}")
                return False
        except ValueError as e:
            self.logger.log_error(f"❌ Error getting operator pricing from Enum for region '{region}': {e}")
            return False

        # Calculate DOJ-DOI based pricing and peak period pricing
        try:
            from datetime import datetime
            
            # Initialize variables
            doj_based_price = 0
            peak_doj_price = 0
            
            # Get journey date and time from local store - prioritize boardingFullTime for most accurate calculations
            journey_date = None
            try:
                # Extract category from API name (a1, a2, b1, b2, c1, c2)
                category = api_name.split('_')[-1] if '_cat_' in api_name else 'a1'
                
                # First priority: Try to get boardingFullTime (complete date + time) from seatlayout response
                # This gives us the most accurate journey date+time like "2025-07-12 22:00:00"
                # Source: Routes API -> $.[*].busStartTime -> store_boardingFullTime_{category}.boardingFullTime
                boarding_full_time_key = f"store_boardingFullTime_{category}.boardingFullTime"
                journey_date = Instances.local_store.get_value(boarding_full_time_key)
                
                if journey_date:
                    self.logger.log_info(f"🕐 Using boardingFullTime from seatlayout ({boarding_full_time_key}): {journey_date}")
                else:
                    # Second priority: Try to get departureTime (complete date + time) for DOJ-DOI calculation
                    # This gives us journey date+time like "2025-07-12 10:30:00"
                    departure_time_key = f"store_departureTime_{category}.departureTime"
                    journey_date = Instances.local_store.get_value(departure_time_key)
                    
                    if journey_date:
                        self.logger.log_info(f"🕐 Using departureTime from routes ({departure_time_key}): {journey_date}")
                    else:
                        # Third priority: Fallback to journey date from local store
                        journey_date = Instances.local_store.get_value("doj")
                        if journey_date:
                            self.logger.log_info(f"📅 Using journey date from doj: {journey_date}")
                        else:
                            # Last priority: Alternative stored date
                            journey_date = Instances.local_store.get_value("journey_date")
                            if journey_date:
                                self.logger.log_info(f"📅 Using journey date from journey_date: {journey_date}")
            except Exception as e:
                self.logger.log_warning(f"⚠️ Error retrieving journey date/time: {e}")
                pass
            
            if journey_date:
                # Parse the journey date using utility function
                journey_dt = parse_journey_date(journey_date)
                
                if journey_dt:
                    # Get current booking date (DOI - Date of Inquiry) adjusted to GMT
                    # Subtract 5.5 hours to convert local time to GMT to match backend calculations
                    from datetime import timedelta
                    current_dt_local = datetime.now()
                    current_dt = current_dt_local - timedelta(hours=5.5)
                    
                    # Calculate difference in hours between DOJ (journey date) and DOI (GMT time)
                    time_diff = journey_dt - current_dt
                    hours_diff = time_diff.total_seconds() / 3600
                    
                    self.logger.log_info(f"📅 Journey Date: {journey_date}")
                    self.logger.log_info(f"📅 Local Current Time: {current_dt_local.strftime('%Y-%m-%d %H:%M:%S')}")
                    self.logger.log_info(f"📅 GMT Current Time (Local - 5hrs): {current_dt.strftime('%Y-%m-%d %H:%M:%S')}")
                    self.logger.log_info(f"⏰ Hours difference (DOJ-GMT): {hours_diff:.2f} hours")

                    # Set DOJ-based price according to time slabs using TimeSlabPricing Enum for dynamic region
                    try:
                        if 2 <= hours_diff < 24:
                            if region == "colombia":
                                doj_percentage = TimeSlabPricing.COLOMBIA_SLAB_2_24.value[1]
                            elif region == "peru":
                                doj_percentage = TimeSlabPricing.PERU_SLAB_2_24.value[1]
                            else:
                                raise ValueError(f"Unsupported region for time slab pricing: {region}")
                            
                            doj_based_price = doj_percentage * seat_max_fare / 100.0
                            self.logger.log_info(f"💰 DOJ-DOI: 2-24 hours slab for {region} - Price: {doj_based_price} ({doj_percentage}%)")
                            
                        elif 24 <= hours_diff < 48:
                            if region == "colombia":
                                doj_percentage = TimeSlabPricing.COLOMBIA_SLAB_24_48.value[1]
                            elif region == "peru":
                                doj_percentage = TimeSlabPricing.PERU_SLAB_24_48.value[1]
                            else:
                                raise ValueError(f"Unsupported region for time slab pricing: {region}")
                            
                            doj_based_price = doj_percentage * seat_max_fare / 100.0
                            self.logger.log_info(f"💰 DOJ-DOI: 24-48 hours slab for {region} - Price: {doj_based_price} ({doj_percentage}%)")
                            
                        elif hours_diff >= 48:
                            if region == "colombia":
                                doj_percentage = TimeSlabPricing.COLOMBIA_SLAB_48_PLUS.value[1]
                            elif region == "peru":
                                doj_percentage = TimeSlabPricing.PERU_SLAB_48_PLUS.value[1]
                            else:
                                raise ValueError(f"Unsupported region for time slab pricing: {region}")
                            
                            doj_based_price = doj_percentage * seat_max_fare / 100.0
                            self.logger.log_info(f"💰 DOJ-DOI: 48+ hours slab for {region} - Price: {doj_based_price} ({doj_percentage}%)")
                        else:
                            doj_based_price = 0
                            self.logger.log_info(f"💰 DOJ-DOI: Less than 2 hours - No additional price")
                    except ValueError as e:
                        self.logger.log_error(f"❌ Error getting time slab pricing: {e}")
                        doj_based_price = 0

                    # Check if journey date falls in any peak period using PeakDojPricing Enum for dynamic region
                    peak_percentage = PeakDojPricing.get_peak_pricing_for_date(region, journey_dt)
                    
                    if peak_percentage > 0:
                        peak_doj_price = peak_percentage * seat_max_fare / 100.0
                        # Get detailed peak period information for logging
                        peak_info = PeakDojPricing.check_if_peak_period(region, journey_dt)
                        self.logger.log_info(f"🏔️ Peak period detected for {region}! Journey date: {journey_date}")
                        self.logger.log_info(f"   Peak period: {peak_info['period_name']}")
                        self.logger.log_info(f"   Period range: {peak_info['start_date']} to {peak_info['end_date']}")
                        self.logger.log_info(f"   Peak price: {peak_doj_price} ({peak_percentage}%)")
                    else:
                        peak_doj_price = 0
                        self.logger.log_info(f"📅 Regular period for {region}. Journey date: {journey_date}, Peak price: {peak_doj_price}")
                else:
                    self.logger.log_warning(f"⚠️ Could not parse journey date: {journey_date}")
                    doj_based_price = 0
                    peak_doj_price = 0
            else:
                self.logger.log_warning(f"⚠️ Journey date not found in local store")
                doj_based_price = 0
                peak_doj_price = 0
                
        except Exception as e:
            self.logger.log_error(f"❌ Error calculating DOJ-DOI and peak pricing: {e}")
            doj_based_price = 0
            peak_doj_price = 0

        # Extract RG price from response
        try:
            RG_PRICE = jsonResponse["Data"][0]["mrp"]
            self.logger.log_info(f"💵 Actual RG Price from response: {RG_PRICE}")
            
            # Store RG price in local store with category-specific key
            rg_price_key = f"rg_price_{api_name}"
            Instances.local_store.set_value(rg_price_key, RG_PRICE)
            self.logger.log_info(f"💾 Stored RG Price in local store with key: {rg_price_key}")
            
        except (KeyError, IndexError) as e:
            self.logger.log_error(f"❌ Error extracting RG price from response: {e}")
            return False
        
        # Calculate the expected maximum price and round to 2 decimal places using proper rounding
        # Use Decimal for accurate rounding to avoid floating point precision issues
        from decimal import Decimal, ROUND_HALF_UP
        
        max_price = max(doj_based_price, operator_based_price, peak_doj_price)
        
        # Convert to Decimal and round properly (4.675 -> 4.68)
        expected_price = float(Decimal(str(max_price)).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP))
        
        # Store expected price for category-specific validation in orderinfo
        expected_price_key = f"expected_price_{api_name}"
        Instances.local_store.set_value(expected_price_key, expected_price)
        self.logger.log_info(f"💾 Stored Expected Price in local store with key: {expected_price_key}")
        
        # Log all pricing components for debugging
        self.logger.log_info(f"🧮 Pricing Components Summary:")
        self.logger.log_info(f"   - Operator-based price: {operator_based_price}")
        self.logger.log_info(f"   - DOJ-based price: {doj_based_price}")
        self.logger.log_info(f"   - Peak DOJ price: {peak_doj_price}")
        self.logger.log_info(f"   - Expected price (max): {expected_price}")
        self.logger.log_info(f"   - Actual RG price: {RG_PRICE}")
        
        # Validate RG price matches expected maximum price
        if RG_PRICE == expected_price:
            self.logger.log_info(f"✅ RG Price validation PASSED: {RG_PRICE} == {expected_price}")
            return True
        else:
            self.logger.log_warning(f"⚠️ RG Price validation FAILED: {RG_PRICE} != {expected_price}")
            self.logger.log_warning(f"   Expected: max({doj_based_price}, {operator_based_price}, {peak_doj_price}) = {expected_price}")
            return False
        
    def check_rg_price(self, jsonResponse: dict, api_name: str, csvData: dict) -> bool:
        """
        Validate the RG price from orderinfo response against stored expected price.
        This method extracts RG price from orderinfo response and compares it with the expected calculated price.
        """
        self.logger.log_info(f"Validating RG price for orderinfo API: {api_name}")
        
        try:
            # Map orderinfo API names to their corresponding getaddons API names
            orderinfo_to_getaddons_mapping = {
                "orderinfo_cat_a1": "getaddons_cat_a1",
                "orderinfo_cat_a2": "getaddons_cat_a2", 
                "orderinfo_cat_b1": "getaddons_cat_b1",
                "orderinfo_cat_b2": "getaddons_cat_b2",
                "orderinfo_cat_c1": "getaddons_cat_c1",
                "orderinfo_cat_c2": "getaddons_cat_c2"
            }
            
            # Get the corresponding getaddons API name
            getaddons_api_name = orderinfo_to_getaddons_mapping.get(api_name)
            
            if not getaddons_api_name:
                self.logger.log_error(f"❌ No mapping found for orderinfo API: {api_name}")
                self.logger.log_error(f"   Supported APIs: {list(orderinfo_to_getaddons_mapping.keys())}")
                return False
            
            # Get the stored expected price from getaddons validation
            expected_price_key = f"expected_price_{getaddons_api_name}"
            stored_expected_price = Instances.local_store.get_value(expected_price_key)
            
            if stored_expected_price is None:
                self.logger.log_error(f"❌ No stored expected price found for key: {expected_price_key}")
                self.logger.log_error(f"   Make sure rg_dynamic_pricing_validation was called first for {getaddons_api_name}")
                return False
            
            self.logger.log_info(f"💾 Retrieved stored expected price: {stored_expected_price} (from {getaddons_api_name})")
            
            # Extract RG price from orderinfo response using JSONPath logic
            try:
                # Navigate through the JSON structure: $.fareBreakUp[*].itemFB[?(@.displayName == 'Free Cancellation')].amount
                fare_break_up = jsonResponse.get("fareBreakUp", [])
                
                if not fare_break_up:
                    self.logger.log_error(f"❌ No fareBreakUp found in orderinfo response")
                    return False
                
                current_rg_price = None
                
                # Search through fareBreakUp array
                for fare_item in fare_break_up:
                    item_fb = fare_item.get("itemFB", [])
                    
                    # Search through itemFB array for Free Cancellation
                    for item in item_fb:
                        if item.get("displayName") == "Free Cancellation":
                            current_rg_price = item.get("amount")
                            break
                    
                    # If found, break from outer loop
                    if current_rg_price is not None:
                        break
                
                if current_rg_price is None:
                    self.logger.log_error(f"❌ No 'Free Cancellation' item found in orderinfo response")
                    self.logger.log_error(f"   Available items in fareBreakUp: {[item.get('displayName', 'N/A') for fare in fare_break_up for item in fare.get('itemFB', [])]}")
                    return False
                
                self.logger.log_info(f"💵 Current RG Price from orderinfo response: {current_rg_price}")
                
            except Exception as e:
                self.logger.log_error(f"❌ Error extracting RG price from orderinfo response: {e}")
                return False
            
            # Compare stored expected price with current orderinfo RG price
            if stored_expected_price == current_rg_price:
                self.logger.log_info(f"✅ RG Price validation PASSED: Expected ({stored_expected_price}) == Current ({current_rg_price})")
                self.logger.log_info(f"   Comparison: Expected price from {getaddons_api_name} vs {api_name}")
                return True
            else:
                self.logger.log_warning(f"⚠️ RG Price validation FAILED: Expected ({stored_expected_price}) != Current ({current_rg_price})")
                self.logger.log_warning(f"   Comparison: Expected price from {getaddons_api_name} vs {api_name}")
                self.logger.log_warning(f"   Difference: {abs(stored_expected_price - current_rg_price)}")
                return False
                
        except Exception as e:
            self.logger.log_error(f"❌ Error in check_rg_price validation: {e}")
            return False

class check_FC:

    def __init__(self):
        self.logger = LoggerManager(__class__.__name__)

    def has_free_cancellation(self,response: dict) -> bool:
        """
        Checks if 'Free Cancellation' exists in the response's Data array.
        Looks for the object with uuid 'fb6c00ce-b096-49b6-82f0-cea366f82d24' and title 'Free Cancellation'.
        Returns True if found, else False.
        """
        data = response.get("Data", [])
        for item in data:
            if (
                item.get("uuid") == "fb6c00ce-b096-49b6-82f0-cea366f82d24"
                and item.get("title", "").strip().lower() == "free cancellation"
            ):
                return True
        return False
    
    def has_no_free_cancellation(self,response: dict) -> bool:
        """
        Checks if 'Free Cancellation' does not exist in the response's Data array.
        Looks for the object with uuid 'fb6c00ce-b096-49b6-82f0-cea366f82d24' and title 'Free Cancellation'.
        Returns True if not found, else False.
        """
        data = response.get("Data", [])
        for item in data:
            if (
                item.get("uuid") == "fb6c00ce-b096-49b6-82f0-cea366f82d24"
                and item.get("title", "").strip().lower() == "free cancellation"
            ):
                return False
        return True
    
    def _calculate_fc_price(self, response: dict, fc_base_percent: float) -> bool:
        seatMaxFare = 1000
        baseFare = seatMaxFare
        doj_str = "2025-07-30 22:40"
        doj = datetime.strptime(doj_str, "%Y-%m-%d %H:%M")
        doi = datetime.now()
        hours_diff = (doj - doi).total_seconds() / 3600

        # DOJ-DOI based price slab
        if 0 <= hours_diff < 24:
            doj_doi_percent = 0.5
            slab = "0-24 hrs"
        elif 24 <= hours_diff < 48:
            doj_doi_percent = 0.5
            slab = "24-48 hrs"
        elif 48 <= hours_diff < 72:
            doj_doi_percent = 1.0
            slab = "48-72 hrs"
        elif hours_diff >= 72:
            doj_doi_percent = 1.0
            slab = "72+ hrs"
        else:
            doj_doi_percent = 0.0
            slab = "<0 hrs (past)"

        fc_base_amount = baseFare * fc_base_percent / 100.0
        doj_doi_amount = baseFare * doj_doi_percent / 100.0
        fc_total_amount = fc_base_amount + doj_doi_amount

        self.logger.log_info(f"Base Fare (seatMaxFare): {baseFare}")
        self.logger.log_info(f"DOJ: {doj_str}")
        self.logger.log_info(f"DOI (current time): {doi.strftime('%Y-%m-%d %H:%M:%S')}")
        self.logger.log_info(f"Hours difference (DOJ-DOI): {hours_diff:.2f} hrs")
        self.logger.log_info(f"DOJ-DOI slab: {slab}, Percent: {doj_doi_percent}%")
        self.logger.log_info(f"FC base percent: {fc_base_percent}% -> Amount: {fc_base_amount}")
        self.logger.log_info(f"DOJ-DOI percent: {doj_doi_percent}% -> Amount: {doj_doi_amount}")
        self.logger.log_info(f"Total FC amount: {fc_total_amount}")

        # Find Free Cancellation object in response
        fc_obj = None
        for item in response.get("Data", []):
            if item.get("uuid") == "fb6c00ce-b096-49b6-82f0-cea366f82d24" and item.get("title", "").strip().lower() == "free cancellation":
                fc_obj = item
                break

        if not fc_obj:
            self.logger.log_error("Free Cancellation object not found in response.")
            return False

        mrp = fc_obj.get("mrp")
        self.logger.log_info(f"FC object MRP from response: {mrp}")

        # Compare calculated FC amount with response MRP
        if abs(fc_total_amount - mrp) < 0.01:
            self.logger.log_info(f"✅ FC amount matches MRP: {fc_total_amount} == {mrp}")
            return True
        else:
            self.logger.log_warning(f"⚠️ FC amount does not match MRP: {fc_total_amount} != {mrp}")
            return False

    def check_price_1(self, response: dict) -> bool:
        return self._calculate_fc_price(response, 7.5)

    def check_price_2(self, response: dict) -> bool:
        return self._calculate_fc_price(response, 8.5)

    def check_price_3(self, response: dict) -> bool:
        return self._calculate_fc_price(response, 11.5)
        