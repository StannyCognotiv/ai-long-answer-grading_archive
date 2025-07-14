"""
Core marking functionality for Vietnamese Long-Answer Grader
"""
import os
import re
import json
import logging
from typing import Dict, Any, Optional
from dotenv import load_dotenv
from langchain_openai import ChatOpenAI
from langchain_core.prompts import PromptTemplate
from langchain_core.output_parsers import JsonOutputParser
from langchain_core.runnables import RunnableSequence
from pydantic import BaseModel, Field
from .retry_utils import create_retry_wrapper



# Load environment variables
load_dotenv()

def setup_logging(config: Dict[str, Any] = None):
    """
    Set up logging configuration based on config
    
    Args:
        config: Configuration dictionary (optional)
    """
    if config:
        logging_config = config.get('logging', {})
        log_level = logging_config.get('level', 'INFO')
        log_file = logging_config.get('file', 'grader.log')
        
        # Convert string level to logging constant
        numeric_level = getattr(logging, log_level.upper(), logging.INFO)
        
        # Configure logging
        logging.basicConfig(
            level=numeric_level,
            format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
            handlers=[
                logging.FileHandler(log_file),
                logging.StreamHandler()
            ]
        )
    else:
        # Default logging configuration
        logging.basicConfig(level=logging.INFO)


# class HumanReview(BaseModel):
#     """Model for human review section"""
#     required: bool
#     confidence_level: float = Field(ge=0.0, le=1.0)
#     rationale: Dict[str, str]


# class MarkingResult(BaseModel):
#     """Model for complete marking result"""
#     score: float
#     rationale: Dict[str, str]
#     human_review: HumanReview
    
class ScoreRationale(BaseModel):
    """Bilingual rationale with structured explanations"""
    english: str = Field(
        description="Detailed scoring explanation including guideline interpretation, specific evidence from student answer, and grade-level considerations using third-person language"
    )
    vietnamese: str = Field(
        description="Bản giải thích khách quan về điểm số bao gồm cách diễn giải hướng dẫn, bằng chứng cụ thể từ câu trả lời của học sinh, và các cân nhắc theo cấp độ lớp, sử dụng ngôn ngữ ngôi thứ ba"
    )

class HumanReviewRationale(BaseModel):
    """Bilingual rationale for human review decision"""
    english: str = Field(
        description="Specific explanation for review decision with objective reasoning"
    )
    vietnamese: str = Field(
        description="Giải thích cụ thể cho quyết định xem xét với lý luận khách quan"
    )

class HumanReview(BaseModel):
    """Model for human review section"""
    required: bool = Field(description="Whether human review is needed")
    confidence_level: float = Field(
        ge=0.0, le=1.0, 
        description="Between 0.0 and 1.0 based on objective criteria above"
    )
    rationale: HumanReviewRationale

class MarkingResult(BaseModel):
    """Model for complete marking result"""
    score: float = Field(description="Student's answer's numerical score")
    rationale: ScoreRationale
    human_review: HumanReview


def transform_input_for_prompt(input_data: Dict[str, Any]) -> Dict[str, Any]:
    """
    Transform and validate input data for prompt construction
    
    Args:
        input_data: Raw input data dictionary
        
    Returns:
        Transformed data ready for prompt
    """
    # Create a copy to avoid modifying original
    transformed_data = input_data.copy()
    
    # Ensure all required fields have default values
    required_fields = {
        'grade': '',
        'subject': '',
        'question': '',
        'total_score': 0,
        'grading_guidelines': '',
        'template_answer': '',
        'student_answer': ''
    }
    
    for field, default_value in required_fields.items():
        if field not in transformed_data or transformed_data[field] is None:
            transformed_data[field] = default_value
    
    # Convert total_score to string for prompt formatting
    transformed_data['total_score'] = str(transformed_data['total_score'])
    
    return transformed_data


def load_marking_prompt(config: Dict[str, Any]) -> str:
    """Load and return the marking prompt from configured path"""
    prompt_path = config.get('langchain', {}).get('prompt', {}).get('template_path', 'prompts/marking_prompt.txt')
    try:
        with open(prompt_path, 'r', encoding='utf-8') as f:
            return f.read()
    except FileNotFoundError:
        raise FileNotFoundError(f"Marking prompt not found: {prompt_path}")


def create_prompt_template(config: Dict[str, Any]) -> PromptTemplate:
    """
    Create LangChain PromptTemplate for marking
    
    Args:
        config: Configuration dictionary
    
    Returns:
        PromptTemplate configured for marking workflow
    """
    base_prompt = load_marking_prompt(config)
    
    # Add input data section to the prompt
    full_prompt = base_prompt + """

---INPUT DATA---
**GRADE:** {grade}
**SUBJECT:** {subject}
**QUESTION:** 
{question}
**TOTAL SCORE:** {total_score}
**GRADING GUIDELINES:**
{grading_guidelines}
**TEMPLATE ANSWER:**
{template_answer}
**STUDENT ANSWER:**
{student_answer}
---END INPUT---

Remember: You are an experienced educator who adapts to various guideline formats while maintaining strict consistency. Your goal is accurate, fair assessment that serves student learning, regardless of how guidelines are presented. Return your assessment in the specified JSON format.
"""
    
    return PromptTemplate(
        template=full_prompt,
        input_variables=[
            "grade", "subject", "question", "total_score", 
            "grading_guidelines", "template_answer", "student_answer"
        ]
    )


def create_langchain_llm(config: Dict[str, Any]) -> ChatOpenAI:
    """
    Create LangChain OpenAI LLM instance
    
    Args:
        config: Configuration dictionary
        
    Returns:
        Configured ChatOpenAI instance
    """
    api_key = os.getenv('OPENAI_API_KEY')
    if not api_key:
        raise ValueError("OPENAI_API_KEY not found in environment variables")
    
    llm_config = config.get('langchain', {}).get('llm', {})
    
    model = llm_config.get('model', 'gpt-4')
    temperature = llm_config.get('temperature', 0.1)
    max_tokens = llm_config.get('max_tokens', 9999)
    print(f"model used: {model}")
    print(f"temperature: {temperature}")
    print(f"max_tokens: {max_tokens}")
    
    return ChatOpenAI(
        model=model,
        temperature=temperature,
        max_tokens=max_tokens,
        api_key=api_key
    )


def create_output_parser() -> JsonOutputParser:
    """
    Create LangChain JSON output parser with MarkingResult validation
    
    Returns:
        JsonOutputParser configured for MarkingResult
    """
    return JsonOutputParser(pydantic_object=MarkingResult)


def remove_trailing_commas(json_str: str) -> str:
    """Remove trailing commas that cause JSON parsing errors"""
    # Remove comma before closing brace or bracket (with optional whitespace)
    json_str = re.sub(r',(\s*[}\]])', r'\1', json_str)
    return json_str


def clean_json_response(text: str) -> str:
    """Remove markdown code blocks and fix trailing commas"""
    # Remove code block markers
    cleaned = re.sub(r'^```(?:json)?\s*', '', text.strip())
    cleaned = re.sub(r'\s*```\s*$', '', cleaned)
    
    # Fix trailing commas - this is the key addition
    cleaned = remove_trailing_commas(cleaned)
    
    return cleaned.strip()


def call_marking_chain(question_data: Dict[str, Any], config: Dict[str, Any]) -> Dict[str, Any]:
    """
    Execute marking chain with question data
    
    Args:
        question_data: Dictionary containing all question information
        config: Configuration dictionary
        
    Returns:
        Marking result dictionary
    """
    
    prompt_template = create_prompt_template(config)
    llm = create_langchain_llm(config)
    output_parser = create_output_parser()
    
    # Create chain without parser first to get raw response
    chain_without_parser = prompt_template | llm
    raw_response = chain_without_parser.invoke(question_data)
    response_text = raw_response.content if hasattr(raw_response, 'content') else raw_response
    
    # # Print the raw response
    # print("=== RAW LLM RESPONSE ===")
    # print(response_text)
    # print("========================")
    
    # Now parse the response
    cleaned_text = clean_json_response(response_text)
    parsed_result = output_parser.parse(cleaned_text)
    
    return parsed_result


def parse_llm_response(response: Any, config: Dict[str, Any] = None) -> Dict[str, Any]:
    """
    Parse LLM response (already handled by custom MarkdownJsonOutputParser)
    
    Args:
        response: LangChain response (already parsed by MarkdownJsonOutputParser)
        config: Configuration dictionary (optional)
        
    Returns:
        Parsed response as dictionary
    """
    if isinstance(response, dict):
        parsed_response = response
    elif isinstance(response, MarkingResult):
        # Convert Pydantic model to dict
        parsed_response = response.model_dump()
    elif isinstance(response, str):
        # Handle JSON string response (fallback)
        try:
            parsed_response = json.loads(response)
        except json.JSONDecodeError as e:
            raise ValueError(f"Invalid JSON string: {e}")
    else:
        raise ValueError(f"Unexpected response type: {type(response)}")
    
    # Apply output formatting based on config
    if config:
        output_config = config.get('output', {})
        
        # Handle output format
        output_format = output_config.get('format', 'json')
        if output_format == 'dict':
            # Already a dict, no conversion needed
            pass
        elif output_format == 'json':
            # Ensure it's serializable as JSON
            json.dumps(parsed_response)  # This will raise if not serializable
        
        # Handle metadata inclusion
        include_metadata = output_config.get('include_metadata', True)
        if not include_metadata:
            # Remove metadata fields if they exist
            metadata_fields = ['timestamp', 'version', 'system_info']
            for field in metadata_fields:
                parsed_response.pop(field, None)
    
    return parsed_response