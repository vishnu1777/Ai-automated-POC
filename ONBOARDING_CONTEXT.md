# API Testing Framework Onboarding Context

## Overview
This document provides comprehensive context for onboarding new API flows into the RB-CAPI automation framework. The framework follows a structured approach similar to the India implementation with clear separation of concerns across different components.

## Framework Architecture

### Directory Structure Pattern
Each region/country follows this standardized structure:
```
{REGION_NAME}/
├── config/
│   ├── codebase_api_map.json      # Maps APIs to their respective codebases
│   ├── env.json                   # Environment configurations and base URLs
│   ├── global_config.json         # API-specific configurations and data extraction rules
│   ├── path_config.json           # Path configurations for the region
│   └── channel_headers/           # Channel-specific header configurations
├── schema/
│   ├── android/                   # Pydantic schema models for Android platform
│   ├── ios/                       # Pydantic schema models for iOS platform
│   ├── mweb/                      # Pydantic schema models for mobile web
│   └── web/                       # Pydantic schema models for web platform
├── WorkFlowTests/
│   └── {flow-name}/
│       └── {test-case-name}/
│           ├── metadata.json      # Test case metadata
│           ├── execution_sequence.json  # Order of API execution
│           ├── dependency.json    # Dependencies between APIs
│           ├── requests/          # cURL files for each API
│           └── validations/       # Validation rules per platform
└── reports/                       # Generated test reports
```

### Core Components

#### 1. Configuration Files

##### codebase_api_map.json
Maps APIs to their respective codebases for proper routing:
```json
{
    "codebases": {
        "pivot": ["seatlayout", "createorder", "orderinfo", "ticketv2info"],
        "search": ["routes", "oi"],
        "core": ["payment", "v1cancel"],
        "neon": ["neon_users_pi_mapping", "neon-prod"]
    }
}
```

##### env.json
Environment configurations with base URLs:
```json
{
  "environments": {
    "prod": {"base_url": "https://capi.redbus.com"},
    "release": {"base_url": "https://capirelease.redbus.com"},
    "test": {"base_url": "https://capipp.redbus.com"},
    "feature": {"base_url": "https://capifeature.redbus.com"}
  },
  "conditional_env_switch": {
    "core_release_sanity": {
      "code_base": "core",
      "base_url": "https://capirelease.redbus.com"
    }
  }
}
```

##### global_config.json
API-specific configurations for data extraction and processing. This is the heart of the framework's data flow management using `resolve_path_with_arrays` method:

```json
{
    "routes": {
        "store": {
            "inventory_data": {
                "json_paths": {
                    "routeId": "inventories[*].routeId",
                    "operatorId": "inventories[*].operatorId",
                    "srcId": "parentSrcCityId",
                    "dstId": "parentDstCityId"
                }
            }
        }
    },
    "seatlayout": {
        "replace_path_params": true,
        "store": {
            "seat_level_data": {
                "json_paths": {
                    "seatNo": "services[*].seatlist[*].Id",
                    "isAvailable": "services[*].seatlist[*].IsAvailable",
                    "seatType": "services[*].seatlist[*].seatType"
                },
                "condition": [
                    {
                        "flag_path": "services[*].seatlist[*].IsAvailable",
                        "expected_values": [true]
                    }
                ]
            },
            "fare_level_data": {
                "json_paths": {
                    "currency": "services[*].seatlist[*].fares.currencyType",
                    "totalFare": "services[*].seatlist[*].fares.totalFare",
                    "baseFare": "services[*].seatlist[*].fares.baseFare"
                }
            },
            "service_nested_data": {
                "json_paths": {
                    "serviceId": "services[*].seatlist[*].serviceDetails[*].id",
                    "serviceName": "services[*].seatlist[*].serviceDetails[*].name"
                }
            },
            "source_destination_data": {
                "json_paths": {
                    "srcId": "FromCityId",
                    "dstId": "ToCityId",
                    "srcName": "FromCity",
                    "dstName": "ToCity"
                }
            }
        }
    },
    "createorder": {
        "replace_path_params": true,
        "store": {
            "order_data": {
                "json_paths": {
                    "orderId": "orderId",
                    "bookingId": "bookingId",
                    "totalAmount": "totalAmount"
                }
            }
        }
    }
}
```

#### Understanding Global Config Components

##### 1. The "store" Mechanism
The `store` configuration defines what data to extract from API responses using `resolve_path_with_arrays` method and save for later use:

**Purpose**: Extract specific values from API responses to use in subsequent API calls
**Structure**:
```json
"store": {
    "data_group_name": {
        "json_paths": {
            "variable_name": "path.to.field"  // No $ prefix, using resolve_path_with_arrays
        },
        "condition": [  // Optional filtering conditions
            {
                "flag_path": "path.to.boolean.field",
                "expected_values": [true, false]
            }
        ]
    }
}
```

**Path Grouping Strategy**:
Group paths by their depth level for optimal performance and logical organization:

1. **Same Level Paths** (Group together):
   ```json
   "seat_basic_info": {
       "json_paths": {
           "seatId": "services[*].seatlist[*].Id",
           "isAvailable": "services[*].seatlist[*].IsAvailable", 
           "seatType": "services[*].seatlist[*].seatType",
           "isBus": "services[*].seatlist[*].isBus"
       }
   }
   ```

2. **Deeper Level Paths** (Separate group):
   ```json
   "seat_service_details": {
       "json_paths": {
           "serviceId": "services[*].seatlist[*].serv[*].id",
           "serviceName": "services[*].seatlist[*].serv[*].name"
       }
   }
   ```

**Example Flow**:
1. `routes` API returns bus inventory data
2. Framework extracts `routeId`, `operatorId` using resolve_path_with_arrays
3. Stored values: `{routeId: "12345", operatorId: "67890"}`
4. These values become available for use in subsequent APIs

##### 2. The "replace_path_params" Mechanism
When set to `true`, enables dynamic URL path parameter replacement:

**Purpose**: Replace URL path parameters with values extracted from previous API responses
**Example**:
- Original URL: `/api/seatlayout/{routeId}/{operatorId}`
- After replacement: `/api/seatlayout/12345/67890`
- Values come from stored data from previous `routes` API call

##### 3. Conditional Data Extraction
Filter data based on conditions before storing using resolve_path_with_arrays:
```json
"condition": [
    {
        "flag_path": "services[*].seatlist[*].IsAvailable",
        "expected_values": [true]
    }
]
```
This ensures only available seats are extracted and stored.

#### API Stitching Process

The framework stitches APIs together through a sophisticated data flow mechanism:

##### Step-by-Step API Stitching:

1. **Execution Sequence**: APIs are called in the order defined in `execution_sequence.json`
2. **Data Extraction**: After each API call, the framework extracts data using `global_config.json` rules
3. **Data Storage**: Extracted data is stored in a global store accessible to subsequent APIs
4. **Parameter Replacement**: When the next API is called, stored values replace placeholders in:
   - URL path parameters
   - Request body parameters
   - Query parameters
   - Headers

##### Example Complete Flow:

```json
// execution_sequence.json
[
    "routes:post",      // Step 1: Search for routes
    "seatlayout:get",   // Step 2: Get seat layout for selected route
    "createorder:post", // Step 3: Create order with selected seat
    "payment:post"      // Step 4: Process payment for the order
]
```

**Step 1 - Routes API**:
```bash
POST /api/routes
Response: {
    "inventories": [
        {
            "routeId": "RT123",
            "operatorId": "OP456",
            "serviceName": "Express Bus"
        }
    ],
    "parentSrcCityId": "SRC789",
    "parentDstCityId": "DST012"
}
```
**Stored Data**: `{routeId: "RT123", operatorId: "OP456", srcId: "SRC789", dstId: "DST012"}`

**Step 2 - Seatlayout API**:
```bash
GET /api/seatlayout/{routeId}/{operatorId}
# Framework replaces: GET /api/seatlayout/RT123/OP456
Response: {
    "services": [
        {
            "seatlist": [
                {
                    "Id": "A1",
                    "IsAvailable": true,
                    "fares": {"currencyType": "INR"}
                }
            ]
        }
    ],
    "FromCityId": "SRC789",
    "ToCityId": "DST012"
}
```
**Stored Data**: `{seatNo: "A1", currency: "INR", srcId: "SRC789", dstId: "DST012"}`

**Step 3 - CreateOrder API**:
```bash
POST /api/createorder
Request Body: {
    "routeId": "{routeId}",        # Replaced with "RT123"
    "operatorId": "{operatorId}",  # Replaced with "OP456"
    "seatNo": "{seatNo}",          # Replaced with "A1"
    "currency": "{currency}"       # Replaced with "INR"
}
```

##### Advanced Configuration Features:

**Multiple Data Groups with Proper Path Grouping**:
```json
"seatlayout": {
    "store": {
        "seat_basic_data": {
            "json_paths": {
                "seatNo": "services[*].seatlist[*].Id",
                "isAvailable": "services[*].seatlist[*].IsAvailable",
                "seatType": "services[*].seatlist[*].seatType"
            }
        },
        "fare_data": {
            "json_paths": {
                "fare": "services[*].seatlist[*].fares.totalFare",
                "currency": "services[*].seatlist[*].fares.currencyType",
                "baseFare": "services[*].seatlist[*].fares.baseFare"
            }
        },
        "service_nested_data": {
            "json_paths": {
                "serviceId": "services[*].seatlist[*].serviceDetails[*].id",
                "serviceName": "services[*].seatlist[*].serviceDetails[*].name"
            }
        },
        "location_data": {
            "json_paths": {
                "pickupPoints": "pickupPoints[*].id",
                "dropPoints": "dropPoints[*].id"
            }
        }
    }
}
```

**Array Handling with resolve_path_with_arrays**:
```json
"json_paths": {
    "seatNo": "services[*].seatlist[*].Id"  // Extracts array of seat IDs
}
```
Framework can handle:
- First element: `{seatNo: "A1"}`
- Random element: `{seatNo: "B5"}`
- All elements: `{seatNo: ["A1", "A2", "B1", "B2"]}`

**Conditional Extraction with Multiple Conditions and Proper Path Grouping**:
```json
"condition": [
    {
        "flag_path": "services[*].seatlist[*].IsAvailable",
        "expected_values": [true]
    },
    {
        "flag_path": "services[*].seatlist[*].seatType",
        "expected_values": ["seater", "sleeper"]
    }
]
```

**Path Grouping Best Practices**:
1. **Same Level Grouping**: Group paths that traverse the same array depth
   ```json
   // Good: All at services[*].seatlist[*] level
   "basic_seat_info": {
       "json_paths": {
           "seatId": "services[*].seatlist[*].Id",
           "isAvailable": "services[*].seatlist[*].IsAvailable",
           "seatType": "services[*].seatlist[*].seatType",
           "isBus": "services[*].seatlist[*].isBus"
       }
   }
   ```

2. **Separate Deep Level Paths**: Create separate groups for deeper nested paths
   ```json
   // Separate group for deeper nesting
   "deep_service_data": {
       "json_paths": {
           "serviceId": "services[*].seatlist[*].serv[*].id",
           "serviceName": "services[*].seatlist[*].serv[*].name"
       }
   }
   ```

#### 2. Test Flow Structure

##### execution_sequence.json
Defines the order of API execution in a flow:
```json
[
    "routes:post",
    "seatlayout:get",
    "createorder:post",
    "orderinfo:post",
    "payment:post",
    "ticketv2info:get",
    "checkcancel:post",
    "v2iscancellable:post",
    "v1cancel:post",
    "refundstatus:post"
]
```

##### dependency.json
Serves as a child configuration that merges with global_config.json (parent configuration). This file contains scenario-specific overrides and additional configurations:

**Configuration Merge Pattern**:
- **Parent**: `global_config.json` - Contains common API configurations for all test scenarios
- **Child**: `dependency.json` - Contains scenario-specific overrides and additional data
- **Merge Behavior**: Child configurations override parent when the same keys exist

**Purpose**:
```json
{
    "ferry_routes": {
        "store": {
            "scenario_specific_data": {
                "json_paths": {
                    "customField": "$.custom.path.for.this.scenario"
                }
            }
        }
    },
    "ferry_seatlayout": {
        "store": {
            "route_data": {
                "json_paths": {
                    "routeId": "$.different.path.for.this.scenario"  // Overrides global_config
                }
            }
        }
    }
}
```

**Examples of Child Overrides**:
- Different JSONPath expressions for specific test scenarios
- Additional data extraction rules for edge cases
- Scenario-specific conditional logic
- Custom validation requirements

##### requests/ folder
Contains cURL files for each API call. Example structure:
- `routes.curl` - Search routes API
- `seatlayout.curl` - Seat layout API
- `createorder.curl` - Order creation API
- `payment.curl` - Payment processing API

##### validations/ folder
Platform-specific validation rules in CSV format:
```
validations/
├── android/
│   ├── routes.csv
│   ├── seatlayout.csv
│   └── createorder.csv
├── ios/
├── mweb/
└── web/
```

#### 3. Validation CSV Format
CSV files contain validation rules with these columns:
- `FieldPath` - JSONPath to the field
- `IsNull` - Check if field is null
- `IsNotNull` - Check if field is not null
- `GreaterThanZero` - Check if numeric field > 0
- `checkBoolTrue` - Check if boolean field is true
- `checkBoolFalse` - Check if boolean field is false
- `CheckNegative` - Check if field is negative
- `InBetweenValue` - Check if field is within range
- `IsInstance` - Check field type
- `Valuematch` - Check specific value match
- `checkLength` - Check field length
- `Type` - Field type validation
- `ReadRow` - Whether to read this row

Example:
```csv
FieldPath,IsNull,IsNotNull,GreaterThanZero,checkBoolTrue,checkBoolFalse,CheckNegative,InBetweenValue,IsInstance,Valuematch,checkLength,Type,ReadRow
inventories[0].busType,,Yes,,,,,,,,,Yes,Yes
inventories[0].serviceName,,Yes,,,,,,,,,Yes,Yes
```

#### 4. Schema Files
Pydantic models generated from OpenAPI specs, stored as Python files in the schema directory for each platform.

## Flow Types in India Implementation

### Available Flow Categories:
1. **Authentication Flows** (`auth/`)
2. **Booking Flows**:
   - Single passenger funnel (`singlepax-funnel/`)
   - Multi-passenger funnel (`multipax-funnel/`)
   - Pre-booking funnel (`pre-booking-funnel/`)
3. **Filter & Sort Flows** (`bp_dp_filters/`, `sorts/`)
4. **Offer Evaluation** (`offer-evaluation/`)
5. **BTT Funnel** (`btt-funnel/`)
6. **Specific Test Cases** (`INDT_11103/`)

### Common API Patterns:
- **Search APIs**: `routes`, `oi`
- **Booking APIs**: `seatlayout`, `createorder`, `orderinfo`, `payment`
- **Post-booking APIs**: `ticketv2info`, `checkcancel`, `v2iscancellable`
- **Cancellation APIs**: `v1cancel`, `refundstatus`

## Configuration Merge Architecture

### Parent-Child Configuration Pattern
The framework uses a sophisticated configuration merge system to handle both common and scenario-specific requirements:

#### Global Config (Parent) - `global_config.json`
- Contains **common API configurations** used across all test scenarios
- Defines standard data extraction patterns for each API
- Provides baseline behavior for all test flows
- Located at: `{REGION}/config/global_config.json`

#### Dependency Config (Child) - `dependency.json`
- Contains **scenario-specific overrides** and additional configurations
- Allows customization without modifying the global configuration
- Located at: `{REGION}/WorkFlowTests/{flow-name}/{test-case}/dependency.json`

#### Merge Behavior
1. **Framework loads** global_config.json as the base configuration
2. **Framework loads** dependency.json for the specific test scenario
3. **Child overrides parent** when the same configuration keys exist
4. **Child adds new** scenario-specific configurations
5. **Result is merged** configuration used for test execution

#### Example Merge Process

**Global Config (Parent)**:
```json
{
    "ferry_routes": {
        "store": {
            "route_data": {
                "json_paths": {
                    "routeId": "inventories[*].routeId",
                    "operatorId": "inventories[*].operatorId"
                }
            }
        }
    },
    "ferry_seatlayout": {
        "replace_path_params": true,
        "store": {
            "seat_basic_info": {
                "json_paths": {
                    "seatNo": "services[*].seatlist[*].Id",
                    "isAvailable": "services[*].seatlist[*].IsAvailable",
                    "seatType": "services[*].seatlist[*].seatType"
                }
            }
        }
    }
}
```

**Dependency Config (Child)**:
```json
{
    "ferry_routes": {
        "store": {
            "route_data": {
                "json_paths": {
                    "operatorId": "inventories[0].operatorId",  // Override: Take first operator only
                    "specialOffer": "inventories[*].offers[*].id"  // Addition: Extract offer data
                }
            }
        }
    },
    "ferry_payment": {
        "store": {
            "payment_scenario": {
                "json_paths": {
                    "paymentMethod": "preferredPaymentMethod"  // Addition: New API config
                }
            }
        }
    }
}
```

**Merged Result**:
```json
{
    "ferry_routes": {
        "store": {
            "route_data": {
                "json_paths": {
                    "routeId": "inventories[*].routeId",        // From parent
                    "operatorId": "inventories[0].operatorId", // Overridden by child
                    "specialOffer": "inventories[*].offers[*].id"  // Added by child
                }
            }
        }
    },
    "ferry_seatlayout": {
        "replace_path_params": true,  // From parent
        "store": {
            "seat_basic_info": {
                "json_paths": {
                    "seatNo": "services[*].seatlist[*].Id",  // From parent
                    "isAvailable": "services[*].seatlist[*].IsAvailable",  // From parent
                    "seatType": "services[*].seatlist[*].seatType"  // From parent
                }
            }
        }
    },
    "ferry_payment": {
        "store": {
            "payment_scenario": {
                "json_paths": {
                    "paymentMethod": "preferredPaymentMethod"  // Added by child
                }
            }
        }
    }
}
```

#### Benefits of Merge Architecture

1. **Maintainability**: Common configurations in one place
2. **Flexibility**: Scenario-specific customizations without affecting global config
3. **Reusability**: Global patterns can be reused across multiple test scenarios
4. **Isolation**: Test-specific changes don't impact other tests
5. **Scalability**: Easy to add new scenarios with minimal configuration

#### Use Cases for Child Overrides

1. **Different Data Selection**:
   ```json
   // Parent: Extract all routes
   "routeId": "inventories[*].routeId"
   
   // Child: Extract only first route for single-selection scenario
   "routeId": "inventories[0].routeId"
   ```

2. **Additional Data Requirements**:
   ```json
   // Child adds scenario-specific data extraction
   "premiumFeatures": "inventories[*].premiumServices[*].id"
   ```

3. **Conditional Logic Changes with Path Grouping**:
   ```json
   // Parent: Extract available seats (same level grouping)
   "seat_basic_data": {
       "json_paths": {
           "seatId": "services[*].seatlist[*].Id",
           "isAvailable": "services[*].seatlist[*].IsAvailable"
       },
       "condition": [{"flag_path": "services[*].seatlist[*].IsAvailable", "expected_values": [true]}]
   }
   
   // Child: Extract premium available seats (same level + additional condition)
   "seat_basic_data": {
       "json_paths": {
           "seatId": "services[*].seatlist[*].Id",
           "isAvailable": "services[*].seatlist[*].IsAvailable", 
           "seatType": "services[*].seatlist[*].seatType"
       },
       "condition": [
           {"flag_path": "services[*].seatlist[*].IsAvailable", "expected_values": [true]},
           {"flag_path": "services[*].seatlist[*].seatType", "expected_values": ["premium"]}
       ]
   }
   ```

4. **Custom Replacement Logic**:
   ```json
   // Child adds scenario-specific parameter replacement
   "replace": {
       "custom_scenario_data": {
           "json_paths": {
               "route_data.routeId": "items[*].customRouteField"
           }
       }
   }
   ```

## Framework Features

### 1. Dynamic Configuration
- Environment switching based on codebase
- Path parameter replacement
- Data extraction and storage between API calls
- Conditional logic based on response data

### 2. Multi-platform Support
- Separate validation rules for Android, iOS, mWeb, and Web
- Platform-specific schema validation
- Channel-specific headers

### 3. Test Execution
- Sequential API execution based on execution_sequence.json
- Data passing between dependent APIs
- Comprehensive validation and reporting
- Parallel execution support

### 4. Reporting
- HTML reports with detailed results
- Merged reports across multiple test runs
- Error tracking and debugging information

## Onboarding Process

### Step 1: Prepare Input Files
You will need to provide:
1. **cURL files** - Complete cURL commands for each API in the flow
2. **Test case definitions** - Scenarios to be tested
3. **OpenAPI specifications** - For schema generation and validation rules

### Step 2: Directory Structure Setup
Create the following structure:
```
{NEW_REGION}/
├── config/
├── schema/
├── WorkFlowTests/
│   └── {your-flow-name}/
│       └── {your-test-case}/
│           ├── requests/
│           └── validations/
└── reports/
```

### Configuration Generation
Based on your inputs, generate:
1. `codebase_api_map.json` - Map APIs to codebases
2. `env.json` - Environment configurations
3. `global_config.json` - Common API configurations for all scenarios (parent configuration)
4. `execution_sequence.json` - API execution order
5. `dependency.json` - Scenario-specific overrides and additional configurations (child configuration)
6. Validation CSV files for each platform

### Step 4: Schema Generation
Generate Pydantic models from OpenAPI specs for each platform.

### Step 5: Request Files
Convert cURL commands to the framework's expected format.

## Best Practices

### 1. Naming Conventions
- Use lowercase with hyphens for directory names
- API names should match the actual endpoint names
- Test case names should be descriptive and unique

### 2. Configuration Management
- Keep environment-specific configurations in env.json
- Store **common, reusable** data extraction patterns in global_config.json (parent)
- Store **scenario-specific overrides** and customizations in dependency.json (child)
- Use meaningful path expressions with resolve_path_with_arrays (no $ prefix)
- **Path Grouping Strategy**:
  - Group paths by their array traversal depth for optimal performance
  - Same level paths: `services[*].seatlist[*].field1`, `services[*].seatlist[*].field2`
  - Deep level paths: `services[*].seatlist[*].nested[*].field` (separate group)
  - Root level paths: `fieldName`, `anotherField` (separate group)
- **Global Config Guidelines**:
  - Include standard data extraction patterns used across multiple scenarios
  - Define baseline API behaviors that most test cases will use
  - Keep configurations generic and widely applicable
- **Dependency Config Guidelines**:
  - Override global patterns only when scenario requires different behavior
  - Add new data extraction rules specific to the test scenario
  - Include edge case handling and custom validation logic
  - Keep scenario-specific business logic separate from global patterns

### 3. Validation Strategy
- Define comprehensive validation rules for critical fields
- Use platform-specific validations where responses differ
- Include both positive and negative test cases

### 4. Error Handling
- Define proper error scenarios in validation files
- Include timeout and retry configurations
- Handle dependent API failures gracefully

## Data Flow and Parameter Replacement Mechanisms

### Global Store Management
The framework maintains a global store that accumulates data across API calls:

```python
# Conceptual representation of global store
global_store = {
    "routeId": "RT123",
    "operatorId": "OP456", 
    "seatNo": "A1",
    "orderId": "ORD789",
    "bookingId": "BK012",
    "currency": "INR"
}
```

### Parameter Replacement Types

#### 1. URL Path Parameter Replacement
**Configuration**: `"replace_path_params": true`
**Example**:
```
Original URL: /api/seatlayout/{routeId}/{operatorId}
Replaced URL: /api/seatlayout/RT123/OP456
```

#### 2. Request Body Parameter Replacement
**In cURL files**:
```bash
curl --data '{
    "routeId": "{routeId}",
    "selectedSeats": ["{seatNo}"],
    "currency": "{currency}"
}'
```
**After replacement**:
```json
{
    "routeId": "RT123",
    "selectedSeats": ["A1"],
    "currency": "INR"
}
```

#### 3. Query Parameter Replacement
```bash
curl 'https://api.example.com/tickets?orderId={orderId}&bookingId={bookingId}'
# Becomes: https://api.example.com/tickets?orderId=ORD789&bookingId=BK012
```

#### 4. Header Parameter Replacement
```bash
curl --header 'X-Route-ID: {routeId}' \
     --header 'X-Operator-ID: {operatorId}'
```

### Data Extraction Strategies

#### 1. Simple Field Extraction
```json
"json_paths": {
    "orderId": "orderId"  // Direct field access using resolve_path_with_arrays
}
```

#### 2. Nested Field Extraction
```json
"json_paths": {
    "totalFare": "booking.payment.totalAmount"
}
```

#### 3. Array Element Extraction with Proper Grouping
```json
"same_level_paths": {
    "json_paths": {
        "firstSeatId": "seatLayout.seats[0].id",           // First element
        "allSeatIds": "seatLayout.seats[*].id",            // All elements  
        "seatTypes": "seatLayout.seats[*].type"            // Same level as seat IDs
    }
},
"deep_level_paths": {
    "json_paths": {
        "availableSeats": "seatLayout.seats[*].availability[*].status"  // Deeper nesting level
    }
}
```

#### 4. Conditional Extraction with Complex Logic and Path Grouping
```json
"store": {
    "premium_seats_basic": {
        "json_paths": {
            "premiumSeatId": "services[*].seatlist[*].Id",
            "isAvailable": "services[*].seatlist[*].IsAvailable",
            "seatType": "services[*].seatlist[*].seatType"
        },
        "condition": [
            {
                "flag_path": "services[*].seatlist[*].IsAvailable",
                "expected_values": [true]
            },
            {
                "flag_path": "services[*].seatlist[*].seatType", 
                "expected_values": ["premium", "luxury"]
            }
        ]
    },
    "premium_seats_deep": {
        "json_paths": {
            "serviceDetails": "services[*].seatlist[*].serviceInfo[*].details"
        }
    }
}
```

### Error Handling in Data Flow

#### 1. Missing Data Handling
When stored data is not available:
```json
// If {routeId} is not in global store
// Framework can:
// - Use default values
// - Skip the API call
// - Raise validation error
```

#### 2. Data Type Conversion
```json
"json_paths": {
    "fareAmount": "$.fare.amount",  // Extracted as string "150.50"
    // Framework converts to appropriate type based on usage
}
```

#### 3. Array Index Handling with resolve_path_with_arrays
```json
// For arrays, framework supports:
"seatNo": "seats[0].id",        // First element
"seatNo": "seats[-1].id",       // Last element  
"seatNo": "seats[random].id"    // Random element (if supported)
```

### Real-World Booking Flow Example with Configuration Merge

**Global Config (Common for all scenarios)**:
```json
{
    "routes": {
        "store": {
            "search_results": {
                "json_paths": {
                    "routeId": "inventories[*].routeId",
                    "operatorId": "inventories[*].operatorId",
                    "departureTime": "inventories[*].departureTime",
                    "arrivalTime": "inventories[*].arrivalTime"
                }
            }
        }
    },
    "seatlayout": {
        "replace_path_params": true,
        "store": {
            "seat_basic_data": {
                "json_paths": {
                    "seatNo": "services[*].seatlist[*].Id",
                    "isAvailable": "services[*].seatlist[*].IsAvailable"
                },
                "condition": [
                    {
                        "flag_path": "services[*].seatlist[*].IsAvailable",
                        "expected_values": [true]
                    }
                ]
            },
            "fare_data": {
                "json_paths": {
                    "seatFare": "services[*].seatlist[*].fares.totalFare"
                }
            }
        }
    }
}
```

**Dependency Config (Premium booking scenario)**:
```json
{
    "routes": {
        "store": {
            "search_results": {
                "json_paths": {
                    "routeId": "inventories[0].routeId",  // Override: Select first route only
                    "premiumFeatures": "inventories[0].premiumServices[*]"  // Addition: Premium data
                }
            }
        }
    },
    "seatlayout": {
        "store": {
            "seat_basic_data": {
                "json_paths": {
                    "seatNo": "services[*].seatlist[*].Id",
                    "isAvailable": "services[*].seatlist[*].IsAvailable",
                    "seatType": "services[*].seatlist[*].seatType"  // Addition: Include seat type
                },
                "condition": [  // Override: More restrictive conditions
                    {
                        "flag_path": "services[*].seatlist[*].IsAvailable",
                        "expected_values": [true]
                    },
                    {
                        "flag_path": "services[*].seatlist[*].seatType",
                        "expected_values": ["premium", "luxury"]
                    }
                ]
            }
        }
    }
}
```

**Merged Result Used by Framework**:
```json
{
    "routes": {
        "store": {
            "search_results": {
                "json_paths": {
                    "routeId": "inventories[0].routeId",           // From child (override)
                    "operatorId": "inventories[*].operatorId",     // From parent
                    "departureTime": "inventories[*].departureTime", // From parent
                    "arrivalTime": "inventories[*].arrivalTime",     // From parent
                    "premiumFeatures": "inventories[0].premiumServices[*]" // From child (addition)
                }
            }
        }
    },
    "seatlayout": {
        "replace_path_params": true,  // From parent
        "store": {
            "seat_basic_data": {
                "json_paths": {
                    "seatNo": "services[*].seatlist[*].Id",        // From child (inherited + enhanced)
                    "isAvailable": "services[*].seatlist[*].IsAvailable", // From child
                    "seatType": "services[*].seatlist[*].seatType"  // From child (addition)
                },
                "condition": [  // From child (override)
                    {
                        "flag_path": "services[*].seatlist[*].IsAvailable",
                        "expected_values": [true]
                    },
                    {
                        "flag_path": "services[*].seatlist[*].seatType",
                        "expected_values": ["premium", "luxury"]
                    }
                ]
            },
            "fare_data": {
                "json_paths": {
                    "seatFare": "services[*].seatlist[*].fares.totalFare" // From parent (unchanged)
                }
            }
        }
    }
}
```

**Execution Impact**:
- Routes API: Will extract only the first route instead of all routes
- Routes API: Will also extract premium features data
- Seatlayout API: Will only select premium/luxury available seats instead of any available seats
- Other configurations remain unchanged from global config

### Data Persistence Across Test Runs

#### 1. Session Storage
Data persists throughout a single test execution:
```
Test Start → routes → seatlayout → createorder → payment → Test End
Global Store: Available throughout the entire flow
```

#### 2. Cross-API Data Sharing
```json
// Data from routes API used in multiple subsequent APIs
"routes" → stores: {routeId, operatorId}
"seatlayout" → uses: {routeId, operatorId} → stores: {seatNo, bpId}  
"createorder" → uses: {routeId, operatorId, seatNo, bpId} → stores: {orderId}
"payment" → uses: {orderId} → stores: {transactionId}
```

#### 3. Data Validation Integration with Configuration Merge
```csv
# Validation files can reference stored data from merged configuration
FieldPath,Valuematch
orderId,{orderId}  # Validates response orderId matches stored orderId
totalAmount,{seatFare}  # Validates calculated amount matches seat fare
premiumFeatures,{premiumFeatures}  # Validates premium features (if added by child config)
```

**Configuration Priority in Validation**:
- Framework uses merged configuration for data extraction
- Validation references the final merged data store
- Child overrides affect what data is available for validation
- Scenario-specific validations can reference child-added data fields

This configuration merge mechanism ensures seamless API integration while maintaining flexibility for scenario-specific requirements, enabling complex end-to-end testing scenarios with both common and customized data passing between API calls.
