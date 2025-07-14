"""
Orchestration workflow for the marking process
"""
import yaml
from typing import Dict, Any
from .marking import (
    MarkingResult,
    transform_input_for_prompt,
    call_marking_chain,
    parse_llm_response,
)
from .marking_validation import (
    validate_input_data,
    validate_marking_output
)
from .retry_utils import create_retry_wrapper



def load_configuration(config_path: str = "src/system/config.yaml") -> Dict[str, Any]:
    """
    Load system configuration
    
    Args:
        config_path: Path to configuration file
        
    Returns:
        Configuration dictionary
        
    Raises:
        FileNotFoundError: If config file not found
        ValueError: If config is invalid
    """
    # Create a temporary config for the retry decorator
    temp_config = {'retry': {'max_attempts': 3}}
    
    @create_retry_wrapper(temp_config)
    def _load_config_with_retry():
        with open(config_path, 'r', encoding='utf-8') as f:
            config = yaml.safe_load(f)
        
        # Validate required configuration sections
        required_sections = ['langchain']
        for section in required_sections:
            if section not in config:
                raise ValueError(f"Missing required configuration section: {section}")
        
        # Validate LangChain LLM configuration
        langchain_config = config.get('langchain', {})
        llm_config = langchain_config.get('llm', {})
        if not llm_config:
            raise ValueError("Missing LangChain LLM configuration")
        
        required_llm_fields = ['provider', 'model']
        for field in required_llm_fields:
            if field not in llm_config:
                raise ValueError(f"Missing required LLM configuration field: {field}")
        
        return config
    
    try:
        return _load_config_with_retry()
    except FileNotFoundError:
        raise FileNotFoundError(f"Configuration file not found: {config_path}")
    except yaml.YAMLError as e:
        raise ValueError(f"Invalid YAML configuration: {e}")


def get_response(formatted_data: Dict[str, Any], config: Dict[str, Any], total_score: float) -> Dict[str, Any]:
    """
    Get response from LLM with parsing and validation
    
    Args:
        formatted_data: Formatted data for the prompt
        config: Configuration dictionary
        total_score: Total score for validation
        
    Returns:
        Validated marking result
    """
    
    @create_retry_wrapper(config)
    def _get_response_with_retry():
        # Step 1: Call LangChain marking chain
        chain_response = call_marking_chain(formatted_data, config)
        
        # print("=" * 60)
        # print(chain_response)
        # print("=" * 60)
        
        # Step 2: Parse response (handled by JsonOutputParser now)
        parsed_result = parse_llm_response(chain_response, config)
        
        # Step 3: Validate output
        validated_result = validate_marking_output(parsed_result, total_score, config)
        
        return validated_result
    
    try:
        return _get_response_with_retry()
    except Exception as e:
        raise RuntimeError(f"Get response failed after retries: {e}")


def execute_marking_workflow(input_data: Dict[str, Any]) -> Dict[str, Any]:
    """
    Complete marking workflow from input to validated output
    
    Args:
        input_data: Dictionary containing all required marking inputs
        
    Returns:
        Validated marking result dictionary
        
    Raises:
        ValueError: If validation fails at any step
        RuntimeError: If API call or processing fails
    """
    # Load configuration first to get retry settings
    config = load_configuration()
    
    try:
        # Step 1: Input validation
        validated_input = validate_input_data(input_data)
        
        # Step 2: Transform inputs for prompt
        formatted_data = transform_input_for_prompt(validated_input)
        
        # Step 3: Get response with retry logic (API call + parsing + validation)
        total_score = float(input_data['total_score'])
        validated_result = get_response(formatted_data, config, total_score)
        
        return validated_result
        
    except Exception as e:
        # Re-raise with context about which step failed
        if isinstance(e, ValueError):
            raise e
        elif isinstance(e, RuntimeError):
            raise e
        else:
            raise RuntimeError(f"Unexpected error in marking workflow: {e}")