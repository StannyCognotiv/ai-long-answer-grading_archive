#!/usr/bin/env python3
"""
AWS Lambda handler for Vietnamese Long-Answer Grader
"""
import json
from src.marking.marking_orchestration import execute_marking_workflow


def lambda_handler(event, context):
    """
    AWS Lambda handler function
    
    Args:
        event: Input dictionary containing grading data
        context: Lambda context object (unused)
        
    Returns:
        Dictionary containing grading results
    """
    try:
        # Input validation - ensure required fields exist
        required_fields = ['grade', 'subject', 'question', 'total_score', 
                          'grading_guidelines', 'template_answer', 'student_answer']
        
        for field in required_fields:
            if field not in event:
                return {
                    'statusCode': 400,
                    'body': json.dumps({
                        'error': f'Missing required field: {field}'
                    })
                }
        
        # Use existing grading function
        result = execute_marking_workflow(event)
        
        # Return successful response
        return {
            'statusCode': 200,
            'body': json.dumps(result, ensure_ascii=False)
        }
        
    except Exception as e:
        # Return error response
        return {
            'statusCode': 500,
            'body': json.dumps({
                'error': f'Internal server error: {str(e)}'
            })
        }