import os
import re
import json

def parse_markdown(content):
    data = {}
    
    # Extract Date
    date_match = re.search(r'# .*? Log [—-] (\d{4}-\d{2}-\d{2})', content)
    if not date_match:
        date_match = re.search(r'\*\*Date:\*\*\s*(\d{4}-\d{2}-\d{2})', content)
    data['date'] = date_match.group(1) if date_match else '2026-11-27'
    
    # Extract Weight
    weight_match = re.search(r'\*\*Weight:\*\*\s*(\d+(\.\d+)?)\s*kg', content)
    if not weight_match:
        weight_match = re.search(r'Weight:\s*(\d+(\.\d+)?)', content)
    data['weight'] = float(weight_match.group(1)) if weight_match else 0.0
    
    # Extract Calories
    cal_match = re.search(r'Total\s*\|\s*\|\s*\*\*([\d,]+)\s*kcal\*\*', content)
    if not cal_match:
        cal_match = re.search(r'\*\*([\d,]+)\s*kcal\*\*', content)
    data['calories'] = int(cal_match.group(1).replace(',', '')) if cal_match else 0
    data['caloriesTarget'] = 2200
    
    # Extract Protein
    protein_match = re.search(r'Total\s*\|\s*\|\s*[\d,]+\s*kcal\s*\|\s*\*\*(\d+)g\*\*', content)
    if not protein_match:
        protein_match = re.search(r'Protein:\s*(\d+)g', content)
    data['protein'] = int(protein_match.group(1)) if protein_match else 135
    data['proteinTarget'] = 140
    
    # Extract Steps
    steps_match = re.search(r'\|\s*\*\*Steps\*\*\s*\|\s*([\d,]+)', content)
    if not steps_match:
        steps_match = re.search(r'Total Steps:\s*([\d,]+)', content)
    data['steps'] = int(steps_match.group(1).replace(',', '')) if steps_match else 0
    data['stepsGoal'] = 10000

    # Extract Activity Table details
    activities = []
    activity_section = re.search(r'## 🏃 Steps & Activity.*?\n(.*?)(?=\n##|$)', content, re.DOTALL)
    if activity_section:
        lines = activity_section.group(1).strip().split('\n')
        for line in lines:
            if '|' in line and '---' not in line and 'Metric' not in line:
                parts = [p.strip() for p in line.split('|')[1:-1]]
                if len(parts) >= 3:
                    metric = parts[0].replace('**', '').strip()
                    achieved = parts[1].strip()
                    target = parts[2].strip()
                    details = parts[3].strip() if len(parts) > 3 else ''
                    activities.append({'metric': metric, 'achieved': achieved, 'target': target, 'details': details})
    data['activities'] = activities

    # Extract Meals (Itemized Breakdown)
    meals = []
    meal_section = re.search(r'## 🥗 Calories & Meals.*?\n(.*?)(?=\n##|$)', content, re.DOTALL)
    if meal_section:
        lines = meal_section.group(1).strip().split('\n')
        for line in lines:
            if '|' in line and '---' not in line and 'Meal Category' not in line and 'Total' not in line:
                parts = [p.strip() for p in line.split('|')[1:-1]]
                if len(parts) >= 4:
                    cat = re.sub(r'<[^>]*>', '', parts[0]).replace('**', '').strip()
                    food = re.sub(r'<[^>]*>', '<br>', parts[1]).replace('**', '').strip()
                    qty = re.sub(r'<[^>]*>', '<br>', parts[2]).replace('**', '').strip()
                    kcal = re.sub(r'<[^>]*>', '', parts[3]).replace('**', '').strip()
                    meals.append({'category': cat, 'food': food, 'portion': qty, 'calories': kcal})
    data['meals'] = meals

    # Extract Workouts
    workouts = []
    workout_section = re.search(r'## 🏋️ Workouts.*?\n(.*?)(?=\n##|$)', content, re.DOTALL)
    if workout_section:
        lines = workout_section.group(1).strip().split('\n')
        for line in lines:
            if '|' in line and '---' not in line and 'Exercise' not in line:
                parts = [p.strip() for p in line.split('|')[1:-1]]
                if len(parts) >= 4:
                    ex = parts[0].replace('**', '').strip()
                    dur = parts[1].strip()
                    intensity = parts[2].strip()
                    cb = parts[3].replace('**', '').strip()
                    workouts.append({'exercise': ex, 'duration': dur, 'intensity': intensity, 'calories': cb})
    data['workouts'] = workouts

    # Extract Notes
    notes_match = re.search(r'## 📝 Notes & Reflections.*?\n(.*?)(?=\n#|$)', content, re.DOTALL)
    if notes_match:
        data['notes'] = notes_match.group(1).strip()
    else:
        data['notes'] = 'No notes recorded.'
        
    return data

def generate():
    root = './2026'
    all_data = []
    
    if not os.path.exists(root):
        print(f"Error: {root} directory not found.")
        return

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
    
    all_data.sort(key=lambda x: x['date'], reverse=True)
    
    with open('data.json', 'w') as f:
        json.dump(all_data, f, indent=2)
    with open('logs.json', 'w') as f:
        json.dump(all_data, f, indent=2)
    
    print(f"Generated data.json and logs.json with {len(all_data)} detailed entries.")

if __name__ == "__main__":
    generate()
