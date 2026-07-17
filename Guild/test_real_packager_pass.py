import os
import sys
import time
import urllib.request
import subprocess
import shutil
from pathlib import Path
from unittest.mock import MagicMock
from agents.packager import PackagerAgent

def clean_port_5000():
    print("Checking if port 5000 is occupied...")
    try:
        # Check netstat for process listening on port 5000
        output = subprocess.check_output("netstat -ano", shell=True).decode()
        for line in output.splitlines():
            if ":5000 " in line and "LISTENING" in line:
                pid = line.strip().split()[-1]
                print(f"Port 5000 is occupied by PID {pid}. Killing it...")
                subprocess.run(f"taskkill /F /PID {pid}", shell=True, check=True)
                time.sleep(1)
                break
    except Exception as e:
        print(f"No process killed on port 5000: {e}")

def main():
    # Make sure port 5000 is clean first
    clean_port_5000()

    os.environ["DEMO_MODE"] = "fast"
    bus = MagicMock()
    memory = MagicMock()
    
    packager = PackagerAgent("packager_real_test", bus, memory)
    
    project_id = "real_packager_test_proj"
    project_dir = Path("output") / project_id
    if project_dir.exists():
        shutil.rmtree(project_dir)
        
    msg = {
        "project_id": project_id,
        "task_id": "task_real_packager",
        "payload": {
            "files": {
                "app.py": (
                    "from flask import Flask\n"
                    "app = Flask(__name__)\n"
                    "@app.route('/')\n"
                    "def index():\n"
                    "    return 'Hello from real packager run!'\n"
                ),
                "requirements.txt": "Flask==3.0.3\n"
            }
        }
    }
    
    print("Calling packager.on_approved with real Flask app...")
    packager.on_approved(msg)
    
    # Wait for the flask dev server to boot up
    print("Waiting 5 seconds for Flask dev server to start...")
    time.sleep(5)
    
    print("Attempting to connect to http://127.0.0.1:5000/ ...")
    try:
        response = urllib.request.urlopen("http://127.0.0.1:5000/", timeout=5)
        html = response.read().decode('utf-8')
        print(f"Success! Response from dev server: {html}")
        assert html == "Hello from real packager run!", "Response content mismatch!"
        print("REAL PACKAGER PASS VERIFIED!")
    except Exception as e:
        print(f"FAILED to connect or read from dev server: {e}")
        sys.exit(1)
    finally:
        # Clean up the process we just spawned
        clean_port_5000()
        
    sys.exit(0)

if __name__ == "__main__":
    main()
