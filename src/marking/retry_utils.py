"""
Simple retry utility for handling probabilistic failures
"""
import logging
from typing import Callable, Any, Dict
from functools import wraps

logger = logging.getLogger(__name__)



def simple_retry(max_attempts: int = 3):
    """
    Simple retry decorator for probabilistic failures
    
    Args:
        max_attempts: Maximum number of attempts (default: 3)
        
    Returns:
        Decorator function
    """
    def decorator(func: Callable) -> Callable:
        @wraps(func)
        def wrapper(*args, **kwargs) -> Any:
            last_exception = None
            
            for attempt in range(1, max_attempts + 1):
                # Log the start of each attempt
                if attempt == 1:
                    logger.info(f"Starting {func.__name__} (attempt {attempt}/{max_attempts})")
                else:
                    logger.info(f"Retrying {func.__name__} (attempt {attempt}/{max_attempts})")
                
                try:
                    result = func(*args, **kwargs)
                    if attempt > 1:
                        logger.info(f"{func.__name__} succeeded on attempt {attempt}/{max_attempts}")
                    else:
                        logger.info(f"{func.__name__} succeeded on first attempt")
                    return result
                except Exception as e:
                    last_exception = e
                    if attempt < max_attempts:
                        logger.warning(f"{func.__name__} failed on attempt {attempt}/{max_attempts}: {e}")
                    else:
                        logger.error(f"{func.__name__} failed after {max_attempts} attempts: {e}")
            
            # If we get here, all attempts failed
            logger.error(f"All {max_attempts} attempts failed for {func.__name__}, final exception: {last_exception}")
            raise last_exception
        
        return wrapper
    return decorator


def get_retry_config(config: Dict[str, Any]) -> int:
    """
    Extract retry configuration from config dictionary
    
    Args:
        config: Configuration dictionary
        
    Returns:
        Maximum number of retry attempts
    """
    return config.get('retry', {}).get('max_attempts', 3)


def create_retry_wrapper(config: Dict[str, Any]) -> Callable:
    """
    Create a retry wrapper with configuration from config
    
    Args:
        config: Configuration dictionary
        
    Returns:
        Configured retry decorator
    """
    max_attempts = get_retry_config(config)
    return simple_retry(max_attempts)