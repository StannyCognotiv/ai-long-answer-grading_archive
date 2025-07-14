# Vietnamese Long-Answer Grader - Marking System

A modular AI-powered system for grading Vietnamese long-answer questions with support for unstructured grading guidelines.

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

## Configuration

Edit `system/config.yaml` to customize:

- LangChain LLM settings (model, temperature, tokens)
- Prompt template configuration
- Chain behavior and output parsing
- Validation settings and output format

## Notes

- Ensure OpenAI API keys are properly configured before running
- The system uses LangChain for structured LLM interactions
- Confidence levels are now numeric (0.0-1.0) for better precision
- Pydantic models ensure type safety and data validation
- Human review flags are included for edge cases
- All outputs include confidence levels and bilingual rationales