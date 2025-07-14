#!/usr/bin/env python3
"""
Main entry point for Vietnamese Long-Answer Grader
"""
import sys
from src.marking.marking_orchestration import execute_marking_workflow
from src.utils.file_utils import load_json_file, save_output_to_file


def grade_long_answer(input_data):
    """
    Grade long answer using input data dictionary
    
    Args:
        input_data: Dictionary containing marking input data
        
    Returns:
        Marking result dictionary
    """
    try:
        print(f"Starting marking process...")
        
        # Execute marking workflow
        result = execute_marking_workflow(input_data)
        
        print("Marking completed successfully!")
        
        return result
        
    except Exception as e:
        print(f"Error during marking process: {e}")
        sys.exit(1)


if __name__ == "__main__":
    
    # test with sample file
    input_filename = 'static/input/test_input_1.json'
    input_data = load_json_file(input_filename)
    result = grade_long_answer(input_data)
    save_output_to_file(result, input_filename)
    
    # # test with all sample files
    # for input_filename in ['static/input/test_input_1.json', 'static/input/test_input_2.json', 
    #                        'static/input/test_input_3.json', 'static/input/test_input_4.json', 
    #                        'static/input/test_input_5.json']:
    #     print("="*50)        
    #     input_data = load_json_file(input_filename)
    #     result = grade_long_answer(input_data)
    #     save_output_to_file(result, input_filename)