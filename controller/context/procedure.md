# Automated Folder Creation Procedure using GitHub Copilot

## Overview
This procedure outlines the automated creation of test automation folder structures using GitHub Copilot, leveraging context files to generate comprehensive test frameworks.

## Prerequisites
- GitHub Copilot extension installed and active
- Access to framework context documentation
- OpenAPI specification file
- Test case definitions

## Procedure Steps

### Step 1: Context Analysis and Preparation

#### 1.1 Use Onboarding Context File
- **File**: strictly Use `ONBOARDING_CONTEXT.md` file to get all the context of the automation framework
- **Purpose**: Extract framework architecture, configuration patterns, and structure requirements

#### 1.2 Use API Specification File
- **File**: Use `capi-api.yaml` or equivalent spec file to get all the API details
- **Purpose**: Extract API endpoints, schemas, and operation information

#### 1.3 Use Test Definition Files
- **File**: Use test files to get all the test data needed to be added create appropriate folders based on tests for framework
- **Purpose**: Extract test scenarios create onboarding  and validation requirements

### Step 2: Folder Structure Generation

#### 2.1 Create Regional Root Structure
**Copilot Prompt Template**:
```
Create a folder structure for region "{REGION_NAME}" following the framework pattern:
- config/ (for configuration files)
- schema/ (for platform-specific schemas)
- WorkFlowTests/ (for test flows)
- reports/ (for test reports)

Based on the ONBOARDING_CONTEXT.md, create the standard directory structure.
```

#### 2.2 Generate Configuration Files

##### 2.2.1 Environment Configuration (`env.json`)
**Copilot Prompt**:
```
Based on the OpenAPI spec servers section, create an env.json file with:
- Environment configurations
- Base URLs from the OpenAPI spec
- Codebase mappings

Use this OpenAPI server configuration: {SERVER_CONFIG}
```

##### 2.2.2 API Codebase Mapping (`codebase_api_map.json`)
**Copilot Prompt**:
```
Create codebase_api_map.json based on OpenAPI spec tags and servers:
- Map each API endpoint to appropriate codebase
- Group by server URLs and operation tags
- Follow the framework pattern for codebase organization

OpenAPI operations: {OPERATION_LIST}
```

##### 2.2.3 Global Configuration (`global_config.json`)
**Copilot Prompt**:
```
Create global_config.json with JSONPath-like configurations for each API:
- Use [*] notation for all arrays (never [0], [1], etc.)
- Create store configurations for data extraction
- Define replace_path_params for dynamic URL building
- Group paths by depth level for optimal performance
- Use condition blocks for filtering instead of array indices

Based on OpenAPI response schemas: {SCHEMA_DEFINITIONS}
Remember: Framework uses resolve_path_with_arrays method, not standard JSONPath
```

#### 2.3 Generate Schema Files

**Copilot Prompt for Each Platform**:
```
Generate Pydantic schema models for {PLATFORM} based on OpenAPI spec:
- Create Python classes for each schema component
- Include proper type hints and validation
- Organize by API groupings
- Follow OpenAPI schema definitions

Platform: {android|ios|web|mweb}
OpenAPI components: {COMPONENT_SCHEMAS}
```

### Step 3: Test Flow Creation

#### 3.1 Create Test Flow Directories
For each test flow identified in CSV files:

**Copilot Prompt**:
```
controller/
Create test flow directory structure for "{FLOW_NAME}":
├── {test-case-name}/
│   ├── metadata.json
│   ├── execution_sequence.json
│   ├── dependency.json
│   ├── requests/
│   └── validations/
│       ├── android/
│       ├── ios/
│       ├── web/
│       └── mweb/

Based on test case: {TEST_CASE_DEFINITION}
```

#### 3.2 Generate Test Configuration Files

##### 3.2.1 Execution Sequence (`execution_sequence.json`)
**Copilot Prompt**:
```
Create execution_sequence.json for the API flow:
- Order APIs based on logical dependency chain
- Use format: ["api_name:method", ...]
- Consider data flow between APIs

API flow: {API_SEQUENCE_FROM_CSV}
```

##### 3.2.2 Dependency Configuration (`dependency.json`)
**Copilot Prompt**:
```
Create dependency.json as child configuration that merges with global_config.json:
- Include scenario-specific overrides
- Use JSONPath-like syntax with [*] for arrays
- Add conditional logic for this specific test case
- Group paths by depth level

Test scenario requirements:     {SCENARIO_SPECIFIC_NEEDS}
Parent configuration reference: global_config.json
```

##### 3.2.3 Metadata (`metadata.json`)
**Copilot Prompt**:
```
Create metadata.json for test case:
- Test case description and purpose
- Platform compatibility
- Expected execution time
- Dependencies and prerequisites

Test case details: {TEST_CASE_INFO}
```

#### 3.3 Generate Request Files

**Copilot Prompt for Each API**:
```
Create cURL file for {API_NAME}.curl:
- Base URL from env.json configuration
- Headers from OpenAPI security schemes
- Request body based on OpenAPI request schema
- Path parameters as placeholders for replacement
- Query parameters as needed

OpenAPI definition: {API_DEFINITION}
```

#### 3.4 Generate Validation Files

**Copilot Prompt for Each Platform**:
```
Create validation CSV for {API_NAME} on {PLATFORM}:
- FieldPath column with JSONPath expressions
- Validation columns: IsNull, IsNotNull, GreaterThanZero, etc.
- Type validation based on OpenAPI response schema
- ReadRow column for execution control

OpenAPI response schema: {RESPONSE_SCHEMA}
Platform: {android|ios|web|mweb}
```

### Step 4: Advanced Configuration Generation

#### 4.1 Path Configuration (`path_config.json`)
**Copilot Prompt**:
```
Create path_config.json with regional path configurations:
- Base paths for different environments
- Static resource paths
- Configuration file locations

Region: {REGION_NAME}
Environment configurations: {ENV_CONFIG}
```

#### 4.2 Channel Headers
**Copilot Prompt**:
```
Create channel-specific header configurations:
- Android headers
- iOS headers
- Web headers
- mWeb headers

Based on OpenAPI security requirements and platform needs.
```

### Step 5: Quality Assurance and Validation

#### 5.1 Configuration Validation
**Copilot Prompt**:
```
Validate the generated configuration files:
- Check JSONPath-like syntax uses [*] for arrays
- Verify parent-child configuration merge compatibility
- Ensure API dependencies are properly mapped
- Validate schema references are correct

Generated configurations: {CONFIG_FILE_LIST}
```

#### 5.2 File Structure Verification
**Copilot Prompt**:
```
Verify the complete folder structure matches framework requirements:
- All required directories are present
- Configuration files are in correct locations
- Schema files are properly organized by platform
- Test flows have complete file sets

Expected structure based on: ONBOARDING_CONTEXT.md
```

## Framework-Specific Considerations

### JSONPath-like Structure Rules
- **Always use `[*]`** for array elements in configuration files
- **Never use specific indices** like `[0]`, `[1]` in path expressions
- **Use condition blocks** for filtering instead of array indices
- **Group paths by depth level** for optimal performance
- **No `$` prefix required** unlike standard JSONPath

### Configuration Merge Pattern
- **Global config** contains common API configurations
- **Dependency config** contains scenario-specific overrides
- **Child overrides parent** when same keys exist
- **Framework merges** configurations at runtime

### Data Flow Management
- **store mechanism** extracts data using `resolve_path_with_arrays`
- **replace_path_params** enables dynamic URL building
- **conditional extraction** filters data before storage
- **API stitching** passes data between sequential APIs

## Example Copilot Commands

### Complete Folder Generation
```
Generate complete test automation folder structure for ferry booking system:
- Region: kh-ferry
- APIs: routes, details, seatlayout, mpaxattribute, create, info, payment
- Platforms: android, ios, web, mweb
- Test flows: booking-flow, cancellation-flow

Use the framework patterns from ONBOARDING_CONTEXT.md and OpenAPI spec from capi-api.yaml
```

### Configuration File Generation
```
Create global_config.json for ferry APIs with JSONPath-like configurations:
- Use [*] notation for all arrays
- Create store blocks for data extraction
- Define path parameter replacement rules
- Group paths by depth level

Base on OpenAPI response schemas and framework requirements
```

### Validation File Generation
```
Generate validation CSV files for all platforms based on:
- OpenAPI response schemas
- Framework validation patterns
- Platform-specific requirements

Create comprehensive field validation rules for each API endpoint
```

## Success Criteria
- Complete folder structure following framework patterns
- Valid configuration files with proper JSONPath-like syntax
- Platform-specific schema files generated from OpenAPI spec
- Comprehensive validation rules for all test scenarios
- Proper API dependency and data flow configuration
- Ready-to-execute test automation framework

## Troubleshooting Common Issues

### JSONPath Syntax Issues
- **Problem**: Using standard JSONPath with specific indices
- **Solution**: Replace `[0]`, `[1]` with `[*]` notation
- **Framework requirement**: Use `resolve_path_with_arrays` method

### Configuration Merge Issues
- **Problem**: Child configuration not properly overriding parent
- **Solution**: Ensure proper key structure and merge patterns
- **Check**: Both global_config.json and dependency.json syntax

### Schema Generation Issues
- **Problem**: Missing or incorrect Pydantic models
- **Solution**: Verify OpenAPI component definitions
- **Platform**: Ensure platform-specific requirements are considered

This procedure provides a systematic approach to automated folder creation using GitHub Copilot while ensuring compliance with the framework's specific requirements and patterns.