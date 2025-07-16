# API Test Cases Generation Prompt

## Objective
You are a best senior test engineer
Generate comprehensive functional test cases for API testing based on OpenAPI specification , including both positive and negative test scenarios with proper business flow understanding.

### Strictly Create test cases for all the api's provided in the specs
### Strictly give all the type of test cases Don't rely on number, Please give all the test cases possible

### Strictly use all test procedure Both Functional and Business along with the Property-Based Assertions 

## Instructions

### 1. API Specification Analysis
- **Parse the OpenAPI specification** to understand all endpoints, methods, parameters, and schemas
- **Identify the business flow** and relationships between different APIs
- **Map dependencies** between endpoints (e.g., search → details → booking flow)
- **Understand data models** and their constraints from the schemas section

### 2. Test Case Categories to Generate

#### A. Positive Test Cases
- **Happy Path Scenarios**: Valid inputs with expected successful responses
- **Boundary Value Testing**: Testing with minimum/maximum valid values
- **Business Flow Testing**: End-to-end scenarios following typical user journeys
- **Data Variation Testing**: Different valid combinations of optional/required parameters
- **Currency/Localization Testing**: Different currencies, languages, regions if applicable


#### B. Negative Test Cases
- **Invalid Input Testing**: Wrong data types, formats, or values
- **Missing Required Parameters**: Test with missing mandatory fields
- **Boundary Violations**: Values beyond acceptable limits
- **Authentication/Authorization**: Invalid or missing credentials
- **Business Rule Violations**: Scenarios that violate business logic
- **Error Handling**: Verify appropriate error responses and status codes

#### C. Edge Cases
- **Concurrent Operations**: Multiple simultaneous requests
- **Data Consistency**: Verify data integrity across related operations
- **Timeout Scenarios**: Long-running operations
- **Resource Exhaustion**: High load scenarios

### 3. Test Case Structure
For each test case, include:
- **Test Case ID**: Unique identifier (TC001, TC002, etc.)
- **Test Case Name**: Descriptive name
- **API Endpoint**: HTTP method and URL
- **Test Type**: Positive/Negative/Edge Case
- **Category**: Search, Booking, Payment, etc.
- **Preconditions**: Setup requirements
- **Test Data**: Input parameters and values
- **Expected Result**: Expected response and status code
- **Business Validation**: What business rule/scenario it validates
- **Priority**: High/Medium/Low based on criticality

### 4. Business Flow Understanding
- **Map the complete user journey** from search to booking completion
- **Identify critical business validations** (e.g., availability, pricing, cancellation policies)
- **Consider real-world scenarios** like peak booking times, popular routes
- **Include regulatory/compliance scenarios** if applicable (age restrictions, document requirements)

### 5. Test Data Considerations
- **Use realistic test data** that represents actual use cases
- **Include international scenarios** if the API supports multiple countries/currencies
- **Consider seasonal variations** in travel patterns
- **Test with different user types** (adult, child, infant, senior citizens)

### 6. Output Format Requirements

#### CSV Structure
Generate test cases in CSV format with the following columns:
```
TestCaseID,TestCaseName,APIEndpoint,HTTPMethod,TestType,Category,Priority,Preconditions,TestData,ExpectedStatusCode,ExpectedResponse,BusinessValidation,Notes
```

#### Column Descriptions:
- **TestCaseID**: Unique identifier (TC001, TC002, etc.)
- **TestCaseName**: Brief descriptive name
- **APIEndpoint**: Full endpoint path with parameters
- **HTTPMethod**: GET, POST, PUT, DELETE
- **TestType**: Positive, Negative, Edge Case
- **Category**: Functional area (Search, Booking, Payment, etc.)
- **Priority**: High, Medium, Low
- **Preconditions**: Setup requirements or dependencies
- **TestData**: JSON/parameter values to be sent
- **ExpectedStatusCode**: HTTP status code (200, 400, 404, etc.)
- **ExpectedResponse**: Key response elements to validate
- **BusinessValidation**: What business rule this test validates
- **Notes**: Additional context or special instructions

### 7. Coverage Requirements
Ensure test cases cover:
- **All API endpoints** mentioned in the specification
- **All HTTP methods** for each endpoint
- **All required and optional parameters**
- **Different response scenarios** (success, client errors, server errors)
- **Cross-functional scenarios** that span multiple APIs
- **Security aspects** (authentication, authorization, data validation)

### 8. Special Considerations
- **Idempotency**: For operations that should be repeatable
- **Race Conditions**: For operations that modify shared resources
- **Rollback Scenarios**: For failed transactions
- **Audit Trail**: For operations that should be logged
- **Performance**: Response time expectations for different scenarios

### 9. Property-Based Test Generation Context

#### A. Schema Property Analysis
- **Extract all properties** from request/response schemas in the OpenAPI specification
- **Identify data types, formats, and constraints** for each property (string, integer, array, object, etc.)
- **Map property relationships** and dependencies between different schema objects
- **Document validation rules** (pattern, minimum, maximum, enum values, required vs optional)

#### B. Property-Driven Test Case Creation
For each schema property, generate specific test cases:

##### String Properties:
- **Valid string values**: Test with typical valid strings within length constraints
- **Boundary length testing**: Minimum length, maximum length, empty strings
- **Format validation**: Email, URI, date-time, UUID format testing
- **Pattern validation**: Regex pattern compliance testing
- **Special characters**: Unicode, special symbols, escape characters
- **Case sensitivity**: Upper, lower, mixed case scenarios

##### Numeric Properties (Integer/Number):
- **Valid range testing**: Test within min/max boundaries
- **Boundary value testing**: Minimum value, maximum value, zero
- **Invalid types**: String values, floating point for integers
- **Negative/positive testing**: Both positive and negative numbers
- **Precision testing**: Decimal places for number types

##### Boolean Properties:
- **True/false values**: Test both boolean states
- **Invalid boolean**: String "true"/"false", numbers 0/1
- **Case variations**: "True", "FALSE", "yes", "no"

##### Array Properties:
- **Empty arrays**: Test with no elements
- **Single element**: Test with one item
- **Multiple elements**: Test with several valid items
- **Maximum items**: Test array size limits
- **Invalid item types**: Wrong data types in array elements
- **Nested arrays**: If arrays contain objects or other arrays

##### Object Properties:
- **Complete objects**: All required and optional properties
- **Partial objects**: Missing optional properties
- **Nested objects**: Deep object structures
- **Additional properties**: Extra fields not in schema
- **Null objects**: Testing null values where applicable

##### Enum Properties:
- **All valid values**: Test each enumerated value
- **Invalid enum values**: Values not in the enum list
- **Case sensitivity**: If enum values are case-sensitive
- **Type mismatches**: Wrong data types for enum values

#### C. Constraint-Based Test Generation
Generate test cases based on schema constraints:

- **Required vs Optional**: Test scenarios with missing required fields
- **Minimum/Maximum**: Boundary testing for numeric and string lengths
- **Pattern Matching**: Regex validation for formatted strings
- **Unique Items**: For arrays that require unique elements
- **Conditional Logic**: If-then-else conditions in schemas
- **Dependencies**: Properties that depend on other properties

#### D. Cross-Property Validation
- **Property combinations**: Test valid and invalid combinations
- **Conditional requirements**: Properties required only when others are present
- **Mutual exclusivity**: Properties that cannot coexist
- **Data consistency**: Ensuring related properties have consistent values

#### E. Property Test Case Naming Convention
Use systematic naming for property-based tests:
```
TC[Number]_[PropertyName]_[TestScenario]_[Expected]
```

Examples:
- `TC101_PassengerAge_MinimumValue_Valid`
- `TC102_PassengerAge_NegativeValue_Invalid`
- `TC103_EmailAddress_InvalidFormat_ValidationError`
- `TC104_RouteDate_PastDate_BusinessRuleViolation`

#### F. Property Coverage Matrix
Create a coverage matrix to ensure all properties are tested:

| Property Name | Data Type | Constraints | Valid Tests | Invalid Tests | Edge Cases | Coverage % |
|---------------|-----------|-------------|-------------|---------------|------------|------------|
| passengerAge | integer | min:0, max:120 | TC101, TC105 | TC102, TC103 | TC104 | 100% |
| emailAddress | string | format:email | TC106 | TC107, TC108 | TC109 | 100% |

#### G. Dynamic Test Data Generation
- **Use property constraints** to generate realistic test data
- **Combine multiple properties** for comprehensive object testing
- **Generate edge case values** automatically based on constraints
- **Create property permutations** for complex validation scenarios

#### H. Property-Based Assertions
For each property test case, include specific assertions:
- **Type validation**: Verify correct data type in response
- **Constraint compliance**: Ensure values meet schema constraints
- **Format validation**: Check string formats (dates, emails, etc.)
- **Range validation**: Verify numeric values within acceptable ranges
- **Relationship validation**: Ensure property dependencies are maintained

## Example Test Case Format
```csv
TestCaseID,TestCaseName,APIEndpoint,HTTPMethod,TestType,Category,Priority,Preconditions,TestData,ExpectedStatusCode,ExpectedResponse,BusinessValidation,Notes
TC001,Search valid ferry routes,/Routes/192997/297414/2025-07-15,GET,Positive,Search,High,Valid source and destination IDs available,sourceId=192997&destinationId=297414&date=2025-07-15,200,Returns list of available routes with fare details,Users can search for ferry routes between valid locations,Test with future date
TC002,Search with past date,/Routes/192997/297414/2025-07-01,GET,Negative,Search,High,None,sourceId=192997&destinationId=297414&date=2025-07-01,400,Error message about invalid date,System should not allow bookings for past dates,Use date before current date
TC003,PassengerAge_MinimumValue_Valid,/Booking,POST,Positive,Property-Validation,High,Valid booking context,"{""passengers"":[{""age"":0,""type"":""infant""}]}",200,Booking accepted with infant passenger,System accepts minimum age value (0) for infants,Property: passengerAge boundary test
TC004,PassengerAge_ExceedsMaximum_Invalid,/Booking,POST,Negative,Property-Validation,Medium,Valid booking context,"{""passengers"":[{""age"":150,""type"":""adult""}]}",400,Validation error for invalid age,System rejects age values exceeding maximum limit (120),Property: passengerAge constraint violation
TC005,EmailAddress_InvalidFormat_ValidationError,/Customer,POST,Negative,Property-Validation,High,None,"{""email"":""invalid-email-format"",""name"":""John Doe""}",400,Email format validation error,System validates email format according to RFC standards,Property: email format validation
TC006,RouteDate_NullValue_RequiredFieldError,/Routes,GET,Negative,Property-Validation,High,None,"sourceId=192997&destinationId=297414",400,Missing required parameter error,Date parameter is required for route search,Property: required field validation
```

## Output Instructions
1. **Analyze the provided OpenAPI specification thoroughly**
2. **Extract all schema properties** and create property-based test cases
3. **Generate minimum 100 - 300 test cases** covering all major scenarios
4. **Ensure proper distribution** between positive (60%), negative (30%), and edge cases (10%)
5. **Include property-specific test cases** for each schema field with various data scenarios
6. **Create property coverage matrix** to track testing completeness
7. **Prioritize test cases** based on business criticality and property importance
8. **Provide the output in CSV format** as specified above
9. **Include explanatory notes** for complex scenarios and property validations

## Quality Criteria
- **Completeness**: All endpoints, scenarios, and schema properties covered
- **Property Coverage**: Each schema property tested with valid, invalid, and edge case values
- **Clarity**: Test cases are easy to understand and execute
- **Traceability**: Each test case maps to specific business requirements or property constraints
- **Maintainability**: Test cases can be easily updated as API evolves
- **Executability**: Test cases contain sufficient detail for automation
- **Schema Compliance**: All property-based tests align with OpenAPI schema definitions
- **Constraint Validation**: Proper testing of all schema constraints and validations

### Save the csv in tests/outputs folder