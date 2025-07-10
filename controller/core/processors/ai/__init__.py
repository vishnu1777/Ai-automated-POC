"""
AI Response Validator Package

Enterprise-grade AI-powered API response validation system with comprehensive
error handling, performance optimization, and detailed reporting capabilities.

This package provides:
- AI-powered validation using OpenAI GPT-4
- Schema-based validation against YAML/JSON contracts
- Batch processing capabilities
- Comprehensive error handling
- Performance metrics and monitoring
- Detailed validation reports

Quick Start:
    >>> from ai import AIResponseValidator
    >>> validator = AIResponseValidator()
    >>> report = validator.validate_response("api_name", response_data)
    >>> print(f"Status: {report.overall_status.value}")

Author: Engineering Team
Version: 2.0.0
License: MIT
"""

from .services import (
    AIResponseValidator,
    ValidationResult,
    ValidationReport,
    ValidationStatus,
    ValidationSeverity,
    AIServiceError,
    SchemaNotFoundError,
    ValidationProcessError
)

__all__ = [
    'AIResponseValidator',
    'ValidationResult',
    'ValidationReport',
    'ValidationStatus',
    'ValidationSeverity',
    'AIServiceError',
    'SchemaNotFoundError',
    'ValidationProcessError'
]

__version__ = '2.0.0'
__title__ = 'AI Response Validator'
__author__ = 'Engineering Team'
__license__ = 'MIT'
__copyright__ = 'Copyright 2025 Engineering Team'