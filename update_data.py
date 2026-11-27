import os
import re
import json
from datetime import datetime

def parse_markdown(content):
    data = {}
    
    # Extract Date
    date_match = re.search(r'# .*? Log [—-] (\d{4}-\d{2}-\d{2})', content)
    if date_match:
        data['date'] = date_match.group(1)
    
    # Extract Weight
    weight_match = re.search(r'\*\*Weight:\*\*\s*(\d+(\.\d+)?)\s*kg', content)
    if not weight_match:
        weight_match = re.search(r'Weight:\s*(\d+(\.\d+)?)', content)
    if weight_match:
        data['weight'] = float(weight_match.group(1))
    
    # Extract Calories
    cal_match = re.search(r'\*\*([\d,]+)\s*kcal\*\*', content)
    if cal_match:
        data['calories'] = int(cal_match.group(1).replace(',', ''))
        
    # Extract Macros
    protein_match = re.search(r'Total\s*\|\s*\|\s*[\d,]+\s*kcal\s*\|\s*\*\*(\d+)g\*\*', content)
    if protein_match:
        data['protein'] = int(protein_match.group(1))
    
    # Placeholder for targets (could be dynamic based on height/weight in real app)
    data['caloriesTarget'] = 2200
    data['proteinTarget'] = 140
    
    # Extract Steps
    steps_match = re.search(r'Total Steps:\s*([\d,]+)', content)
    if steps_match:
        data['steps'] = int(steps_match.group(1).replace(',', ''))
        
    # Extract Workouts
    workouts = []
    workout_section = re.search(r'### Workouts\n(.*?)(?=\n###|$)', content, re.DOTALL)
    if workout_section:
        workout_lines = workout_section.group(1).strip().split('\n')
        for line in workout_lines:
            m = re.search(r'- \*\*(.*?)\*\*: (\d+) min, ([\d,]+) kcal', line)
            if m:
                workouts.append({
                    'type': m.group(1),
                    'duration': int(m.group(2)),
                    'calories': int(m.group(3).replace(',', ''))
                })
    data['workouts'] = workouts
    
    return data

def generate():
    root = './2026'
    all_data = []
    all_logs = []
    
    if not os.path.exists(root):
        print(f"Error: {root} directory not found.")
        return

    # Walk through year/MMM/DD structure
    for year in sorted(os.listdir('.')):
        if not re.match(r'^\d{4}$', year): continue
        year_path = os.path.join('.', year)
        for mon in sorted(os.listdir(year_path)):
            mon_path = os.path.join(year_path, mon)
            if not os.path.isdir(mon_path): continue
            for day in sorted(os.listdir(mon_path)):
                day_path = os.path.join(mon_path, day)
                if not os.path.isdir(day_path): continue
                for file in os.listdir(day_path):
                    if file.endswith('.md'):
                        path = os.path.join(day_path, file)
                        with open(path, 'r') as f:
                            content = f.read()
                            parsed = parse_markdown(content)
                            if 'date' in parsed:
                                all_data.append(parsed)
                                all_logs.append({
                                    'date': parsed['date'],
                                    'content': content
                                })
    
    # Sort by date
    all_data.sort(key=lambda x: x['date'])
    all_logs.sort(key=lambda x: x['date'], reverse=True)
    
    with open('data.json', 'w') as f:
        json.dump(all_data, f, indent=2)
    with open('logs.json', 'w') as f:
        json.dump(all_logs, f, indent=2)
    
    print(f"Generated data.json and logs.json with {len(all_data)} entries.")

if __name__ == "__main__":
    generate()
