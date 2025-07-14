# Vietnamese Long-Answer Grader - Marking System

A modular AI-powered system for grading Vietnamese long-answer questions with support for unstructured grading guidelines.

## Quick Start

1. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

2. **Configure API keys:**
   - Edit `.env` file and add your OpenAI API key:
   ```
   OPENAI_API_KEY=your_actual_api_key_here
   ```

3. **Run with sample input:**
   ```bash
   python main.py
   ```

4. **Run with custom input file:**
   ```bash
   python main.py your_input.json
   ```

## Input Format

Your JSON input should contain:

```json
{
  "grade": "10",
  "subject": "Lịch sử", 
  "question": "Your Vietnamese question here",
  "total_score": 10,
  "grading_guidelines": "3 điểm cho nguyên nhân, 4 điểm cho tác động...",
  "template_answer": "Expected answer elements",
  "student_answer": "Student's response to evaluate"
}
```

## Features

- **Flexible Guidelines**: Handles unstructured grading guidelines in various formats
- **Bilingual Output**: Results in both English and Vietnamese
- **LangChain Integration**: Modern LLM framework with structured output parsing
- **Numeric Confidence Levels**: Confidence scores from 0.0 to 1.0 for better precision
- **Modular Design**: Easy to extend with additional modules
- **Comprehensive Validation**: Input and output validation at each step
- **Pydantic Models**: Structured data validation with type safety

## Configuration

Edit `system/config.yaml` to customize:

- LangChain LLM settings (model, temperature, tokens)
- Prompt template configuration
- Chain behavior and output parsing
- Validation settings and output format

## Project Structure

```
├── main.py                    # Entry point
├── system/
│   └── config.yaml           # System configuration
├── marking/
│   ├── marking.py            # Core marking functions
│   ├── marking_validation.py # Validation functions
│   └── marking_orchestration.py # Workflow orchestration
├── prompts/
│   └── enhanced_marking_prompt.txt # Marking prompt
├── sample_input.json         # Example input
└── requirements.txt          # Python dependencies
```

## Testing

Basic validation tests are included. Run individual components:

```python
# Test input validation
from marking.marking_validation import validate_input_data

# Test LangChain components
from marking.marking import create_prompt_template, create_output_parser

# Test full workflow
from marking.marking_orchestration import execute_marking_workflow
```

## Next Steps

This marking system is designed to be extended with:

- Guidelines generation module
- Guidelines validation module  
- Batch processing capabilities
- Web interface
- Advanced LangChain features (memory, callbacks, monitoring)

## Notes

- Ensure OpenAI API keys are properly configured before running
- The system uses LangChain for structured LLM interactions
- Confidence levels are now numeric (0.0-1.0) for better precision
- Pydantic models ensure type safety and data validation
- Human review flags are included for edge cases
- All outputs include confidence levels and bilingual rationales