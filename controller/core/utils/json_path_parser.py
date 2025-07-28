import json
from jsonpath_ng import parse
from jsonpath_ng.ext import parse as ext_parse
from typing import Any, Dict, List, Optional, Union
import re
import copy

class JSONPathParser:
    """
    Universal JSONPath expression parser that handles any user input with value replacement capabilities
    """
    
    def __init__(self):
        self.data = None
        self.last_expression = None
        self.last_results = None
    
    def load_data(self, data: Union[str, Dict, List]) -> bool:
        """
        Load JSON data from string, dict, or list
        """
        try:
            if isinstance(data, str):
                self.data = json.loads(data)
            else:
                self.data = data
            return True
        except json.JSONDecodeError as e:
            print(f"Invalid JSON data: {e}")
            return False
        except Exception as e:
            print(f"Error loading data: {e}")
            return False
    
    def parse_expression(self, expression: str, data: Dict[str, Any] = None, use_extended: bool = None) -> Dict[str, Any]:
        """
        Parse any JSONPath expression and return comprehensive results
        
        Args:
            expression (str): JSONPath expression to parse
            data: Optional data to use instead of loaded data
            use_extended (bool): Force extended parser (None = auto-detect)
        
        Returns:
            Dict containing results, errors, and metadata
        """
        if data is not None:
            self.data = data
            
        if not self.data:
            return {
                'success': False,
                'error': 'No data loaded. Use load_data() first.',
                'expression': expression,
                'results': [],
                'count': 0
            }
        
        # Normalize expression for compatibility
        normalized_expression = self._normalize_expression(expression)
        
        # Auto-detect if extended parser is needed
        if use_extended is None:
            use_extended = self._needs_extended_parser(normalized_expression)
        
        try:
            # Choose appropriate parser
            if use_extended:
                jsonpath_expr = ext_parse(normalized_expression)
                parser_used = 'extended'
            else:
                jsonpath_expr = parse(normalized_expression)
                parser_used = 'standard'
            
            # Find matches
            matches = jsonpath_expr.find(self.data)
            
            # Process results
            results = []
            for i, match in enumerate(matches):
                result = {
                    'index': i,
                    'value': match.value,
                    'path': str(match.full_path),
                    'context': self._get_context(match)
                }
                results.append(result)
            
            # Store for potential follow-up operations
            self.last_expression = normalized_expression
            self.last_results = matches
            
            return {
                'success': True,
                'expression': expression,
                'normalized_expression': normalized_expression,
                'parser_used': parser_used,
                'results': results,
                'count': len(results),
                'values_only': [r['value'] for r in results],
                'paths_only': [r['path'] for r in results]
            }
            
        except Exception as e:
            # Try with alternate parser if first attempt fails
            if not use_extended:
                try:
                    return self.parse_expression(expression, data, use_extended=True)
                except:
                    pass
            
            # Try with different normalizations
            alternative_expressions = self._get_alternative_expressions(expression)
            for alt_expr in alternative_expressions:
                try:
                    alt_result = self.parse_expression(alt_expr, data, use_extended=True)
                    if alt_result['success']:
                        alt_result['original_expression'] = expression
                        alt_result['used_alternative'] = alt_expr
                        return alt_result
                except:
                    continue
            
            return {
                'success': False,
                'error': f"Failed to parse expression: {str(e)}",
                'expression': expression,
                'normalized_expression': normalized_expression,
                'results': [],
                'count': 0,
                'suggestion': self._suggest_correction(expression, str(e))
            }
    
    def replace_value(self, expression: str, new_value: Any, data: Union[str, Dict, List] = None, 
                     create_copy: bool = True) -> Dict[str, Any]:
        """
        Replace values at JSONPath locations with new value
        
        Args:
            expression (str): JSONPath expression to locate values to replace
            new_value (Any): New value to set at the locations
            data: Optional data to use instead of loaded data
            create_copy (bool): Whether to create a copy of data before modification
        
        Returns:
            Dict with replacement results and modified data
        """
        # Use provided data or loaded data
        if data is not None:
            if isinstance(data, str):
                try:
                    work_data = json.loads(data)
                except json.JSONDecodeError as e:
                    return {
                        'success': False,
                        'error': f'Invalid JSON data: {e}',
                        'expression': expression,
                        'replacements_made': 0
                    }
            else:
                work_data = data
        else:
            work_data = self.data
            
        if not work_data:
            return {
                'success': False,
                'error': 'No data available for replacement',
                'expression': expression,
                'replacements_made': 0
            }
        
        # Create copy if requested
        if create_copy:
            work_data = copy.deepcopy(work_data)
        
        # Normalize expression
        normalized_expression = self._normalize_expression(expression)
        
        # Determine parser type
        use_extended = self._needs_extended_parser(normalized_expression)
        
        try:
            # Parse expression
            if use_extended:
                jsonpath_expr = ext_parse(normalized_expression)
                parser_used = 'extended'
            else:
                jsonpath_expr = parse(normalized_expression)
                parser_used = 'standard'
            
            # Find matches
            matches = jsonpath_expr.find(work_data)
            
            if not matches:
                return {
                    'success': True,
                    'message': 'No matches found for the given expression',
                    'expression': expression,
                    'normalized_expression': normalized_expression,
                    'parser_used': parser_used,
                    'replacements_made': 0,
                    'modified_data': work_data,
                    'original_values': []
                }
            
            # Store original values before replacement
            original_values = []
            for match in matches:
                original_values.append({
                    'path': str(match.full_path),
                    'value': match.value
                })
            
            # Perform replacements
            replacements_made = 0
            failed_replacements = []
            
            for match in matches:
                try:
                    match.full_path.update(work_data, new_value)
                    replacements_made += 1
                except Exception as e:
                    failed_replacements.append({
                        'path': str(match.full_path),
                        'error': str(e)
                    })
            
            # Update internal data if we're working with loaded data
            if data is None and not create_copy:
                self.data = work_data
            
            result = {
                'success': True,
                'expression': expression,
                'normalized_expression': normalized_expression,
                'parser_used': parser_used,
                'new_value': new_value,
                'replacements_made': replacements_made,
                'total_matches': len(matches),
                'modified_data': work_data,
                'original_values': original_values
            }
            
            if failed_replacements:
                result['failed_replacements'] = failed_replacements
                result['message'] = f"Successfully replaced {replacements_made} out of {len(matches)} matches"
            
            return result
            
        except Exception as e:
            # Try with alternate parser if first attempt fails
            if not use_extended:
                try:
                    return self.replace_value(expression, new_value, work_data, create_copy=False)
                except:
                    pass
            
            # Try with alternative expressions
            alternative_expressions = self._get_alternative_expressions(expression)
            for alt_expr in alternative_expressions:
                try:
                    alt_result = self.replace_value(alt_expr, new_value, work_data, create_copy=False)
                    if alt_result['success']:
                        alt_result['original_expression'] = expression
                        alt_result['used_alternative'] = alt_expr
                        return alt_result
                except:
                    continue
            
            return {
                'success': False,
                'error': f"Failed to replace values: {str(e)}",
                'expression': expression,
                'normalized_expression': normalized_expression,
                'replacements_made': 0,
                'suggestion': self._suggest_correction(expression, str(e))
            }
    
    def replace_multiple(self, replacements: List[Dict[str, Any]], data: Union[str, Dict, List] = None,
                        create_copy: bool = False) -> Dict[str, Any]:
        """
        Perform multiple replacements on the same data
        
        Args:
            replacements (List[Dict]): List of replacement operations
                Each dict should have 'expression' and 'value' keys
            data: Optional data to use instead of loaded data
            create_copy (bool): Whether to create a copy of data before modification
        
        Returns:
            Dict with results of all replacement operations
        """
        # Use provided data or loaded data
        if data is not None:
            if isinstance(data, str):
                try:
                    work_data = json.loads(data)
                except json.JSONDecodeError as e:
                    return {
                        'success': False,
                        'error': f'Invalid JSON data: {e}',
                        'total_replacements': 0
                    }
            else:
                work_data = data
        else:
            work_data = self.data
            
        if not work_data:
            return {
                'success': False,
                'error': 'No data available for replacement',
                'total_replacements': 0
            }
        
        # Create copy if requested
        if create_copy:
            work_data = copy.deepcopy(work_data)
        
        results = []
        total_replacements = 0
        
        for i, replacement in enumerate(replacements):
            if 'expression' not in replacement or 'value' not in replacement:
                results.append({
                    'index': i,
                    'success': False,
                    'error': "Missing 'expression' or 'value' key",
                    'replacements_made': 0
                })
                continue
            
            # Perform replacement on current state of data
            result = self.replace_value(
                replacement['expression'], 
                replacement['value'], 
                work_data, 
                create_copy=False
            )
            result['index'] = i
            results.append(result)
            
            if result['success']:
                total_replacements += result['replacements_made']
                work_data = result['modified_data']  # Use modified data for next replacement
        
        return {
            'success': True,
            'total_operations': len(replacements),
            'total_replacements': total_replacements,
            'results': results,
            'final_data': work_data
        }
    
    def _normalize_expression(self, expression: str) -> str:
        """
        Normalize JSONPath expression for better compatibility
        """
        normalized = expression
        
        # Replace logical operators with jsonpath_ng compatible syntax
        logical_replacements = {
            ' && ': ' & ',  # AND operator
            ' || ': ' | ',  # OR operator
            '&&': ' & ',    # AND without spaces
            '||': ' | ',    # OR without spaces
        }
        
        for old_op, new_op in logical_replacements.items():
            normalized = normalized.replace(old_op, new_op)
        
        # Handle comparison operators - ensure proper spacing
        comparison_ops = ['==', '!=', '<=', '>=', '<', '>']
        for op in comparison_ops:
            # Add spaces around operators if missing
            pattern = rf'(\w)({re.escape(op)})(\w)'
            normalized = re.sub(pattern, r'\1 \2 \3', normalized)
        
        return normalized
    
    def _get_alternative_expressions(self, expression: str) -> List[str]:
        """
        Generate alternative expressions to try if the original fails
        """
        alternatives = []
        
        # Try different logical operator formats
        if '&&' in expression or '||' in expression:
            # Try with & and | operators
            alt1 = expression.replace('&&', '&').replace('||', '|')
            alternatives.append(alt1)
            
            # Try with 'and' and 'or' keywords
            alt2 = expression.replace('&&', ' and ').replace('||', ' or ')
            alternatives.append(alt2)
            
            # Try splitting complex filters into simpler ones
            if '&&' in expression:
                # For expressions like [?(@.category == 'fiction' && @.price < 15)]
                # Try separate filters: [?(@.category == 'fiction')][?(@.price < 15)]
                filter_match = re.search(r'\[?\?\((.+?)\)\]?', expression)
                if filter_match:
                    conditions = filter_match.group(1).split('&&')
                    if len(conditions) == 2:
                        base_path = expression[:filter_match.start()]
                        filter1 = f"[?({conditions[0].strip()})]"
                        filter2 = f"[?({conditions[1].strip()})]"
                        alt3 = f"{base_path}{filter1}{filter2}"
                        alternatives.append(alt3)
        
        return alternatives
    
    def _needs_extended_parser(self, expression: str) -> bool:
        """
        Detect if expression needs extended parser
        """
        extended_features = [
            '?(',  # Filter expressions
            '@.',  # Current node reference
            '&', '|',  # Logical operators (normalized)
            '==', '!=', '<', '>', '<=', '>=',  # Comparison operators
            'length(', 'size(',  # Functions
            ' and ', ' or ',  # Alternative logical operators
        ]
        return any(feature in expression for feature in extended_features)
    
    def _get_context(self, match) -> Dict[str, Any]:
        """
        Get contextual information about the match
        """
        try:
            path_parts = str(match.full_path).split('.')
            return {
                'depth': len(path_parts),
                'parent_path': '.'.join(path_parts[:-1]) if len(path_parts) > 1 else '$',
                'key': path_parts[-1] if path_parts else None,
                'type': type(match.value).__name__
            }
        except:
            return {'depth': 0, 'parent_path': '$', 'key': None, 'type': 'unknown'}
    
    def _suggest_correction(self, expression: str, error: str) -> Optional[str]:
        """
        Suggest corrections for common mistakes
        """
        suggestions = []
        
        # Common mistakes and suggestions
        if "unexpected character" in error.lower() or "parse error" in error.lower():
            if '&&' in expression:
                suggestions.append("Try replacing '&&' with '&' for logical AND")
            if '||' in expression:
                suggestions.append("Try replacing '||' with '|' for logical OR")
            suggestions.append("Check for typos in field names or syntax")
        
        if "[" in expression and "]" not in expression:
            suggestions.append("Missing closing bracket ']'")
        
        if "(" in expression and ")" not in expression:
            suggestions.append("Missing closing parenthesis ')'")
        
        if not expression.startswith('$'):
            suggestions.append("JSONPath expressions should start with '$'")
        
        if '?' in expression and '@' not in expression:
            suggestions.append("Filter expressions need '@' to reference current item")
        
        if '&' in error or 'token &' in error:
            suggestions.append("Logical operators: use '&' for AND, '|' for OR, or try separating filters")
        
        return suggestions[0] if suggestions else None


# Convenience functions for easy usage
def replace_json_value(data: Union[str, Dict, List], expression: str, new_value: Any) -> Dict[str, Any]:
    """
    Convenient function to replace values at JSONPath locations
    
    Args:
        data: JSON data (string, dict, or list)
        expression (str): JSONPath expression to locate values to replace
        new_value (Any): New value to set at the locations
    
    Returns:
        Dict with replacement results and modified data
    """
    parser = JSONPathParser()
    return parser.replace_value(expression, new_value, data)


def replace_multiple_json_values(data: Union[str, Dict, List], 
                                replacements: List[Dict[str, Any]]) -> Dict[str, Any]:
    """
    Convenient function to perform multiple replacements
    
    Args:
        data: JSON data (string, dict, or list)
        replacements: List of dicts with 'expression' and 'value' keys
    
    Returns:
        Dict with results of all replacement operations
    """
    parser = JSONPathParser()
    return parser.replace_multiple(replacements, data)


# Demo function showing replacement capabilities
def demo_replacements():
    """
    Demonstrate the replacement functionality
    """
    # Sample data
    sample_data = {
        "store": {
            "book": [
                {"title": "Book 1", "price": 10.99, "author": "Author A", "category": "fiction"},
                {"title": "Book 2", "price": 12.99, "author": "Author B", "category": "non-fiction"},
                {"title": "Book 3", "price": 8.99, "author": "Author A", "category": "fiction"},
                {"title": "Book 4", "price": 15.99, "author": "Author C", "category": "science"}
            ],
            "bicycle": {"color": "red", "price": 19.95, "brand": "Trek"}
        },
        "warehouse": {
            "location": "New York",
            "inventory": [
                {"item": "Book 1", "quantity": 50},
                {"item": "Book 2", "quantity": 30}
            ]
        }
    }
    
    print("JSONPath Value Replacement Demo")
    print("=" * 50)
    
    # Test 1: Simple replacement
    print("\n1. Replace all book prices with 9.99")
    result1 = replace_json_value(sample_data, "$.store.book[*].price", 9.99)
    if result1['success']:
        print(f"✅ Replaced {result1['replacements_made']} prices")
        print("Original values:", [v['value'] for v in result1['original_values']])
    
    # Test 2: Conditional replacement
    print("\n2. Replace titles of fiction books")
    result2 = replace_json_value(
        result1['modified_data'], 
        "$.store.book[?(@.category == 'fiction')].title", 
        "Classic Fiction"
    )
    if result2['success']:
        print(f"✅ Replaced {result2['replacements_made']} fiction book titles")
    
    # Test 3: Multiple replacements
    print("\n3. Multiple replacements at once")
    replacements = [
        {"expression": "$.store.bicycle.color", "value": "blue"},
        {"expression": "$.warehouse.location", "value": "Los Angeles"},
        {"expression": "$.store.book[?(@.author == 'Author A')].author", "value": "Famous Author"}
    ]
    
    result3 = replace_multiple_json_values(result2['modified_data'], replacements)
    if result3['success']:
        print(f"✅ Completed {result3['total_operations']} operations")
        print(f"✅ Made {result3['total_replacements']} total replacements")
    
    # Show final result
    print("\n4. Final modified data:")
    print(json.dumps(result3['final_data'], indent=2))


if __name__ == "__main__":
    demo_replacements()