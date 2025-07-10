"""
Simple test to verify schema loading and AI validator functionality
"""

import sys
import os
from pathlib import Path

# Add the parent directory to Python path
sys.path.append(str(Path(__file__).parent))

from services.ai_response_validator import AIResponseValidator

def test_schema_loading():
    """Test schema loading functionality"""
    
    print("Testing Schema Loading...")
    print("=" * 50)
    
    # Initialize validator
    validator = AIResponseValidator()
    
    # Test loading ferry_routes schema
    print("\n1. Testing ferry_routes schema loading:")
    ferry_schema = validator.load_schema("ferry_routes")
    if ferry_schema:
        print("   ✓ Ferry routes schema loaded successfully")
        print(f"   - API Name: {ferry_schema.get('api_name', 'Not specified')}")
        print(f"   - Description: {ferry_schema.get('description', 'Not specified')}")
        print(f"   - Version: {ferry_schema.get('version', 'Not specified')}")
    else:
        print("   ✗ Failed to load ferry routes schema")
    
    # Test loading bus_routes schema
    print("\n2. Testing bus_routes schema loading:")
    bus_schema = validator.load_schema("bus_routes")
    if bus_schema:
        print("   ✓ Bus routes schema loaded successfully")
        print(f"   - API Name: {bus_schema.get('api_name', 'Not specified')}")
        print(f"   - Description: {bus_schema.get('description', 'Not specified')}")
        print(f"   - Version: {bus_schema.get('version', 'Not specified')}")
    else:
        print("   ✗ Failed to load bus routes schema")
    
    # Test loading non-existent schema
    print("\n3. Testing non-existent schema loading:")
    non_existent_schema = validator.load_schema("non_existent_api")
    if not non_existent_schema:
        print("   ✓ Correctly handled non-existent schema")
    else:
        print("   ✗ Unexpected behavior for non-existent schema")
    
    return ferry_schema, bus_schema

def test_basic_validation():
    """Test basic validation functionality"""
    
    print("\n\nTesting Basic Validation...")
    print("=" * 50)
    
    validator = AIResponseValidator()
    
    # Test data
    test_response = {
        "status": "success",
        "data": {
            "routes": [
                {
                    "id": 123,
                    "name": "Ferry Route A",
                    "source": "Port A",
                    "destination": "Port B",
                    "departure_time": "2025-07-09T10:00:00Z",
                    "arrival_time": "2025-07-09T12:00:00Z",
                    "price": 25.5,
                    "available_seats": 100
                }
            ],
            "total_routes": 1,
            "page": 1,
            "per_page": 10
        }
    }
    
    print("\nValidating ferry_routes response...")
    
    try:
        report = validator.validate_response("ferry_routes", test_response)
        
        print(f"✓ Validation completed successfully")
        print(f"   - Overall Status: {report.overall_status}")
        print(f"   - Total Checks: {report.total_checks}")
        print(f"   - Passed: {report.passed_validations}")
        print(f"   - Failed: {report.failed_validations}")
        print(f"   - Warnings: {report.warnings}")
        
        # Show first few validation results
        if report.validation_results:
            print("\n   First few validation results:")
            for i, result in enumerate(report.validation_results[:3]):
                print(f"   {i+1}. {result.check_name}: {result.status}")
                print(f"      {result.message}")
        
        return True
        
    except Exception as e:
        print(f"✗ Validation failed with error: {e}")
        return False

if __name__ == "__main__":
    print("AI Response Validator - Schema Loading Test")
    print("=" * 60)
    
    # Test schema loading
    ferry_schema, bus_schema = test_schema_loading()
    
    # Test basic validation (only if schema loading worked)
    if ferry_schema:
        test_basic_validation()
    else:
        print("\nSkipping validation test due to schema loading issues")
    
    print("\n" + "=" * 60)
    print("Test completed!")
