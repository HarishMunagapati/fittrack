import sys

def update_env(key, value):
    env_path = '.env'
    lines = []
    if os.path.exists(env_path):
        with open(env_path, 'r') as f:
            lines = f.readlines()
    
    updated = False
    for i, line in enumerate(lines):
        if line.startswith(f"{key}="):
            lines[i] = f"{key}={value}\n"
            updated = True
            break
            
    if not updated:
        lines.append(f"{key}={value}\n")
        
    with open(env_path, 'w') as f:
        f.writelines(lines)
    print(f"Updated {key} in .env")

import os
if __name__ == '__main__':
    if len(sys.argv) > 2:
        update_env(sys.argv[1], sys.argv[2])
