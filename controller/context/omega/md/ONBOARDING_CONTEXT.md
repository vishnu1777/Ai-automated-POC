# API Testing Framework Onboarding Context

## Overview
This document provides comprehensive context for onboarding new API flows into the RB-CAPI automation framework. The framework follows a structured approach similar to the India implementation with clear separation of concerns across different components.

## Framework Architecture

### Directory Structure Pattern
Each region/country follows this standardized structure:
```
controller/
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
Maps APIs to their respective codebases. The codebases listed here directly correspond to the conditional_env_switch entries in env.json:
```json
{
    "codebases": {
        "pivot": ["seatlayout", "createorder", "orderinfo", "ticketv2info"],
        "search": ["routes", "oi"],
        "core": ["payment", "v1cancel", "refundstatus"],
        "neon": ["neon_users_pi_mapping", "neon-prod"]
    }
}
```

**Important**: Each codebase key (pivot, search, core, neon) must have a corresponding entry in the `conditional_env_switch` section of env.json for environment switching to work properly.

##### env.json
Environment configurations with base URLs. **CRITICAL**: The environments section remains identical across all regions,strictly only `conditional_env_switch` varies:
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
    },
    "pivot_release_sanity": {
      "code_base": "pivot",
      "base_url": "https://capirelease.redbus.com"
    },
    "search_release_sanity": {
      "code_base": "search",
      "base_url": "https://capirelease.redbus.com"
    }
  },
  "date": {
    "format": "%Y-%m-%d",
    "default": 0,
    "custom": 5
  },
  "reschedule_date": {
    "format": "%Y-%m-%d",
    "default": 10,
    "custom": 10
  },
  "channels": {
    "mweb": false,
    "web": false,
    "android": true,
    "ios": false,
    "android-newuser": false
  },
  "enable_schema": false,
  "legacy_test_enabled": true,
  "active_language": "en",
  "modify_request": true,
  "enable_ai_test_generation": true,
  "online_payment": {
    "enabled": false,
    "use": "CC",
    "PI_AVAILABLE": [
      "CC",
      "DC"
    ]
  }
}
```

**Note**: Only the `conditional_env_switch` section varies between regions. The `environments` section is identical across all regions.

##### path_config.json
**CRITICAL RULE**: Path configurations must match exactly with the stored data groups from global_config.json or dependency.json. This file has a consistent structure across all regions - only the parameter values change:

```json
{
    "seatlayout": "/api/Bus/v2/SeatLayout/{inventory_data.routeId}/2025-07-10/{inventory_data.operatorId}",
    "payment": "/api/Payment/v1/{store_orderId.orderId}",
    "oi":"api/Bus/v3/OI/{inventory_data.srcId}/{inventory_data.dstId}/2025-07-10",
    "dynamicfilter-returninguser":"/api/Bus/v4/Filters/{inv_src_dst_returninguser.srcId}/{inv_src_dst_returninguser.dstId}/2025-07-10",
    "dynamicfilter-newuser":"/api/Bus/v4/Filters/{inv_src_dst_newuser.srcId}/{inv_src_dst_newuser.dstId}/2025-07-10",
    "seatlayout-newuser": "/api/Bus/v2/SeatLayout/{inventory_data_newuser.routeId}/2025-07-10/{inventory_data_newuser.operatorId}",
    "seatlayout-returninguser": "/api/Bus/v2/SeatLayout/{inventory_data_newuser.routeId}/2025-07-10/{inventory_data_newuser.operatorId}",
    "oofarebreakup-newuser": "/api/Bus/v3/OOFareBreakUp/{inventory_data_newuser.routeId}/2025-07-10"
}
```

**Path Parameter Mapping Rules**:
1. **Data Group Name**: Must match exactly with store groups in global_config.json/dependency.json
2. **Field Name**: Must match exactly with json_paths keys in the data groups
3. **Format**: `{data_group_name.field_name}`

**Examples from India Implementation**:
- Store Group: `"inventory_data"` with field `"routeId"` → Path Param: `{inventory_data.routeId}`
- Store Group: `"store_orderId"` with field `"orderId"` → Path Param: `{store_orderId.orderId}`
- Store Group: `"inv_src_dst_newuser"` with fields `"srcId", "dstId"` → Path Params: `{inv_src_dst_newuser.srcId}/{inv_src_dst_newuser.dstId}`

**Structure Consistency**: This file should have the same structure format across all regions. Only the API names and their corresponding stored value references change based on the region's API requirements.

##### global_config.json
API-specific configurations for data extraction and processing. This is the heart of the framework's data flow management using `resolve_path_with_arrays` method:

```json
{
    "routes": {
        "store": {
            "inventory_data": {
                "json_paths": {
                    "routeId": "inventories[*].routeId",
                    "operatorId": "inventories[*].operatorId"
                }
            }
        }
    },
    "seatlayout": {
        "replace_path_params": true,
        "store": {
            "seatData": {
                "json_paths": {
                    "seatNo": "services[*].seatlist[*].Id"
                },
                "condition": [
                    {
                        "flag_path": "services[*].seatlist[*].IsAvailable",
                        "expected_values": [true]
                    }
                ]
            },
            "source_destination_data": {
                "json_paths": {
                    "srcId": "FromCityId",
                    "dstId": "ToCityId",
                    "srcName": "FromCity",
                    "dstName": "ToCity"
                }
            },
            "currency": {
                "json_paths": {
                    "currency": "services[*].seatlist[*].fares.currencyType"
                }
            }
        }
    },
    "createorder": {
        "replace": {
            "trip_update": {
                "json_paths": {
                    "source_destination_data.srcId": "items[*].itemInfo.Trip.srcLocationId",
                    "source_destination_data.dstId": "items[*].itemInfo.Trip.dstLocationId",
                    "inventory_data.routeId": "items[*].itemInfo.Trip.RouteId",
                    "seatData.seatNo": "items[*].itemInfo.Trip.SelectedSeats"
                }
            },
            "location": ["payload"]
        },
        "store": {
            "store_orderId": {
                "json_paths": {
                    "orderId": "OrderUUId"
                }
            }
        }
    },
    "payment": {
        "replace_path_params": true,
        "replace": {
            "replace_uuids": {
                "json_paths": {
                    "store_uuids.uuid": "orderId"
                }
            },
            "location": ["payload"]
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

**CRITICAL Path Grouping Strategy**:
Group paths by their depth level for optimal performance and logical organization. **Never mix different array traversal levels in the same data group**:

1. **Root Level Paths** (Group together - no array traversal):
   ```json
   "basic_info": {
       "json_paths": {
           "srcId": "parentSrcCityId",
           "dstId": "parentDstCityId",
           "travelDate": "searchDate",
           "currency": "baseCurrency"
       }
   }
   ```

2. **First Level Array Paths** (Group together - single [*]):
   ```json
   "inventory_data": {
       "json_paths": {
           "routeId": "inventories[*].routeId",
           "operatorId": "inventories[*].operatorId",
           "busType": "inventories[*].busType",
           "departureTime": "inventories[*].departureTime"
       }
   }
   ```

3. **Second Level Array Paths** (Group together - nested [*][*]):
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

4. **Third Level Array Paths** (Separate group - deeper nesting [*][*][*]):
   ```json
   "service_details": {
       "json_paths": {
           "serviceId": "services[*].seatlist[*].serviceDetails[*].id",
           "serviceName": "services[*].seatlist[*].serviceDetails[*].name",
           "servicePrice": "services[*].seatlist[*].serviceDetails[*].price"
       }
   }
   ```

**WRONG PATH GROUPING - Never Do This**:
```json
"mixed_levels": {
    "json_paths": {
        "routeId": "inventories[*].routeId",                    // Level 1
        "seatId": "inventories[*].services[*].seatlist[*].Id",  // Level 3 - WRONG!
        "srcId": "parentSrcCityId"                              // Root level - WRONG!
    }
}
```

**CORRECT PATH GROUPING - Always Do This**:
```json
"route_level_data": {
    "json_paths": {
        "routeId": "inventories[*].routeId",
        "operatorId": "inventories[*].operatorId",
        "busType": "inventories[*].busType"
    }
},
"seat_level_data": {
    "json_paths": {
        "seatId": "inventories[*].services[*].seatlist[*].Id",
        "isAvailable": "inventories[*].services[*].seatlist[*].IsAvailable"
    }
},
"root_level_data": {
    "json_paths": {
        "srcId": "parentSrcCityId",
        "dstId": "parentDstCityId"
    }
}
```

##### 2. The "replace_path_params" Mechanism
**CRITICAL**: When set to `true`, enables dynamic URL path parameter replacement and MUST have corresponding entries in path_config.json:

**Purpose**: Replace URL path parameters with values extracted from previous API responses
**Rule**: The API name in path_config.json must match the API configuration name in global_config.json/dependency.json

**Example**:
```json
// In global_config.json
"seatlayout": {
    "replace_path_params": true,
    "store": {
        "inventory_data": {
            "json_paths": {
                "routeId": "routeId",
                "operatorId": "operatorId"
            }
        }
    }
}

// In path_config.json (MUST MATCH)
{
    "seatlayout": "/api/Bus/v2/SeatLayout/{inventory_data.routeId}/2025-07-10/{inventory_data.operatorId}"
}
```

##### 3. The "replace" Mechanism - **CRITICAL MISSING KEY**
**CRITICAL FINDING**: Many configurations are missing the "replace" key which is essential for parameter replacement in request bodies, headers, and query parameters.

**Purpose**: Replace parameters in request payloads with stored values
**Structure**:
```json
"replace": {
    "replacement_group_name": {
        "json_paths": {
            "stored_data_group.field": "path.in.request.payload"
        }
    },
    "location": ["payload", "headers", "query_params"]
}
```

**Examples from India Implementation**:
```json
"createorder": {
    "replace": {
        "trip_update": {
            "json_paths": {
                "source_destination_data.srcId": "items[*].itemInfo.Trip.srcLocationId",
                "inventory_data.routeId": "items[*].itemInfo.Trip.RouteId",
                "seatData.seatNo": "items[*].itemInfo.Trip.SelectedSeats"
            }
        },
        "location": ["payload"]
    }
},
"oofarebreakup": {
    "replace_path_params": true,
    "replace": {
        "replace_seatno": {
            "json_paths": {
                "seatData.seatNo": "seatCSV"
            }
        },
        "location": ["query_params"]
    }
}
```

##### 4. Conditional Data Extraction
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
   - URL path parameters (via `replace_path_params: true` + path_config.json)
   - Request body parameters (via `replace` configuration)
   - Headers (via `replace` configuration)
   - Query parameters (via `replace` configuration)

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
            "operatorId": "OP456"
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
    "items": [
        {
            "itemInfo": {
                "Trip": {
                    "RouteId": "{routeId}",        # Replaced with "RT123"
                    "SelectedSeats": "{seatNo}",   # Replaced with "A1"
                    "srcLocationId": "{srcId}"     # Replaced with "SRC789"
                }
            }
        }
    ]
}
```

##### Advanced Configuration Features:

**Multiple Data Groups with Proper Path Grouping**:
```json
"seatlayout": {
    "store": {
        "root_level_data": {
            "json_paths": {
                "srcId": "FromCityId",
                "dstId": "ToCityId",
                "srcName": "FromCity",
                "dstName": "ToCity"
            }
        },
        "service_level_data": {
            "json_paths": {
                "serviceType": "services[*].serviceType",
                "totalSeats": "services[*].totalSeats"
            }
        },
        "seat_level_data": {
            "json_paths": {
                "seatNo": "services[*].seatlist[*].Id",
                "isAvailable": "services[*].seatlist[*].IsAvailable"
            }
        },
        "fare_level_data": {
            "json_paths": {
                "fare": "services[*].seatlist[*].fares.totalFare",
                "currency": "services[*].seatlist[*].fares.currencyType"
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
Serves as a child configuration that merges with global_config.json (parent configuration). **CRITICAL**: Must follow the same path grouping and parameter mapping rules as global_config.json:

**Configuration Merge Pattern**:
- **Parent**: `global_config.json` - Contains common API configurations for all test scenarios
- **Child**: `dependency.json` - Contains scenario-specific overrides and additional data
- **Merge Behavior**: Child configurations override parent when the same keys exist

**Examples of Missing "replace_path_params" and "replace" Keys in Dependencies**:
```json
// Current (INCOMPLETE)
"seatlayout-newuser": {
    "store": {
        "seatData_newuser": {
            "json_paths": {
                "seatNo": "services[*].seatlist[*].Id"
            }
        }
    }
}

// Should be (COMPLETE)
"seatlayout-newuser": {
    "replace_path_params": true,
    "store": {
        "seatData_newuser": {
            "json_paths": {
                "seatNo": "services[*].seatlist[*].Id"
            }
        }
    }
}
```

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
                    "isAvailable": "services[*].seatlist[*].IsAvailable"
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
        "replace_path_params": true,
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
                    "seatNo": "services[*].seatlist[*].Id",        // From parent
                    "isAvailable": "services[*].seatlist[*].IsAvailable"  // From parent
                }
            }
        }
    },
    "ferry_payment": {
        "replace_path_params": true,  // Added by child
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
   // Child: Enhanced conditions for premium seats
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
       },
       "location": ["payload"]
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

## Configuration Checklist for New Regions

### 1. path_config.json Requirements
- [ ] **Exact Data Group Matching**: Every `{data_group.field}` must correspond to a store group in global_config.json/dependency.json
- [ ] **API Name Matching**: API names must match exactly with configuration names that have `replace_path_params: true`
- [ ] **Consistent Structure**: Use same structure format across all regions, only change parameter values

### 2. global_config.json Requirements
- [ ] **Path Grouping**: Separate different array traversal levels into different data groups
- [ ] **replace_path_params**: Add `"replace_path_params": true` for APIs that need path parameter replacement
- [ ] **replace Configuration**: Add complete "replace" blocks for request body/header/query parameter replacement
- [ ] **Store Groups**: Ensure store group names match those used in path_config.json

### 3. dependency.json Requirements
- [ ] **Path Grouping Consistency**: Follow same path grouping rules as global_config.json
- [ ] **Missing replace_path_params**: Add missing `"replace_path_params": true` for scenario-specific APIs
- [ ] **Complete replace Blocks**: Ensure all parameter replacements have proper "replace" configuration
- [ ] **Data Group Alignment**: Ensure scenario-specific data groups align with path_config.json entries

### 4. Common Issues to Fix
1. **Missing replace_path_params**: Many APIs that use path parameters are missing `"replace_path_params": true`
2. **Incomplete replace blocks**: APIs that modify request payloads need complete "replace" configurations
3. **Path parameter mismatches**: Data group names in path_config.json don't match store group names in configs
4. **Mixed traversal levels**: Different array depths mixed in same data group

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

### Step 3: Configuration Generation
Based on your inputs, generate:
1. `codebase_api_map.json` - Map APIs to codebases (ensure codebases match conditional_env_switch in env.json)
2. `env.json` - Environment configurations (environments section stays identical across regions, customize only conditional_env_switch)
3. `path_config.json` - Path parameter configurations (maintain consistent structure, change only values)
4. `global_config.json` - Common API configurations for all scenarios (parent configuration with strict path grouping)
5. `execution_sequence.json` - API execution order
6. `dependency.json` - Scenario-specific overrides and additional configurations (child configuration maintaining path grouping rules)
7. Validation CSV files for each platform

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
- Keep environment-specific configurations in env.json (environments section stays identical, only conditional_env_switch varies)
- Ensure codebase_api_map.json codebases align with conditional_env_switch entries in env.json
- Use path_config.json with consistent structure across regions, only parameter values change
- Store **common, reusable** data extraction patterns in global_config.json (parent)
- Store **scenario-specific overrides** and customizations in dependency.json (child)
- Use meaningful path expressions with resolve_path_with_arrays (no $ prefix)
- **Critical Path Grouping Rules**:
  - **NEVER mix different array traversal levels** in the same data group
  - Group by traversal depth: root level, first level [*], second level [*][*], etc.
  - Same level paths: `services[*].field1`, `services[*].field2` (group together)
  - Deep level paths: `services[*].nested[*].field` (separate group)
  - Root level paths: `fieldName`, `anotherField` (separate group)
- **Global Config Guidelines**:
  - Include standard data extraction patterns used across multiple scenarios
  - Define baseline API behaviors that most test cases will use
  - Keep configurations generic and widely applicable
  - Follow strict path grouping by traversal levels
- **Dependency Config Guidelines**:
  - Override global patterns only when scenario requires different behavior
  - Add new data extraction rules specific to the test scenario
  - Include edge case handling and custom validation logic
  - Keep scenario-specific business logic separate from global patterns
  - Maintain same path grouping principles as global config

### 3. Configuration Consistency Rules
- **ALWAYS** ensure path_config.json parameter names match store group names exactly
- **ALWAYS** add `"replace_path_params": true` when API needs path parameter replacement
- **ALWAYS** separate different array traversal levels into different data groups
- **ALWAYS** include complete "replace" blocks for request body modifications

### 4. Parameter Replacement Verification
```json
// Verify this flow works:
// Store: "inventory_data.routeId" → path_config: "{inventory_data.routeId}" → URL replacement
// Store: "seatData.seatNo" → replace: "seatData.seatNo": "items[*].Trip.SelectedSeats" → Body replacement
```

### 5. Data Flow Validation
- Trace data from store → path_config → API call
- Trace data from store → replace → request payload
- Ensure no broken references between configurations

### 6. Validation Strategy
- Define comprehensive validation rules for critical fields
- Use platform-specific validations where responses differ
- Include both positive and negative test cases

### 7. Error Handling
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
                    "departureTime": "inventories[*].departureTime"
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
        "replace_path_params": true,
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

This comprehensive onboarding context integrates all the critical corrections and provides complete guidance for implementing new regions while maintaining consistency with the existing framework architecture.