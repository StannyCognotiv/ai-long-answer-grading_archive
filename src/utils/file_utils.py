import json
import sys
import os
from datetime import datetime



def load_json_file(filename):
    """
    Load JSON data from file
    
    Args:
        filename: Path to JSON file
        
    Returns:
        Dictionary containing loaded JSON data
    """
    try:
        print(f"Loading input from {filename}...")
        
        with open(filename, 'r', encoding='utf-8') as f:
            input_data = json.load(f)
        
        print("Input loaded successfully.")
        return input_data
        
    except FileNotFoundError:
        print(f"Error: Input file '{filename}' not found.")
        sys.exit(1)
    except json.JSONDecodeError as e:
        print(f"Error: Invalid JSON in '{filename}': {e}")
        sys.exit(1)


def save_output_to_file(result, original_filename):
    """
    Save grading result to output file with timestamp
    
    Args:
        result: Grading result dictionary
        original_filename: Original input filename (for naming output)
    """
    try:
        # Create output directory if it doesn't exist
        output_dir = "static/output"
        os.makedirs(output_dir, exist_ok=True)
        
        # Generate timestamp
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        
        # Extract filename without extension
        base_filename = os.path.splitext(os.path.basename(original_filename))[0]
        
        # Create output filename
        output_filename = f"out_{base_filename}_{timestamp}.json"
        output_path = os.path.join(output_dir, output_filename)
        
        # Save result to file
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(result, f, ensure_ascii=False, indent=2)
        
        print(f"Output saved to: {output_path}")
        
    except Exception as e:
        print(f"Error saving output: {e}")