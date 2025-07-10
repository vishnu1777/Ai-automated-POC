"""
AI Response Validator Service

A comprehensive API response validation service that leverages AI-powered analysis
to validate API responses against their schema contracts. This service provides
detailed validation reports with industry-standard error handling and logging.

Author: Engineering Team
Version: 2.0.0
License: MIT
"""

import json
import yaml
import requests
import os
from typing import Dict, Any, List, Optional, Union, Tuple
from dataclasses import dataclass, asdict
from datetime import datetime
import logging
from pathlib import Path
import configparser
from enum import Enum
import sys
import time

# Configure structured logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(sys.stdout),
        logging.FileHandler('ai_validator.log')
    ]
)
logger = logging.getLogger(__name__)


class ValidationStatus(Enum):
    """Enumeration for validation status values."""
    PASS = "pass"
    FAIL = "fail"
    WARNING = "warning"


class ValidationSeverity(Enum):
    """Enumeration for validation severity levels."""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class AIServiceError(Exception):
    """Custom exception for AI service related errors."""
    pass


class SchemaNotFoundError(Exception):
    """Custom exception for schema not found errors."""
    pass


class ValidationProcessError(Exception):
    """Custom exception for validation process errors."""
    pass

@dataclass
class ValidationResult:
    """
    Represents the result of a single validation check.
    
    Attributes:
        check_name (str): Human-readable name of the validation check
        status (ValidationStatus): Status of the validation (pass/fail/warning)
        message (str): Detailed message explaining the validation result
        expected_value (Optional[str]): Expected value or format
        actual_value (Optional[str]): Actual value found during validation
        severity (ValidationSeverity): Severity level of the validation issue
        execution_time_ms (float): Time taken to execute this validation check
    """
    check_name: str
    status: ValidationStatus
    message: str
    expected_value: Optional[str] = None
    actual_value: Optional[str] = None
    severity: ValidationSeverity = ValidationSeverity.MEDIUM
    execution_time_ms: float = 0.0

    def to_dict(self) -> Dict[str, Any]:
        """Convert ValidationResult to dictionary for serialization."""
        return {
            'check_name': self.check_name,
            'status': self.status.value,
            'message': self.message,
            'expected_value': self.expected_value,
            'actual_value': self.actual_value,
            'severity': self.severity.value,
            'execution_time_ms': self.execution_time_ms
        }


@dataclass
class ValidationReport:
    """
    Comprehensive validation report for an API response.
    
    Attributes:
        api_name (str): Name of the API being validated
        test_timestamp (datetime): When the validation was performed
        total_checks (int): Total number of validation checks performed
        passed_validations (int): Number of checks that passed
        failed_validations (int): Number of checks that failed
        warnings (int): Number of warnings generated
        validation_results (List[ValidationResult]): Detailed results for each check
        overall_status (ValidationStatus): Overall validation status
        schema_coverage (float): Percentage of schema covered by validation
        total_execution_time_ms (float): Total time taken for validation
        ai_service_response_time_ms (float): Time taken by AI service
    """
    api_name: str
    test_timestamp: datetime
    total_checks: int
    passed_validations: int
    failed_validations: int
    warnings: int
    validation_results: List[ValidationResult]
    overall_status: ValidationStatus
    schema_coverage: float
    total_execution_time_ms: float = 0.0
    ai_service_response_time_ms: float = 0.0
    
    
    def to_dict(self) -> Dict[str, Any]:
        """
        Convert ValidationReport to dictionary for JSON serialization.
        
        Returns:
            Dict[str, Any]: Dictionary representation of the validation report
        """
        return {
            'api_name': self.api_name,
            'test_timestamp': self.test_timestamp.isoformat(),
            'total_checks': self.total_checks,
            'passed_validations': self.passed_validations,
            'failed_validations': self.failed_validations,
            'warnings': self.warnings,
            'validation_results': [result.to_dict() for result in self.validation_results],
            'overall_status': self.overall_status.value,
            'schema_coverage': self.schema_coverage,
            'total_execution_time_ms': self.total_execution_time_ms,
            'ai_service_response_time_ms': self.ai_service_response_time_ms
        }


class AIResponseValidator:
    """
    AI-powered API response validator.
    
    This class provides comprehensive validation of API responses against their
    schema contracts using advanced AI analysis. It includes features for
    batch processing, detailed reporting, and configurable validation rules.
    
    Attributes:
        ai_service_config (Dict[str, Any]): Configuration for AI service
        schema_cache (Dict[str, Any]): Cache for loaded schemas
        schema_directory (Path): Directory containing schema files
        request_timeout_seconds (int): Timeout for AI service requests
        max_retries (int): Maximum number of retry attempts
    """
    
    # Class constants
    DEFAULT_CONFIG_FILENAME = 'config.ini'
    DEFAULT_SCHEMA_DIRECTORY = 'schema'
    DEFAULT_REQUEST_TIMEOUT = 30
    DEFAULT_MAX_RETRIES = 3
    SUPPORTED_SCHEMA_EXTENSIONS = ['.yaml', '.yml', '.json']
    
    def __init__(self, config_path: Optional[str] = None):
        """
        Initialize the AI Response Validator.
        
        Args:
            config_path (Optional[str]): Path to configuration file. If None,
                                       uses default config.ini in parent directory.
                                       
        Raises:
            ValidationProcessError: If configuration cannot be loaded
        """
        try:
            self._start_time = time.time()
            logger.info("Initializing AI Response Validator")
            
            # Load configuration
            self._load_configuration(config_path)
            
            # Initialize schema cache and directory
            self._initialize_schema_storage()
            
            # Initialize performance metrics
            self._initialize_metrics()
            
            logger.info(f"AI Response Validator initialized successfully in "
                       f"{(time.time() - self._start_time) * 1000:.2f}ms")
            
        except Exception as e:
            logger.error(f"Failed to initialize AI Response Validator: {e}")
            raise ValidationProcessError(f"Initialization failed: {e}")
    
    def _load_configuration(self, config_path: Optional[str]) -> None:
        """
        Load configuration from file or set defaults.
        
        Args:
            config_path (Optional[str]): Path to configuration file
            
        Raises:
            ValidationProcessError: If configuration is invalid
        """
        self.configuration = configparser.ConfigParser()
        
        if config_path is None:
            config_path = os.path.join(
                os.path.dirname(__file__), 
                '..', 
                self.DEFAULT_CONFIG_FILENAME
            )
        
        try:
            if os.path.exists(config_path):
                self.configuration.read(config_path)
                logger.info(f"Configuration loaded from: {config_path}")
            else:
                logger.warning(f"Config file not found at {config_path}, using defaults")
                self._set_default_configuration()
            
            # Validate and extract configuration
            self._extract_ai_service_config()
            self._extract_validation_config()
            
        except Exception as e:
            logger.error(f"Configuration loading failed: {e}")
            raise ValidationProcessError(f"Configuration error: {e}")
    
    def _set_default_configuration(self) -> None:
        """Set default configuration values."""
        self.configuration.add_section('AI_SERVICE')
        self.configuration.set('AI_SERVICE', 'api_url', 'http://gir.redbus.com/openai4/chat/completions')
        self.configuration.set('AI_SERVICE', 'username', 'default_user')
        self.configuration.set('AI_SERVICE', 'password', 'default_pass')
        self.configuration.set('AI_SERVICE', 'api_version', '40')
        self.configuration.set('AI_SERVICE', 'temperature', '0.7')
        self.configuration.set('AI_SERVICE', 'timeout', str(self.DEFAULT_REQUEST_TIMEOUT))
        self.configuration.set('AI_SERVICE', 'max_retries', str(self.DEFAULT_MAX_RETRIES))
        
        self.configuration.add_section('SCHEMA')
        self.configuration.set('SCHEMA', 'cache_enabled', 'true')
        
        logger.info("Default configuration set")
    
    def _extract_ai_service_config(self) -> None:
        """Extract AI service configuration."""
        if not self.configuration.has_section('AI_SERVICE'):
            raise ValidationProcessError("AI_SERVICE section missing in configuration")
        
        self.ai_service_config = {
            'api_url': self.configuration.get('AI_SERVICE', 'api_url'),
            'username': self.configuration.get('AI_SERVICE', 'username'),
            'password': self.configuration.get('AI_SERVICE', 'password'),
            'api_version': self.configuration.getint('AI_SERVICE', 'api_version'),
            'temperature': self.configuration.getfloat('AI_SERVICE', 'temperature'),
            'timeout': self.configuration.getint('AI_SERVICE', 'timeout', fallback=self.DEFAULT_REQUEST_TIMEOUT),
            'max_retries': self.configuration.getint('AI_SERVICE', 'max_retries', fallback=self.DEFAULT_MAX_RETRIES)
        }
        
        logger.info("AI service configuration extracted successfully")
    
    def _extract_validation_config(self) -> None:
        """Extract validation-specific configuration."""
        self.validation_config = {
            'cache_enabled': self.configuration.getboolean('SCHEMA', 'cache_enabled', fallback=True),
            'schema_directory': self.configuration.get('SCHEMA', 'schema_directory', fallback=self.DEFAULT_SCHEMA_DIRECTORY)
        }
        
        logger.info("Validation configuration extracted successfully")
    
    def _initialize_schema_storage(self) -> None:
        """Initialize schema storage and cache."""
        self.schema_cache = {}
        
        # Determine schema directory
        if os.path.isabs(self.validation_config['schema_directory']):
            self.schema_directory = Path(self.validation_config['schema_directory'])
        else:
            self.schema_directory = Path(os.path.join(
                os.path.dirname(__file__), 
                '..', 
                self.validation_config['schema_directory']
            ))
        
        # Create schema directory if it doesn't exist
        try:
            self.schema_directory.mkdir(parents=True, exist_ok=True)
            logger.info(f"Schema directory initialized: {self.schema_directory}")
        except OSError as e:
            logger.error(f"Failed to create schema directory: {e}")
            raise ValidationProcessError(f"Schema directory creation failed: {e}")
    
    def _initialize_metrics(self) -> None:
        """Initialize performance metrics tracking."""
        self.metrics = {
            'total_validations': 0,
            'successful_validations': 0,
            'failed_validations': 0,
            'ai_service_calls': 0,
            'schema_cache_hits': 0,
            'schema_cache_misses': 0
        }
        
        logger.info("Performance metrics initialized")
        
    def load_schema(self, api_name: str) -> Dict[str, Any]:
        """
        Load schema for a specific API with caching and error handling.
        
        Args:
            api_name (str): Name of the API to load schema for
            
        Returns:
            Dict[str, Any]: Schema dictionary for the API
            
        Raises:
            SchemaNotFoundError: If schema file cannot be found or loaded
        """
        if not api_name or not isinstance(api_name, str):
            raise ValueError("API name must be a non-empty string")
        
        # Check cache first
        if self.validation_config['cache_enabled'] and api_name in self.schema_cache:
            self.metrics['schema_cache_hits'] += 1
            logger.debug(f"Schema cache hit for API: {api_name}")
            return self.schema_cache[api_name]
        
        self.metrics['schema_cache_misses'] += 1
        
        # Generate possible schema file names
        schema_filenames = self._generate_schema_filenames(api_name)
        
        logger.info(f"Loading schema for API '{api_name}' from directory: {self.schema_directory}")
        
        # Try to load from each possible file
        for filename in schema_filenames:
            schema_path = self.schema_directory / filename
            logger.debug(f"Attempting to load schema from: {schema_path}")
            
            if schema_path.exists():
                try:
                    schema_data = self._load_schema_file(schema_path)
                    
                    # Cache the loaded schema
                    if self.validation_config['cache_enabled']:
                        self.schema_cache[api_name] = schema_data
                    
                    logger.info(f"Successfully loaded schema for API '{api_name}' from {schema_path}")
                    return schema_data
                    
                except Exception as e:
                    logger.error(f"Failed to load schema from {schema_path}: {e}")
                    continue
        
        # Log available files for debugging
        self._log_available_schema_files()
        
        # If no schema found, raise error
        error_message = f"Schema not found for API '{api_name}' in directory '{self.schema_directory}'"
        logger.error(error_message)
        raise SchemaNotFoundError(error_message)
    
    def _generate_schema_filenames(self, api_name: str) -> List[str]:
        """
        Generate possible schema filenames for an API.
        
        Args:
            api_name (str): Name of the API
            
        Returns:
            List[str]: List of possible schema filenames
        """
        filenames = []
        
        # Add exact match with different extensions
        for ext in self.SUPPORTED_SCHEMA_EXTENSIONS:
            filenames.append(f"{api_name}{ext}")
        
        # Add snake_case version
        snake_case_name = api_name.lower().replace('-', '_').replace(' ', '_')
        if snake_case_name != api_name:
            for ext in self.SUPPORTED_SCHEMA_EXTENSIONS:
                filenames.append(f"{snake_case_name}{ext}")
        
        # Add kebab-case version
        kebab_case_name = api_name.lower().replace('_', '-').replace(' ', '-')
        if kebab_case_name != api_name:
            for ext in self.SUPPORTED_SCHEMA_EXTENSIONS:
                filenames.append(f"{kebab_case_name}{ext}")
        
        return filenames
    
    def _load_schema_file(self, schema_path: Path) -> Dict[str, Any]:
        """
        Load schema from a file.
        
        Args:
            schema_path (Path): Path to the schema file
            
        Returns:
            Dict[str, Any]: Loaded schema data
            
        Raises:
            ValueError: If file format is not supported
            OSError: If file cannot be read
        """
        try:
            with open(schema_path, 'r', encoding='utf-8') as file:
                if schema_path.suffix.lower() == '.json':
                    return json.load(file)
                elif schema_path.suffix.lower() in ['.yaml', '.yml']:
                    return yaml.safe_load(file)
                else:
                    raise ValueError(f"Unsupported schema file format: {schema_path.suffix}")
                    
        except json.JSONDecodeError as e:
            raise ValueError(f"Invalid JSON in schema file {schema_path}: {e}")
        except yaml.YAMLError as e:
            raise ValueError(f"Invalid YAML in schema file {schema_path}: {e}")
        except OSError as e:
            raise OSError(f"Cannot read schema file {schema_path}: {e}")
    
    def _log_available_schema_files(self) -> None:
        """Log available schema files for debugging purposes."""
        try:
            if self.schema_directory.exists():
                available_files = [f.name for f in self.schema_directory.iterdir() if f.is_file()]
                logger.info(f"Available schema files: {available_files}")
            else:
                logger.warning(f"Schema directory does not exist: {self.schema_directory}")
        except Exception as e:
            logger.warning(f"Could not list schema files: {e}")
    
    def _generate_system_prompt(self) -> str:
        """
        Generate the system prompt for AI validation.
        
        Returns:
            str: Comprehensive system prompt for AI validation
        """
        return """You are a Senior Software Quality Assurance Engineer and API Validation Expert with extensive experience in:

**Core Competencies:**
1. **API Schema Validation & Contract Testing**
   - Deep understanding of OpenAPI/Swagger specifications
   - JSON Schema validation and type checking
   - REST API best practices and industry standards
   - Data structure validation and integrity checks
   - GraphQL schema validation

2. **Comprehensive Quality Assurance**
   - Positive test cases for valid responses
   - Negative test cases for error scenarios
   - Edge case identification and boundary testing
   - Performance and scalability considerations
   - Security vulnerability assessment

3. **Advanced Validation Methodologies**
   - Schema compliance verification
   - Field presence and optionality validation
   - Data type consistency and format validation
   - Constraint validation (ranges, lengths, patterns)
   - Nested object and array structure validation
   - Cross-field dependency validation

4. **Industry-Standard Error Analysis**
   - Detailed error categorization and classification
   - Severity assessment (Critical, High, Medium, Low)
   - Root cause analysis and troubleshooting
   - Actionable recommendations with fix suggestions
   - Compliance with industry standards (ISO, IEEE)

**Validation Objectives:**
Perform comprehensive API response validation including:

- **Structural Integrity**: Verify response structure matches schema contract
- **Type Safety**: Ensure all fields have correct data types and formats
- **Data Validation**: Check constraints, ranges, patterns, and business rules
- **Error Handling**: Validate error responses and status codes
- **Performance**: Assess response times and data efficiency
- **Security**: Check for potential security vulnerabilities
- **Compliance**: Ensure adherence to API design standards

**Response Requirements:**
Provide detailed JSON response with:
1. Individual validation results for each check performed
2. Clear pass/fail/warning status with explanations
3. Severity levels for each identified issue
4. Specific recommendations for resolving failures
5. Overall validation summary with metrics
6. Performance and quality insights

Maintain professional standards and provide actionable feedback for continuous improvement."""

    def _generate_user_prompt(self, api_name: str, api_response: Dict[str, Any], schema: Dict[str, Any]) -> str:
        """
        Generate comprehensive user prompt for AI validation.
        
        Args:
            api_name (str): Name of the API being validated
            api_response (Dict[str, Any]): The API response to validate
            schema (Dict[str, Any]): The schema contract for the API
            
        Returns:
            str: Formatted user prompt for AI validation
        """
        timestamp = datetime.now().isoformat()
        
        return f"""**API VALIDATION REQUEST**
**Timestamp:** {timestamp}
**API Name:** {api_name}

**API Response to Validate:**
```json
{json.dumps(api_response, indent=2, ensure_ascii=False)}
```

**Schema Contract:**
```yaml
{yaml.dump(schema, default_flow_style=False, allow_unicode=True)}
```

**Validation Requirements:**

1. **Schema Compliance Analysis**
   - Verify response structure strictly matches the defined schema
   - Identify any missing required fields or unexpected additional fields
   - Validate nested object and array structures
   - Check for proper data hierarchy and relationships

2. **Data Type & Format Validation**
   - Ensure all fields have correct data types (string, number, boolean, array, object)
   - Validate enum values match allowed options exactly
   - Check date/time formats (ISO 8601, RFC 3339, etc.)
   - Validate email addresses, URLs, UUIDs, and other formatted strings
   - Verify numeric precision and formatting

3. **Constraint & Business Rule Validation**
   - String length constraints (min/max length)
   - Numeric range validation (min/max values)
   - Array size constraints (minItems/maxItems)
   - Pattern/regex matching for formatted fields
   - Cross-field validation and dependencies

4. **Quality & Performance Assessment**
   - Data consistency and integrity checks
   - Response completeness and coherence
   - Performance implications of response size
   - Security considerations (sensitive data exposure)

5. **Error Handling & Edge Cases**
   - Proper HTTP status code usage
   - Error message structure and clarity
   - Handling of null/empty values
   - Boundary condition testing
   - Unicode and special character handling

**Required Response Format:**
```json
{{
  "validation_results": [
    {{
      "check_name": "Descriptive name of the validation check",
      "status": "pass|fail|warning",
      "message": "Detailed explanation of the validation result",
      "expected_value": "What was expected (if applicable)",
      "actual_value": "What was actually found (if applicable)",
      "severity": "low|medium|high|critical"
    }}
  ],
  "summary": {{
    "total_checks": 0,
    "passed_validations": 0,
    "failed_validations": 0,
    "warnings": 0,
    "overall_status": "pass|fail|warning",
    "schema_coverage": 0.0
  }},
  "recommendations": [
    "Specific actionable recommendations for improvement"
  ]
}}
```

**Instructions:**
- Perform exhaustive validation covering all aspects mentioned above
- Provide specific, actionable feedback for each validation check
- Include severity levels to prioritize issues
- Calculate accurate schema coverage percentage
- Offer concrete recommendations for resolving any identified issues
- Maintain professional tone and technical accuracy"""

    def _call_ai_service_with_retry(self, system_prompt: str, user_prompt: str) -> Dict[str, Any]:
        """
        Call the AI service with retry logic and comprehensive error handling.
        
        Args:
            system_prompt (str): System prompt for AI validation
            user_prompt (str): User prompt containing validation request
            
        Returns:
            Dict[str, Any]: AI response dictionary
            
        Raises:
            AIServiceError: If AI service call fails after all retries
        """
        self.metrics['ai_service_calls'] += 1
        start_time = time.time()
        
        request_payload = self._build_ai_request_payload(system_prompt, user_prompt)
        
        for attempt in range(self.ai_service_config['max_retries']):
            try:
                logger.debug(f"AI service call attempt {attempt + 1}/{self.ai_service_config['max_retries']}")
                
                response = requests.post(
                    self.ai_service_config['api_url'],
                    headers={'Content-Type': 'application/json'},
                    json=request_payload,
                    timeout=self.ai_service_config['timeout']
                )
                response.raise_for_status()
                
                ai_response = response.json()
                logger.debug(f"AI service response received: {type(ai_response)}")
                
                # Extract and parse content
                parsed_content = self._extract_ai_response_content(ai_response)
                
                # Record response time
                response_time = (time.time() - start_time) * 1000
                logger.info(f"AI service call completed in {response_time:.2f}ms")
                
                return parsed_content
                
            except requests.RequestException as e:
                logger.warning(f"AI service request failed (attempt {attempt + 1}): {e}")
                if attempt == self.ai_service_config['max_retries'] - 1:
                    raise AIServiceError(f"AI service request failed after {self.ai_service_config['max_retries']} attempts: {e}")
                time.sleep(2 ** attempt)  # Exponential backoff
                
            except Exception as e:
                logger.error(f"Unexpected error during AI service call: {e}")
                raise AIServiceError(f"Unexpected error: {e}")
    
    def _build_ai_request_payload(self, system_prompt: str, user_prompt: str) -> Dict[str, Any]:
        """
        Build the request payload for AI service.
        
        Args:
            system_prompt (str): System prompt
            user_prompt (str): User prompt
            
        Returns:
            Dict[str, Any]: Request payload
        """
        return {
            "username": self.ai_service_config['username'],
            "password": self.ai_service_config['password'],
            "api": self.ai_service_config['api_version'],
            "request": {
                "messages": [
                    {
                        "role": "system",
                        "content": system_prompt
                    },
                    {
                        "role": "user",
                        "content": user_prompt
                    }
                ]
            },
            "temperature": self.ai_service_config['temperature']
        }
    
    def _extract_ai_response_content(self, ai_response: Dict[str, Any]) -> Dict[str, Any]:
        """
        Extract and parse content from AI response.
        
        Args:
            ai_response (Dict[str, Any]): Raw AI response
            
        Returns:
            Dict[str, Any]: Parsed content
            
        Raises:
            AIServiceError: If content extraction fails
        """
        content = None
        
        # Handle nested response structure
        if 'status' in ai_response and ai_response['status'] == 'SUCCESS':
            if 'response' in ai_response and 'openAIResponse' in ai_response['response']:
                openai_response = ai_response['response']['openAIResponse']
                if 'choices' in openai_response and len(openai_response['choices']) > 0:
                    content = openai_response['choices'][0].get('message', {}).get('content', '')
        
        # Fallback to original format
        if content is None and 'choices' in ai_response and len(ai_response['choices']) > 0:
            content = ai_response['choices'][0].get('message', {}).get('content', '')
        
        if not content:
            raise AIServiceError(f"No content found in AI response: {ai_response}")
        
        return self._parse_ai_response_content(content)
    
    def _parse_ai_response_content(self, content: str) -> Dict[str, Any]:
        """
        Parse AI response content to extract JSON.
        
        Args:
            content (str): Raw content from AI response
            
        Returns:
            Dict[str, Any]: Parsed JSON content
            
        Raises:
            AIServiceError: If content parsing fails
        """
        try:
            # Remove code block markers if present
            if content.strip().startswith('```json'):
                start = content.find('```json') + 7
                end = content.rfind('```')
                if end != -1:
                    content = content[start:end].strip()
            
            return json.loads(content)
            
        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse AI response as JSON: {content[:500]}...")
            raise AIServiceError(f"Invalid JSON response from AI: {e}")

    def validate_response(self, api_name: str, api_response: Dict[str, Any]) -> ValidationReport:
        """
        Validate API response against schema using AI with comprehensive error handling.
        
        Args:
            api_name (str): Name of the API being validated
            api_response (Dict[str, Any]): The API response to validate
            
        Returns:
            ValidationReport: Comprehensive validation report
            
        Raises:
            ValueError: If input parameters are invalid
            ValidationProcessError: If validation process fails
        """
        if not api_name or not isinstance(api_name, str):
            raise ValueError("API name must be a non-empty string")
        
        if not api_response or not isinstance(api_response, dict):
            raise ValueError("API response must be a non-empty dictionary")
        
        start_time = time.time()
        self.metrics['total_validations'] += 1
        
        try:
            logger.info(f"Starting validation for API: {api_name}")
            
            # Load schema for the API
            try:
                schema = self.load_schema(api_name)
            except SchemaNotFoundError:
                logger.warning(f"No schema found for API '{api_name}', using empty schema")
                schema = {}
            
            # Generate prompts
            system_prompt = self._generate_system_prompt()
            user_prompt = self._generate_user_prompt(api_name, api_response, schema)
            
            # Call AI service
            ai_result = self._call_ai_service_with_retry(system_prompt, user_prompt)
            
            # Process AI response
            validation_report = self._process_ai_validation_result(
                api_name, ai_result, start_time
            )
            
            # Update metrics
            if validation_report.overall_status == ValidationStatus.PASS:
                self.metrics['successful_validations'] += 1
            else:
                self.metrics['failed_validations'] += 1
            
            logger.info(f"Validation completed for API '{api_name}' with status: {validation_report.overall_status.value}")
            return validation_report
            
        except AIServiceError as e:
            logger.error(f"AI service error during validation: {e}")
            return self._create_error_report(api_name, f"AI service error: {e}", start_time)
            
        except Exception as e:
            logger.error(f"Unexpected error during validation: {e}")
            self.metrics['failed_validations'] += 1
            raise ValidationProcessError(f"Validation failed for API '{api_name}': {e}")
    
    def _process_ai_validation_result(
        self, 
        api_name: str, 
        ai_result: Dict[str, Any], 
        start_time: float
    ) -> ValidationReport:
        """
        Process AI validation result and create ValidationReport.
        
        Args:
            api_name (str): Name of the API
            ai_result (Dict[str, Any]): Result from AI service
            start_time (float): Validation start time
            
        Returns:
            ValidationReport: Processed validation report
        """
        validation_results = []
        
        # Process validation results from AI
        if "validation_results" in ai_result:
            for result in ai_result["validation_results"]:
                validation_results.append(ValidationResult(
                    check_name=result.get("check_name", "Unknown Check"),
                    status=ValidationStatus(result.get("status", "fail")),
                    message=result.get("message", "No message provided"),
                    expected_value=result.get("expected_value"),
                    actual_value=result.get("actual_value"),
                    severity=ValidationSeverity(result.get("severity", "medium"))
                ))
        
        # Extract summary from AI response
        summary = ai_result.get("summary", {})
        
        # Calculate metrics
        total_checks = len(validation_results)
        passed_validations = sum(1 for r in validation_results if r.status == ValidationStatus.PASS)
        failed_validations = sum(1 for r in validation_results if r.status == ValidationStatus.FAIL)
        warnings = sum(1 for r in validation_results if r.status == ValidationStatus.WARNING)
        
        # Determine overall status
        if failed_validations > 0:
            overall_status = ValidationStatus.FAIL
        elif warnings > 0:
            overall_status = ValidationStatus.WARNING
        else:
            overall_status = ValidationStatus.PASS
        
        # Calculate execution time
        total_execution_time = (time.time() - start_time) * 1000
        
        return ValidationReport(
            api_name=api_name,
            test_timestamp=datetime.now(),
            total_checks=total_checks,
            passed_validations=passed_validations,
            failed_validations=failed_validations,
            warnings=warnings,
            validation_results=validation_results,
            overall_status=overall_status,
            schema_coverage=summary.get("schema_coverage", 0.0),
            total_execution_time_ms=total_execution_time
        )
    
    def _create_error_report(self, api_name: str, error_message: str, start_time: float) -> ValidationReport:
        """
        Create an error validation report.
        
        Args:
            api_name (str): Name of the API
            error_message (str): Error message
            start_time (float): Validation start time
            
        Returns:
            ValidationReport: Error validation report
        """
        error_result = ValidationResult(
            check_name="Validation System Error",
            status=ValidationStatus.FAIL,
            message=error_message,
            severity=ValidationSeverity.CRITICAL
        )
        
        return ValidationReport(
            api_name=api_name,
            test_timestamp=datetime.now(),
            total_checks=1,
            passed_validations=0,
            failed_validations=1,
            warnings=0,
            validation_results=[error_result],
            overall_status=ValidationStatus.FAIL,
            schema_coverage=0.0,
            total_execution_time_ms=(time.time() - start_time) * 1000
        )

    def validate_batch_responses(self, responses: List[Dict[str, Any]]) -> List[ValidationReport]:
        """
        Validate multiple API responses with comprehensive error handling.
        
        Args:
            responses (List[Dict[str, Any]]): List of dictionaries containing 'api_name' and 'response'
            
        Returns:
            List[ValidationReport]: List of validation reports
            
        Raises:
            ValueError: If input is invalid
        """
        if not responses or not isinstance(responses, list):
            raise ValueError("Responses must be a non-empty list")
        
        logger.info(f"Starting batch validation for {len(responses)} responses")
        validation_reports = []
        
        for i, response_data in enumerate(responses):
            try:
                if not isinstance(response_data, dict):
                    raise ValueError(f"Response {i} must be a dictionary")
                
                api_name = response_data.get('api_name')
                api_response = response_data.get('response')
                
                if not api_name:
                    raise ValueError(f"Response {i} missing 'api_name' field")
                
                if not api_response:
                    raise ValueError(f"Response {i} missing 'response' field")
                
                logger.debug(f"Processing batch item {i + 1}/{len(responses)}: {api_name}")
                
                report = self.validate_response(api_name, api_response)
                validation_reports.append(report)
                
            except Exception as e:
                logger.error(f"Error validating response {i} ({api_name}): {e}")
                
                # Create error report for this response
                error_report = self._create_error_report(
                    api_name or f"unknown_api_{i}",
                    f"Batch validation error: {e}",
                    time.time()
                )
                validation_reports.append(error_report)
        
        logger.info(f"Batch validation completed. Processed {len(validation_reports)} responses")
        return validation_reports
    
    def save_report(self, report: ValidationReport, output_path: str) -> None:
        """
        Save validation report to file with error handling.
        
        Args:
            report (ValidationReport): ValidationReport object to save
            output_path (str): Path to save the report
            
        Raises:
            ValueError: If inputs are invalid
            ValidationProcessError: If saving fails
        """
        if not report:
            raise ValueError("Report cannot be None")
        
        if not output_path or not isinstance(output_path, str):
            raise ValueError("Output path must be a non-empty string")
        
        try:
            # Ensure directory exists
            output_dir = os.path.dirname(output_path)
            if output_dir and not os.path.exists(output_dir):
                os.makedirs(output_dir)
            
            # Save report
            with open(output_path, 'w', encoding='utf-8') as file:
                json.dump(report.to_dict(), file, indent=2, ensure_ascii=False)
            
            logger.info(f"Validation report saved successfully to: {output_path}")
            
        except OSError as e:
            error_msg = f"Failed to save report to {output_path}: {e}"
            logger.error(error_msg)
            raise ValidationProcessError(error_msg)
        except Exception as e:
            error_msg = f"Unexpected error saving report: {e}"
            logger.error(error_msg)
            raise ValidationProcessError(error_msg)
    
    def get_performance_metrics(self) -> Dict[str, Any]:
        """
        Get performance metrics for the validator.
        
        Returns:
            Dict[str, Any]: Performance metrics
        """
        return {
            'total_validations': self.metrics['total_validations'],
            'successful_validations': self.metrics['successful_validations'],
            'failed_validations': self.metrics['failed_validations'],
            'success_rate': (
                self.metrics['successful_validations'] / max(self.metrics['total_validations'], 1)
            ) * 100,
            'ai_service_calls': self.metrics['ai_service_calls'],
            'schema_cache_hits': self.metrics['schema_cache_hits'],
            'schema_cache_misses': self.metrics['schema_cache_misses'],
            'cache_hit_rate': (
                self.metrics['schema_cache_hits'] / 
                max(self.metrics['schema_cache_hits'] + self.metrics['schema_cache_misses'], 1)
            ) * 100
        }
    
    def clear_schema_cache(self) -> None:
        """Clear the schema cache."""
        self.schema_cache.clear()
        logger.info("Schema cache cleared")
    
    def health_check(self) -> Dict[str, Any]:
        """
        Perform a health check on the validator.
        
        Returns:
            Dict[str, Any]: Health check results
        """
        health_status = {
            'status': 'healthy',
            'timestamp': datetime.now().isoformat(),
            'issues': []
        }
        
        # Check schema directory
        if not self.schema_directory.exists():
            health_status['issues'].append(f"Schema directory does not exist: {self.schema_directory}")
            health_status['status'] = 'unhealthy'
        
        # Check AI service configuration
        required_config = ['api_url', 'username', 'password']
        for config_key in required_config:
            if not self.ai_service_config.get(config_key):
                health_status['issues'].append(f"Missing AI service configuration: {config_key}")
                health_status['status'] = 'unhealthy'
        
        # Test AI service connectivity (optional)
        try:
            test_response = requests.get(
                self.ai_service_config['api_url'].replace('/chat/completions', '/health'),
                timeout=5
            )
            if test_response.status_code != 200:
                health_status['issues'].append("AI service connectivity test failed")
                health_status['status'] = 'degraded'
        except requests.RequestException:
            health_status['issues'].append("AI service not reachable")
            health_status['status'] = 'degraded'
        
        return health_status
