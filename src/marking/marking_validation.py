"""
Validation functions for marking inputs and outputs
"""
from typing import Dict, Any, List, Optional
from .retry_utils import simple_retry



def validate_input_data(input_json: Dict[str, Any]) -> Dict[str, Any]:
    """
    Validate input data structure and required fields
    
    Args:
        input_json: Input data dictionary
        
    Returns:
        Validated input data
        
    Raises:
        ValueError: If validation fails
    """
    # Required fields and their types
    required_fields = {
        'grade': (str, int),
        'subject': str,
        'question': str,
        'total_score': (int, float),
        'grading_guidelines': str,
        'template_answer': str,
        'student_answer': str
    }
    
    errors = []
    
    # Check for missing fields
    for field, expected_type in required_fields.items():
        if field not in input_json:
            errors.append(f"Missing required field: {field}")
            continue
        
        # Check field types
        value = input_json[field]
        if value is None:
            errors.append(f"Field '{field}' cannot be None")
            continue
        
        if isinstance(expected_type, tuple):
            if not isinstance(value, expected_type):
                errors.append(f"Field '{field}' must be of type {expected_type}, got {type(value)}")
        else:
            if not isinstance(value, expected_type):
                errors.append(f"Field '{field}' must be of type {expected_type.__name__}, got {type(value).__name__}")
    
    # Validate total_score is positive
    if 'total_score' in input_json:
        total_score = input_json['total_score']
        if isinstance(total_score, (int, float)) and total_score <= 0:
            errors.append("total_score must be greater than 0")
    
    # Validate non-empty strings
    string_fields = ['subject', 'question', 'grading_guidelines', 'template_answer', 'student_answer']
    for field in string_fields:
        if field in input_json and isinstance(input_json[field], str):
            if not input_json[field].strip():
                errors.append(f"Field '{field}' cannot be empty")
    
    if errors:
        raise ValueError("Input validation failed:\n" + "\n".join(f"- {error}" for error in errors))
    
    return input_json


def validate_score_bounds(score: float, total_score: float, config: Dict[str, Any] = None) -> bool:
    """
    Check if score is within valid bounds (0 <= score <= total_score)
    
    Args:
        score: The awarded score
        total_score: Maximum possible score
        config: Configuration dictionary (optional)
        
    Returns:
        True if score is valid, False otherwise
    """
    if not isinstance(score, (int, float)):
        return False
    
    if not isinstance(total_score, (int, float)):
        return False
    
    # Check if strict bounds checking is enabled
    if config and not config.get('validation', {}).get('strict_score_bounds', True):
        # Allow some tolerance if strict mode is disabled
        return -0.1 <= score <= total_score + 0.1
    
    return 0 <= score <= total_score


def validate_output_format(marking_result: Dict[str, Any], config: Dict[str, Any] = None) -> Dict[str, Any]:
    """
    Verify the marking result has correct JSON structure
    
    Args:
        marking_result: The result from marking process
        config: Configuration dictionary (optional)
        
    Returns:
        Validated marking result
        
    Raises:
        ValueError: If structure is invalid
    """
    errors = []
    
    # Check top-level required fields
    required_top_level = ['score', 'rationale', 'human_review']
    for field in required_top_level:
        if field not in marking_result:
            errors.append(f"Missing top-level field: {field}")
    
    # Validate score
    if 'score' in marking_result:
        score = marking_result['score']
        if not isinstance(score, (int, float)):
            errors.append("Score must be a number")
    
    # Validate rationale structure
    if 'rationale' in marking_result:
        rationale = marking_result['rationale']
        if not isinstance(rationale, dict):
            errors.append("Rationale must be a dictionary")
        else:
            # Check bilingual content requirements based on config
            if not validate_bilingual_content(rationale, config):
                errors.append("Rationale does not meet bilingual content requirements")
    
    # Validate human_review structure
    if 'human_review' in marking_result:
        human_review = marking_result['human_review']
        if not isinstance(human_review, dict):
            errors.append("Human_review must be a dictionary")
        else:
            # Check required fields
            required_hr_fields = ['required', 'confidence_level', 'rationale']
            for field in required_hr_fields:
                if field not in human_review:
                    errors.append(f"Missing human_review field: {field}")
            
            # Validate specific fields
            if 'required' in human_review:
                if not isinstance(human_review['required'], bool):
                    errors.append("human_review.required must be boolean")
            
            if 'confidence_level' in human_review:
                confidence = human_review['confidence_level']
                if not validate_confidence_score(confidence, config):
                    errors.append("confidence_level does not meet configured requirements")
            
            if 'rationale' in human_review:
                hr_rationale = human_review['rationale']
                if not isinstance(hr_rationale, dict):
                    errors.append("human_review.rationale must be a dictionary")
                else:
                    if not validate_bilingual_content(hr_rationale, config):
                        errors.append("Human review rationale does not meet bilingual content requirements")
    
    if errors:
        raise ValueError("Output format validation failed:\n" + "\n".join(f"- {error}" for error in errors))
    
    return marking_result


def validate_bilingual_content(rationale: Dict[str, str], config: Dict[str, Any] = None) -> bool:
    """
    Ensure both English and Vietnamese content are present and non-empty
    
    Args:
        rationale: Dictionary with 'english' and 'vietnamese' keys
        config: Configuration dictionary (optional)
        
    Returns:
        True if both languages are present and non-empty
    """
    if not isinstance(rationale, dict):
        return False
    
    # Check if bilingual content is required by configuration
    require_bilingual = True
    if config:
        require_bilingual = config.get('marking', {}).get('require_bilingual', True)
    
    if not require_bilingual:
        # If bilingual is not required, just check that at least one language is present
        for lang in ['english', 'vietnamese']:
            if lang in rationale and isinstance(rationale[lang], str) and rationale[lang].strip():
                return True
        return False
    
    # If bilingual is required, check both languages
    required_languages = ['english', 'vietnamese']
    for lang in required_languages:
        if lang not in rationale:
            return False
        if not isinstance(rationale[lang], str):
            return False
        if not rationale[lang].strip():
            return False
    
    return True


def validate_confidence_score(confidence: float, config: Dict[str, Any] = None) -> bool:
    """
    Check if confidence score is within reasonable range (0.0 to 1.0)
    
    Args:
        confidence: Confidence level as numeric value
        config: Configuration dictionary (optional)
        
    Returns:
        True if confidence is valid
    """
    if not isinstance(confidence, (int, float)):
        return False
    
    # Get confidence bounds from config
    min_confidence = 0.0
    max_confidence = 1.0
    
    if config:
        marking_config = config.get('marking', {})
        min_confidence = marking_config.get('min_confidence', 0.0)
        max_confidence = marking_config.get('max_confidence', 1.0)
    
    return min_confidence <= confidence <= max_confidence


def validate_human_review_logic(human_review_data: Dict[str, Any], config: Dict[str, Any] = None) -> bool:
    """
    Verify human review flags are logical and consistent
    
    Args:
        human_review_data: Human review section of the result
        config: Configuration dictionary (optional)
        
    Returns:
        True if logic is consistent
    """
    if not isinstance(human_review_data, dict):
        return False
    
    required_fields = ['required', 'confidence_level', 'rationale']
    for field in required_fields:
        if field not in human_review_data:
            return False
    
    # Check types
    if not isinstance(human_review_data['required'], bool):
        return False
    
    if not validate_confidence_score(human_review_data['confidence_level'], config):
        return False
    
    # Validate rationale structure
    rationale = human_review_data['rationale']
    if not validate_bilingual_content(rationale, config):
        return False
    
    return True


def validate_marking_output(result: Dict[str, Any], total_score: float, config: Dict[str, Any] = None) -> Dict[str, Any]:
    """
    Comprehensive validation of marking output
    
    Args:
        result: Complete marking result
        total_score: Maximum possible score for bounds checking
        config: Configuration dictionary (optional)
        
    Returns:
        Validated result
        
    Raises:
        ValueError: If any validation fails
    """
    errors = []
    
    # Validate overall structure
    try:
        result = validate_output_format(result, config)
    except ValueError as e:
        errors.append(f"Format validation failed: {e}")
    
    # Validate score bounds
    if 'score' in result:
        if not validate_score_bounds(result['score'], total_score, config):
            errors.append(f"Score {result['score']} is not within bounds [0, {total_score}]")
    
    # Validate bilingual content (if required by config)
    if 'rationale' in result:
        if not validate_bilingual_content(result['rationale'], config):
            errors.append("Rationale must contain non-empty English and Vietnamese content")
    
    # Validate human review logic
    if 'human_review' in result:
        if not validate_human_review_logic(result['human_review'], config):
            errors.append("Human review data is inconsistent or invalid")
        
        # Validate human review rationale
        hr_rationale = result['human_review'].get('rationale', {})
        if not validate_bilingual_content(hr_rationale, config):
            errors.append("Human review rationale must contain non-empty English and Vietnamese content")
    
    # Check if rationale is required
    if config and config.get('validation', {}).get('require_rationale', True):
        if 'rationale' not in result or not result['rationale']:
            errors.append("Rationale is required by configuration")
    
    if errors:
        raise ValueError("Marking output validation failed:\n" + "\n".join(f"- {error}" for error in errors))
    
    return result