# Omega Ferry API Automation Framework

## Overview
This document provides the complete automation framework structure for the Omega Ferry API testing, following the standardized framework patterns outlined in the procedure documentation.

## Framework Structure

### Regional Directory Structure
```
omega/
├── config/
│   ├── codebase_api_map.json      # Maps APIs to codebases
│   ├── env.json                   # Environment configurations
│   ├── global_config.json         # Global API configurations
│   ├── path_config.json           # Path parameter configurations
│   └── channel_headers/           # Platform-specific headers
│       ├── android.json
│       ├── ios.json
│       ├── web.json
│       └── mweb.json
├── schema/
│   ├── android/                   # Android Pydantic schemas
│   ├── ios/                       # iOS Pydantic schemas
│   ├── web/                       # Web Pydantic schemas
│   └── mweb/                      # Mobile web Pydantic schemas
├── WorkFlowTests/
│   ├── ferry-booking-flow/
│   │   ├── single-passenger-booking/
│   │   │   ├── metadata.json
│   │   │   ├── execution_sequence.json
│   │   │   ├── dependency.json
│   │   │   ├── requests/          # cURL files for each API
│   │   │   └── validations/       # Platform-specific validation CSV
│   │   └── multi-passenger-booking/
│   └── ferry-search-flow/
│       └── basic-search/
└── reports/
    └── merged_reports/
```

## API Configuration

### Codebase Mapping
- **omega**: Core ferry APIs (search, details, seatlayout, booking)
- **ferry_search**: Search-related APIs
- **ferry_booking**: Booking-related APIs
- **core**: Common APIs (payment, cancellation, refund)
- **neon**: User management APIs

### Environment Configuration
- **prod**: https://capi.redbus.com
- **release**: https://capirelease.redbus.com
- **test**: https://capipp.redbus.com
- **feature**: https://capifeature.redbus.com

### Global Configuration Features
- **JSONPath-like data extraction** using `[*]` notation
- **Path grouping by depth level** for optimal performance
- **Conditional data filtering** before storage
- **Dynamic path parameter replacement**
- **Request payload parameter replacement**

## Test Flows

### Ferry Booking Flow - Single Passenger
**APIs**: ferry_search → ferry_seatlayout → ferry_mpaxattribute → ferry_create → ferry_info → ferry_payment

**Data Flow**:
1. Search extracts route, service, fare, boarding/dropping point data
2. Seatlayout extracts available seat information
3. Create booking uses extracted data for order creation
4. Payment processes using order information

### Ferry Booking Flow - Multi Passenger
**APIs**: Same as single passenger with enhanced passenger data handling

### Ferry Search Flow - Basic Search
**APIs**: ferry_search (standalone validation)

## Platform Support
- **Android**: Mobile app validation with device-specific headers
- **iOS**: iOS app validation with platform-specific headers
- **Web**: Desktop web validation
- **mWeb**: Mobile web validation

## Validation Strategy
- **Field Path Validation**: JSONPath expressions for field access
- **Type Validation**: Data type checking (string, number, boolean)
- **Null/NotNull Validation**: Presence validation
- **Range Validation**: Numeric range checking
- **Boolean Validation**: True/false value checking

## Key Features

### Configuration Merge Pattern
- **Global Config**: Common API configurations (parent)
- **Dependency Config**: Scenario-specific overrides (child)
- **Runtime Merge**: Child overrides parent during execution

### Dynamic Parameter Replacement
- **URL Path Parameters**: `{data_group.field_name}` replacement
- **Request Body Parameters**: Payload data replacement
- **Query Parameters**: URL query string replacement
- **Headers**: Dynamic header value replacement

### Data Extraction Rules
- **Root Level Data**: Direct field access
- **Array Level Data**: `[*]` notation for array traversal
- **Nested Array Data**: Multiple `[*]` for deep nesting
- **Conditional Extraction**: Filter-based data selection

## Usage Instructions

### Running Tests
1. Configure environment in `env.json`
2. Select appropriate codebase mapping
3. Execute test flows using framework runner
4. Review generated reports

### Adding New Test Cases
1. Create test case directory under appropriate flow
2. Define execution sequence
3. Configure dependency overrides
4. Create request cURL files
5. Define validation rules per platform

### Customizing Configurations
1. **Global changes**: Modify `global_config.json`
2. **Scenario changes**: Modify `dependency.json`
3. **Path changes**: Update `path_config.json`
4. **Environment changes**: Update `env.json`

## Implementation Status
✅ **Completed**:
- Complete directory structure
- Configuration files with proper JSONPath-like syntax
- Schema files for all platforms
- Single passenger booking flow
- Multi passenger booking flow template
- Basic search flow
- Validation files for key platforms
- Request cURL files
- Channel-specific headers

🔄 **Ready for Enhancement**:
- Additional test scenarios
- More validation rules
- Extended API coverage
- Performance test configurations
- Error scenario testing

## Next Steps
1. **Validate Configuration**: Test configuration merge and parameter replacement
2. **Execute Test Flow**: Run single passenger booking end-to-end
3. **Enhance Coverage**: Add more test scenarios and edge cases
4. **Integrate CI/CD**: Setup automated execution pipeline
5. **Add Monitoring**: Implement test execution monitoring

This framework provides a solid foundation for comprehensive ferry API testing following the established patterns and best practices of the automation framework.
