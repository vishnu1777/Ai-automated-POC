"""
AI Response Validator Usage Example

This module demonstrates comprehensive usage of the AI-powered API response validation system.
It showcases best practices for integration, error handling, and report generation.

Features demonstrated:
- Basic validation workflow
- Error handling and logging
- Report generation and storage
- Performance metrics tracking
- Batch validation capabilities

Author: Engineering Team
Version: 2.0.0
License: MIT
"""

import json
import sys
import logging
from pathlib import Path
from typing import Dict, Any, List, Optional
from datetime import datetime

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Add the parent directory to Python path
sys.path.append(str(Path(__file__).parent))

try:
    from services.ai_response_validator import (
        AIResponseValidator,
        ValidationReport,
        ValidationProcessError,
        SchemaNotFoundError,
        AIServiceError
    )
except ImportError as e:
    logger.error(f"Failed to import required modules: {e}")
    sys.exit(1)


class ValidationExampleRunner:
    """
    Example runner for AI Response Validator demonstrations.
    
    This class provides various example scenarios for using the AI Response Validator
    with proper error handling and logging.
    """
    
    def __init__(self, config_path: Optional[str] = None):
        """
        Initialize the example runner.
        
        Args:
            config_path (Optional[str]): Path to configuration file
        """
        try:
            self.validator = AIResponseValidator(config_path)
            logger.info("AI Response Validator initialized successfully")
        except Exception as e:
            logger.error(f"Failed to initialize validator: {e}")
            raise
    
    def run_basic_validation_example(self) -> bool:
        """
        Demonstrate basic API response validation.
        
        Returns:
            bool: True if validation succeeds, False otherwise
        """
        logger.info("=" * 60)
        logger.info("BASIC VALIDATION EXAMPLE")
        logger.info("=" * 60)
        
        # Example API response for ferry routes
        sample_api_response = {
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
                        "price": 25.50,
                        "available_seats": 100,
                        "vessel_type": "catamaran",
                        "amenities": ["wifi", "restaurant", "deck_seating"]
                    },
                    {
                        "id": 124,
                        "name": "Ferry Route B",
                        "source": "Port A",
                        "destination": "Port C",
                        "departure_time": "2025-07-09T14:00:00Z",
                        "arrival_time": "2025-07-09T16:30:00Z",
                        "price": 35.75,
                        "available_seats": 50,
                        "vessel_type": "traditional",
                        "amenities": ["restaurant", "parking"]
                    }
                ],
                "total_routes": 2,
                "page": 1,
                "per_page": 10,
                "has_next": False
            },
            "metadata": {
                "timestamp": "2025-07-09T08:00:00Z",
                "version": "1.0",
                "request_id": "req_123456"
            }
        }
        
        try:
            logger.info("Starting validation for ferry_routes API...")
            logger.info(f"API Response size: {len(json.dumps(sample_api_response))} characters")
            
            # Validate the response
            validation_report = self.validator.validate_response("ferry_routes", sample_api_response)
            
            # Display comprehensive results
            self._display_validation_results(validation_report)
            
            # Save the report
            report_filename = f"validation_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
            self.validator.save_report(validation_report, report_filename)
            
            # Return success/failure based on validation results
            success = validation_report.overall_status.value == "pass"
            
            if success:
                logger.info("✅ Validation completed successfully!")
            else:
                logger.warning(f"⚠️ Validation completed with issues: {validation_report.failed_validations} failures")
            
            return success
            
        except SchemaNotFoundError as e:
            logger.warning(f"Schema not found: {e}")
            return False
        except AIServiceError as e:
            logger.error(f"AI service error: {e}")
            return False
        except ValidationProcessError as e:
            logger.error(f"Validation process error: {e}")
            return False
        except Exception as e:
            logger.error(f"Unexpected error during validation: {e}")
            return False
    
    def run_batch_validation_example(self) -> bool:
        """
        Demonstrate batch validation capabilities.
        
        Returns:
            bool: True if batch validation succeeds, False otherwise
        """
        logger.info("=" * 60)
        logger.info("BATCH VALIDATION EXAMPLE")
        logger.info("=" * 60)
        
        # Example batch of API responses
        batch_responses = [
            {
                "api_name": "ferry_routes",
                "response": {
                    "status": "success",
                    "data": {
                        "routes": [
                            {
                                "id": 1,
                                "name": "Quick Ferry",
                                "source": "Port X",
                                "destination": "Port Y",
                                "departure_time": "2025-07-09T09:00:00Z",
                                "arrival_time": "2025-07-09T10:00:00Z",
                                "price": 15.00,
                                "available_seats": 80
                            }
                        ],
                        "total_routes": 1
                    }
                }
            },
            {
                "api_name": "user_profile",
                "response": {
                    "status": "success",
                    "data": {
                        "user_id": 12345,
                        "username": "test_user",
                        "email": "test@example.com",
                        "profile": {
                            "first_name": "John",
                            "last_name": "Doe",
                            "phone": "+1234567890"
                        },
                        "preferences": {
                            "language": "en",
                            "timezone": "UTC"
                        }
                    }
                }
            }
        ]
        
        try:
            logger.info(f"Starting batch validation for {len(batch_responses)} responses...")
            
            # Validate batch responses
            batch_reports = self.validator.validate_batch_responses(batch_responses)
            
            # Display batch results
            self._display_batch_results(batch_reports)
            
            # Calculate overall batch success
            successful_validations = sum(1 for report in batch_reports if report.overall_status.value == "pass")
            total_validations = len(batch_reports)
            
            logger.info(f"Batch validation completed: {successful_validations}/{total_validations} successful")
            
            return successful_validations == total_validations
            
        except Exception as e:
            logger.error(f"Batch validation failed: {e}")
            return False
    
    def demonstrate_error_handling(self) -> None:
        """Demonstrate various error handling scenarios."""
        logger.info("=" * 60)
        logger.info("ERROR HANDLING DEMONSTRATION")
        logger.info("=" * 60)
        
        # Test invalid API name
        try:
            self.validator.validate_response("", {"data": "test"})
        except ValueError as e:
            logger.info(f"✅ Correctly caught invalid API name: {e}")
        
        # Test invalid API response
        try:
            self.validator.validate_response("test_api", None)
        except ValueError as e:
            logger.info(f"✅ Correctly caught invalid API response: {e}")
        
        # Test non-existent API schema
        try:
            result = self.validator.validate_response("non_existent_api", {"data": "test"})
            logger.info(f"✅ Handled missing schema gracefully: {result.overall_status.value}")
        except Exception as e:
            logger.warning(f"⚠️ Unexpected error with missing schema: {e}")
    
    def display_performance_metrics(self) -> None:
        """Display performance metrics for the validator."""
        logger.info("=" * 60)
        logger.info("PERFORMANCE METRICS")
        logger.info("=" * 60)
        
        metrics = self.validator.get_performance_metrics()
        
        logger.info(f"Total validations: {metrics['total_validations']}")
        logger.info(f"Successful validations: {metrics['successful_validations']}")
        logger.info(f"Failed validations: {metrics['failed_validations']}")
        logger.info(f"Success rate: {metrics['success_rate']:.1f}%")
        logger.info(f"AI service calls: {metrics['ai_service_calls']}")
        logger.info(f"Schema cache hits: {metrics['schema_cache_hits']}")
        logger.info(f"Schema cache misses: {metrics['schema_cache_misses']}")
        logger.info(f"Cache hit rate: {metrics['cache_hit_rate']:.1f}%")
    
    def run_health_check(self) -> bool:
        """
        Perform and display health check results.
        
        Returns:
            bool: True if health check passes, False otherwise
        """
        logger.info("=" * 60)
        logger.info("HEALTH CHECK")
        logger.info("=" * 60)
        
        health_status = self.validator.health_check()
        
        logger.info(f"Health Status: {health_status['status']}")
        logger.info(f"Timestamp: {health_status['timestamp']}")
        
        if health_status['issues']:
            logger.warning("Issues found:")
            for issue in health_status['issues']:
                logger.warning(f"  - {issue}")
        else:
            logger.info("No issues found")
        
        return health_status['status'] == 'healthy'
    
    def _display_validation_results(self, report: ValidationReport) -> None:
        """
        Display comprehensive validation results.
        
        Args:
            report (ValidationReport): Validation report to display
        """
        logger.info(f"API Name: {report.api_name}")
        logger.info(f"Overall Status: {report.overall_status.value.upper()}")
        logger.info(f"Total Checks: {report.total_checks}")
        logger.info(f"Passed: {report.passed_validations}")
        logger.info(f"Failed: {report.failed_validations}")
        logger.info(f"Warnings: {report.warnings}")
        logger.info(f"Schema Coverage: {report.schema_coverage:.1%}")
        logger.info(f"Execution Time: {report.total_execution_time_ms:.2f}ms")
        
        if report.validation_results:
            logger.info("\nDetailed Validation Results:")
            logger.info("-" * 50)
            
            for i, result in enumerate(report.validation_results, 1):
                status_icon = self._get_status_icon(result.status.value)
                logger.info(f"{i:2d}. {status_icon} {result.check_name}")
                logger.info(f"     Status: {result.status.value}")
                logger.info(f"     Message: {result.message}")
                
                if result.expected_value:
                    logger.info(f"     Expected: {result.expected_value}")
                if result.actual_value:
                    logger.info(f"     Actual: {result.actual_value}")
                if result.severity.value != "medium":
                    logger.info(f"     Severity: {result.severity.value}")
                logger.info("")
    
    def _display_batch_results(self, reports: List[ValidationReport]) -> None:
        """
        Display batch validation results summary.
        
        Args:
            reports (List[ValidationReport]): List of validation reports
        """
        logger.info("\nBatch Validation Results Summary:")
        logger.info("-" * 50)
        
        for i, report in enumerate(reports, 1):
            status_icon = self._get_status_icon(report.overall_status.value)
            logger.info(f"{i:2d}. {status_icon} {report.api_name}")
            logger.info(f"     Status: {report.overall_status.value}")
            logger.info(f"     Checks: {report.total_checks} (P:{report.passed_validations}, F:{report.failed_validations}, W:{report.warnings})")
            logger.info(f"     Time: {report.total_execution_time_ms:.2f}ms")
            logger.info("")
    
    def _get_status_icon(self, status: str) -> str:
        """
        Get appropriate icon for validation status.
        
        Args:
            status (str): Validation status
            
        Returns:
            str: Status icon
        """
        icons = {
            "pass": "✅",
            "fail": "❌",
            "warning": "⚠️"
        }
        return icons.get(status, "❓")

def main() -> int:
    """
    Main example function demonstrating comprehensive AI Response Validator usage.
    
    Returns:
        int: Exit code (0 for success, 1 for failure)
    """
    logger.info("🚀 AI Response Validator Usage Example")
    logger.info("=" * 60)
    
    try:
        # Initialize the example runner
        example_runner = ValidationExampleRunner()
        
        # Run health check first
        if not example_runner.run_health_check():
            logger.warning("Health check failed, but continuing with examples...")
        
        # Run basic validation example
        basic_success = example_runner.run_basic_validation_example()
        
        # Run batch validation example
        batch_success = example_runner.run_batch_validation_example()
        
        # Demonstrate error handling
        example_runner.demonstrate_error_handling()
        
        # Display performance metrics
        example_runner.display_performance_metrics()
        
        # Final summary
        logger.info("=" * 60)
        logger.info("EXECUTION SUMMARY")
        logger.info("=" * 60)
        
        if basic_success and batch_success:
            logger.info("🎉 All examples completed successfully!")
            return 0
        else:
            logger.warning("⚠️ Some examples encountered issues:")
            logger.warning(f"  - Basic validation: {'✅ PASS' if basic_success else '❌ FAIL'}")
            logger.warning(f"  - Batch validation: {'✅ PASS' if batch_success else '❌ FAIL'}")
            return 1
            
    except KeyboardInterrupt:
        logger.info("🛑 Execution interrupted by user")
        return 1
    except Exception as e:
        logger.error(f"💥 Unexpected error during execution: {e}")
        return 1


if __name__ == "__main__":
    exit_code = main()
    sys.exit(exit_code)
