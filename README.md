# 🚀 API Automation Framework - Region-Specific & Configurable

## 📁 1. Project Structure

```
chainApi/
├── controller/               # Core logic (DO NOT MODIFY)
├── latam/                   # Region-specific folders (e.g., latam, india, etc.)
│   ├── scenarios/           # Individual API test scenarios
│   │   ├── configs/         # Global configuration files
│   │   ├── scenarioName/    # Specific test scenario directory
│   │   │   ├── requests/    # Stores API request curl files
│   │   │   ├── dependency.json         # Scenario-level configuration
│   │   │   ├── execution_sequence.json # API execution flow definition
```

---

## ⚙️ 2. Configuration System

### 📌 Global Configuration (`global_config.json`)
- Located in `configs/`
- Common settings applied to all scenarios
- Defines default store-replace logic for API responses

### 📌 Scenario Configuration (`dependency.json`)
- Located inside each `scenarioName/`
- Inherits global config but **overrides duplicated keys**
- Allows adding custom logic for individual scenarios

### 🔀 Merging Logic
1. Load global config as base
2. Merge scenario config on top (overwrites duplicates)
3. Final merged configuration is used during test execution

---

## 📋 3. Scenario Execution

1. **Write Requests:**
   - Create `.curl` files inside `scenarioName/requests/`
   - Example filenames: `routes.curl`, `seatlayout.curl`

2. **Setup Configurations:**
   - Define variable extraction and replacements inside `dependency.json`

3. **Execution Flow:**
   - Maintain execution order in `execution_sequence.json`

4. **Run Test:**
   - Framework merges configuration and executes test flows automatically

---

## 💾 4. Store and Replace Logic

### ✅ Store: Extracting Values from Responses
```json
{
  "routes": {
    "store": {
      "inventory_data": {
        "json_paths": {
          "routeId": "$.inventories[*].routeId",
          "operatorId": "$.inventories[*].operatorId"
        }
      },
      "bus_details": {
        "json_paths": {
          "busType": "$.inventories[*].busDetails.busType"
        }
      }
    }
  }
}
```

### ✅ Replace: Inserting Stored Values into Requests
```json
{
  "curl3": {
    "replace": {
      "trip_update": {
        "json_paths": {
          "srcId": "items[*].itemInfo.Trip.srcLocationId",
          "dstId": "items[*].itemInfo.Trip.dstLocationId"
        }
      }
    }
  }
}
```

### ✅ Apply Conditions (Optional)
```json
{
  "condition": [
    {
      "flag_path": "$.inventories[*].busDetails.busType",
      "expected_values": ["Sleeper"]
    }
  ]
}
```

---

## 🔁 5. Example Workflow

### 📥 Sample API Response
```json
{
  "inventories": [
    {
      "routeId": "R123",
      "operatorId": "O456",
      "busDetails": {
        "busType": "Sleeper"
      }
    }
  ]
}
```

### 🔄 Stored Output (after applying condition)
```json
{
  "inventory_data": {
    "routeId": ["R123"],
    "operatorId": ["O456"]
  },
  "bus_details": {
    "busType": ["Sleeper"]
  }
}
```

### 📤 Request Before Replace
```json
{
  "items": [
    {
      "itemInfo": {
        "Trip": {
          "SelectedSeats": "replace_with_stored_seatNos"
        }
      }
    }
  ]
}
```

### ✅ Final Request After Replace
```json
{
  "items": [
    {
      "itemInfo": {
        "Trip": {
          "SelectedSeats": ["S1", "S2"]
        }
      }
    }
  ]
}
```

---

## 🧠 6. Feature Highlights

| Feature | Description |
|--------|-------------|
| ✅ DFS-based Store | Extract nested values using JSONPath |
| ✅ Multi-level Configs | Supports global + scenario override |
| ✅ Grouped Storage | Stores grouped values separately for matching depth |
| ✅ Condition Filtering | Store values only when flags match conditions |
| ✅ Multi-select Support | Extract and use multiple values in requests |
| ✅ Request Replacement | Dynamically inject values into `.curl` payloads |
| ✅ Region-specific Execution | Execute test cases per geography (latam, india, etc.) |
| ✅ Parallel Scenario Threads | Each scenario can be run concurrently |

---
## ⚡ Parallel Scenario Execution (Multithreading)

This framework leverages **multithreading** to execute each scenario **in parallel**, significantly improving overall test execution speed.

### 🚀 Why Multithreading?

- Executes each scenario independently in its own **thread**.
- Allows multiple API workflows to be tested **concurrently**.
- Maximizes CPU utilization — ideal for multi-core systems.
- Greatly reduces time when testing across different geographies or environments.

### 🔧 How It Works

- The test runner dynamically identifies the selected scenarios.
- For each scenario:
  - A **separate thread** is spawned.
  - Each thread runs the complete workflow for that specific scenario.
- All threads execute simultaneously.
- Final results and stored values are **merged** into a single test report.

### ✅ Benefits

- **Faster execution** for large-scale test suites.
- **Isolated and independent** execution of scenarios.
- Maintains **data integrity** while storing/replacing dynamic values.
- Great for **CI/CD pipelines** and **parallel builds**.



## 🔐 7. Best Practices

- **Don't touch `controller/`** – it contains the core logic
- Organize test data clearly by region → scenario → request
- Use meaningful names for `.curl` files
- Validate that `execution_sequence.json` follows logical test order

---

## 🧪 Example Paths with Values

| JSON Path | Extracted Values |
|-----------|------------------|
| `data.items[*].id` | `["id1", "id2", "id3"]` |
| `metaData.totalCount` | `100` |
| `data.user[*].name` | `["Alice", "Bob"]` |
| `data.singleValue` | `"Hello"` |

---

## 📦 Output Report

- All extracted + replaced data can be logged or zipped into a final report.
- Execution summary and success/failure status can be extended to CI/CD integration.

👉 [View HTML Demo](controller/demo/demo_report.html)
---

## 🧩 Extending Support

- Add new regions like `europe/`, `asia/` easily
- Build reusable scenarios by keeping curl requests generic
- Add validation rules in config without changing logic

---

## 💾 Store Configuration

Store configurations extract values from API responses using **JSONPathLike** expressions. Optional conditions can be added to selectively store only required values.

### Example: Store seat numbers if available
```json
"seatData": {
  "json_paths": {
    "seatNo": "$.services[*].seatlist[*].Id"
  },
  "condition": [
    {
      "flag_path": "$.services[*].seatlist[*].IsAvailable",
      "expected_values": [true]
    }
  ]
}
```

---

## 🔁 Replace Configuration

Replace configurations inject stored values into future requests. Values can be replaced in:
- **Payload**
- **Query Parameters**
- **Path Parameters**

### Example: Replace currency and location in payload
```json
"replace": {
  "update_currency": {
    "json_paths": {
      "currency": "items[*].itemInfo.SelectedCurrency"
    }
  },
  "location": ["payload"]
}
```

---

## ✅ Full Sample Configuration

Here’s how a sample scenario config (`dependency.json`) is structured:

```json
{
  "routes": {
    "store": {
      "inventory_data": {
        "json_paths": {
          "routeId": "$.inventories[*].routeId",
          "operatorId": "$.inventories[*].operatorId"
        }
      }
    }
  },
  "seatlayout": {
    "replace_path_params": true,
    "store": {
      "seatData": {
        "json_paths": {
          "seatNo": "$.services[*].seatlist[*].Id"
        },
        "condition": [
          {
            "flag_path": "$.services[*].seatlist[*].IsAvailable",
            "expected_values": [true]
          }
        ]
      },
      "source_destination_data": {
        "json_paths": {
          "srcId": "$.FromCityId",
          "dstId": "$.ToCityId",
          "srcName": "$.FromCity",
          "dstName": "$.ToCity"
        }
      },
      "currency": {
        "json_paths": {
          "currency": "$.services[*].seatlist[*].fares.currencyType"
        }
      },
      "bp_data": {
        "json_paths": {
          "bpId": "$.BPInformationList[*].Id"
        }
      },
      "dp_data": {
        "json_paths": {
          "dpId": "$.DPInformationList[*].Id"
        }
      }
    }
  },
  "createorder": {
    "replace": {
      "update_currency": {
        "json_paths": {
          "currency": "items[*].itemInfo.SelectedCurrency"
        }
      },
      "trip_update": {
        "json_paths": {
          "srcId": "items[*].itemInfo.Trip.srcLocationId",
          "dstId": "items[*].itemInfo.Trip.dstLocationId",
          "srcName": "items[*].itemInfo.Trip.srcLocationName",
          "dstName": "items[*].itemInfo.Trip.dstLocationName",
          "routeId": "items[*].itemInfo.Trip.RouteId",
          "bpId": "items[*].itemInfo.Trip.BoardingPointId",
          "dpId": "items[*].itemInfo.Trip.DroppingPointId",
          "operatorId": "items[*].itemInfo.Trip.OperatorId"
        }
      },
      "seat_update": {
        "json_paths": {
          "seatNo": "items[*].itemInfo.Trip.SelectedSeats"
        }
      },
      "passenger_update": {
        "json_paths": {
          "seatNo": "items[*].itemInfo.Trip.PassengerList[*].seatNumber"
        }
      },
      "location": ["payload"]
    },
    "store": {
      "store_orderId": {
        "json_paths": {
          "orderId": "$.OrderUUId"
        }
      },
      "store_uuids": {
        "json_paths": {
          "uuid": "$.OrderItemDetails[*].uuid"
        }
      }
    }
  },
  "orderinfo": {
    "replace": {
      "replace_orderId": {
        "json_paths": {
          "orderId": "$.OrderUUId"
        }
      },
      "replace_uuids": {
        "json_paths": {
          "uuid": "$.OrderItemDetails[*].uuid"
        }
      },
      "location": ["payload"]
    }
  },
  "payment": {
    "replace_path_params": true,
    "replace": {
      "replace_uuids": {
        "json_paths": {
          "uuid": "$.orderId"
        }
      },
      "replace_onwarditem_uuid": {
        "json_paths": {
          "uuid": "$.onwardItemuuId"
        }
      },
      "location": ["payload"]
    },
    "store": {
      "payment_data": {
        "json_paths": {
          "tin": "$.PaymentUrl[?query:tin]",
          "emailId": "$.PaymentUrl[?query:emailId]"
        }
      }
    }
  }
}
```

---

## 🧠 Tips

- Always validate your JSONPath expressions
- Use `[*]` to support multiple values (auto-selected by framework)
- Use `condition` to store selectively (e.g., available seats only)
- Use `location` to explicitly mention if replacements go into payload, query, or path

---

Feel free to customize per region and scale this up with more scenarios 🚀


## 🏁 Conclusion

This API Testing Framework is built for **scalability**, **modularity**, and **reusability**. By separating configuration from execution logic, and using dynamic store-replace capabilities, it makes test automation easier across regions and environments.

## 🚀 Clone and Use the Framework

Follow these steps to clone and run the automation framework on your local machine:

### 🔧 Prerequisites

- Python 3.8+
- `pip` installed
- Git

### 📦 Clone the Repository

```bash
git clone http://git.redbus.com/vishnu.m/capi-testkit.git
cd capi-testkit 

pip install -r requirements.txt

## ▶️ Run the Automation Framework

To execute the framework, navigate to the project directory and run the main controller script:

```bash
python controller/main.py
Go to controller/main.py and run in vs code or any editor