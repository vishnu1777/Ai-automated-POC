import requests
from enum import Enum

class RegionOperatorPricing(Enum):
    """
    Configuration class for region-based operator category pricing.
    Format: (region, category, percentage)
    """
    # Colombia pricing configuration
    COLOMBIA_CAT_A = ("colombia", "a", 6.0)
    COLOMBIA_CAT_B = ("colombia", "b", 6.5)
    COLOMBIA_CAT_C = ("colombia", "c", 7.0)
    
    # Peru pricing configuration
    PERU_CAT_A = ("peru", "a", 5.0)
    PERU_CAT_B = ("peru", "b", 5.5)
    PERU_CAT_C = ("peru", "c", 6.5)
    
    @classmethod
    def get_pricing_by_region_category(cls, region: str, category: str) -> float:
        """
        Get pricing percentage for a specific region and category.
        
        Args:
            region (str): The region name (e.g., 'colombia', 'peru')
            category (str): The operator category (e.g., 'a', 'b', 'c')
            
        Returns:
            float: The pricing percentage for the given region and category
            
        Raises:
            ValueError: If the region/category combination is not found
        """
        region_lower = region.lower()
        category_lower = category.lower()
        
        for pricing_config in cls:
            config_region, config_category, percentage = pricing_config.value
            if config_region == region_lower and config_category == category_lower:
                return percentage
        
        raise ValueError(f"No pricing configuration found for region '{region}' and category '{category}'")
    
    @classmethod
    def get_all_categories_for_region(cls, region: str) -> dict:
        """
        Get all category pricing for a specific region.
        
        Args:
            region (str): The region name
            
        Returns:
            dict: Dictionary with categories as keys and percentages as values
        """
        region_lower = region.lower()
        result = {}
        
        for pricing_config in cls:
            config_region, config_category, percentage = pricing_config.value
            if config_region == region_lower:
                result[config_category] = percentage
        
        return result
    
    @classmethod
    def get_supported_regions(cls) -> list:
        """
        Get list of all supported regions.
        
        Returns:
            list: List of supported region names
        """
        regions = set()
        for pricing_config in cls:
            config_region, _, _ = pricing_config.value
            regions.add(config_region)
        
        return sorted(list(regions))

class TimeSlabPricing(Enum):
    """
    Configuration class for time slab-based pricing (DOJ-DOI difference).
    Format: (region, percentage)
    """
    # Colombia time slab pricing
    COLOMBIA_SLAB_2_24 = ("colombia", 6.5)
    COLOMBIA_SLAB_24_48 = ("colombia", 7.0)
    COLOMBIA_SLAB_48_PLUS = ("colombia", 7.5)
    
    # Peru time slab pricing
    PERU_SLAB_2_24 = ("peru", 5.0)
    PERU_SLAB_24_48 = ("peru", 5.5)
    PERU_SLAB_48_PLUS = ("peru", 6.0)
    
    @classmethod
    def get_pricing_by_region_hours(cls, region: str, hours: float) -> float:
        """
        Get pricing percentage for a specific region based on hour difference.
        
        Args:
            region (str): The region name (e.g., 'colombia', 'peru')
            hours (float): The time difference in hours between DOJ and DOI
            
        Returns:
            float: The pricing percentage for the given region and time slab
            
        Raises:
            ValueError: If the region is not found or hours < 2
        """
        region_lower = region.lower()
        
        if hours < 2:
            raise ValueError(f"Hours must be >= 2, got {hours}")
        
        # Determine which slab enum to use based on hours
        if 2 <= hours < 24:
            target_enum_suffix = "2_24"
        elif 24 <= hours < 48:
            target_enum_suffix = "24_48"
        else:  # 48+
            target_enum_suffix = "48_PLUS"
        
        # Find the matching enum value
        for pricing_config in cls:
            config_region, percentage = pricing_config.value
            enum_name = pricing_config.name
            
            if (config_region == region_lower and 
                enum_name.endswith(target_enum_suffix)):
                return percentage
        
        raise ValueError(f"No time slab pricing configuration found for region '{region}'")
    
    @classmethod
    def get_all_slabs_for_region(cls, region: str) -> dict:
        """
        Get all time slab pricing for a specific region.
        
        Args:
            region (str): The region name
            
        Returns:
            dict: Dictionary with slab ranges as keys and percentages as values
        """
        region_lower = region.lower()
        result = {}
        
        for pricing_config in cls:
            config_region, percentage = pricing_config.value
            enum_name = pricing_config.name
            
            if config_region == region_lower:
                # Extract slab range from enum name
                if enum_name.endswith("2_24"):
                    slab_range = "2-24"
                elif enum_name.endswith("24_48"):
                    slab_range = "24-48"
                elif enum_name.endswith("48_PLUS"):
                    slab_range = "48+"
                else:
                    continue
                
                result[slab_range] = percentage
        
        return result
    
    @classmethod
    def get_supported_regions(cls) -> list:
        """
        Get list of all supported regions for time slab pricing.
        
        Returns:
            list: List of supported region names
        """
        regions = set()
        for pricing_config in cls:
            config_region, _ = pricing_config.value
            regions.add(config_region)
        
        return sorted(list(regions))

class PeakDojPricing(Enum):
    """
    Configuration class for peak DOJ (Date of Journey) pricing.
    Format: (region, start_date, end_date, percentage)
    Date format: (year, month, day)
    """
    # Colombia peak period pricing
    COLOMBIA_PEAK_1 = ("colombia", (2025, 7, 27), (2025, 7, 29), 10.0)
    COLOMBIA_PEAK_2 = ("colombia", (2025, 12, 20), (2025, 12, 31), 15.0)
    COLOMBIA_PEAK_3 = ("colombia", (2025, 8, 15), (2025, 8, 17), 12.0)
    
    # Peru peak period pricing
    PERU_PEAK_1 = ("peru", (2025, 7, 28), (2025, 7, 30), 10.0)
    PERU_PEAK_2 = ("peru", (2025, 9, 15), (2025, 9, 18), 11.0)
    PERU_PEAK_3 = ("peru", (2025, 12, 24), (2025, 12, 26), 14.0)
    
    @classmethod
    def get_peak_pricing_for_date(cls, region: str, journey_date) -> float:
        """
        Get peak pricing percentage for a specific region and journey date.
        
        Args:
            region (str): The region name (e.g., 'colombia', 'peru')
            journey_date (datetime): The journey date to check
            
        Returns:
            float: The peak pricing percentage if date falls in peak period, 0.0 otherwise
        """
        from datetime import datetime
        
        region_lower = region.lower()
        
        # Convert journey_date to date only for comparison
        if isinstance(journey_date, datetime):
            journey_date_only = journey_date.date()
        else:
            journey_date_only = journey_date
        
        highest_peak_percentage = 0.0
        
        for peak_config in cls:
            config_region, start_date_tuple, end_date_tuple, percentage = peak_config.value
            
            if config_region == region_lower:
                # Convert tuple dates to datetime.date objects
                start_date = datetime(*start_date_tuple).date()
                end_date = datetime(*end_date_tuple).date()
                
                # Check if journey date falls within this peak period
                if start_date <= journey_date_only <= end_date:
                    # Return the highest percentage if multiple peaks overlap
                    highest_peak_percentage = max(highest_peak_percentage, percentage)
        
        return highest_peak_percentage
    
    @classmethod
    def get_all_peak_periods_for_region(cls, region: str) -> list:
        """
        Get all peak periods for a specific region.
        
        Args:
            region (str): The region name
            
        Returns:
            list: List of dictionaries with peak period details
        """
        from datetime import datetime
        
        region_lower = region.lower()
        result = []
        
        for peak_config in cls:
            config_region, start_date_tuple, end_date_tuple, percentage = peak_config.value
            
            if config_region == region_lower:
                start_date = datetime(*start_date_tuple).date()
                end_date = datetime(*end_date_tuple).date()
                
                result.append({
                    "start_date": start_date,
                    "end_date": end_date,
                    "percentage": percentage,
                    "period_name": peak_config.name
                })
        
        return result
    
    @classmethod
    def check_if_peak_period(cls, region: str, journey_date) -> dict:
        """
        Check if the given date falls in any peak period and return details.
        
        Args:
            region (str): The region name
            journey_date (datetime): The journey date to check
            
        Returns:
            dict: Peak period details if found, empty dict otherwise
        """
        from datetime import datetime
        
        region_lower = region.lower()
        
        # Convert journey_date to date only for comparison
        if isinstance(journey_date, datetime):
            journey_date_only = journey_date.date()
        else:
            journey_date_only = journey_date
        
        for peak_config in cls:
            config_region, start_date_tuple, end_date_tuple, percentage = peak_config.value
            
            if config_region == region_lower:
                # Convert tuple dates to datetime.date objects
                start_date = datetime(*start_date_tuple).date()
                end_date = datetime(*end_date_tuple).date()
                
                # Check if journey date falls within this peak period
                if start_date <= journey_date_only <= end_date:
                    return {
                        "is_peak": True,
                        "period_name": peak_config.name,
                        "start_date": start_date,
                        "end_date": end_date,
                        "percentage": percentage
                    }
        
        return {"is_peak": False}
    
    @classmethod
    def get_supported_regions(cls) -> list:
        """
        Get list of all supported regions for peak DOJ pricing.
        
        Returns:
            list: List of supported region names
        """
        regions = set()
        for peak_config in cls:
            config_region, _, _, _ = peak_config.value
            regions.add(config_region)
        
        return sorted(list(regions))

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