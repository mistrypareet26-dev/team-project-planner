import json
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DB_DIR = BASE_DIR/"db"


def load_data(filename):
    
    file_path = DB_DIR/filename
    
    if not file_path.exists():
        return []
    
    try:
        with open(file_path,'r') as file:
            return json.load(file)
        
    except json.JSONDecodeError:
        raise ValueError(f'Invalid data in {filename}')
    

DB_DIR.mkdir(exist_ok=True)
def save_data(filename, data):
    
    file_path = DB_DIR/filename
    temp_path = file_path.with_suffix(file_path.suffix + ".tmp")
    
    with open(temp_path, 'w') as file:
        json.dump(data, file, indent = 4)
        
    temp_path.replace(file_path)
    