import os
import subprocess
import time
from typing import Any, Dict
from pathlib import Path

class PackagerAgent:
    def __init__(self, agent_id: str, message_bus: Any, memory_store: Any):
        self.agent_id = agent_id
        self.bus = message_bus
        self.memory = memory_store
        
        self.output_dir = Path("output")
        self.output_dir.mkdir(exist_ok=True)
        self.dev_server_proc = None

    def on_approved(self, msg: Dict[str, Any]):
        """Called when Reviewer approves a task output."""
        project_id = msg.get("project_id", "default_project")
        payload = msg.get("payload", {})
        files = payload.get("files", {})
        
        if not files:
            print(f"[{self.agent_id}] No files found in APPROVE message payload.")
            return
            
        print(f"[{self.agent_id}] Packaging project {project_id}...")
        
        project_dir = self.output_dir / project_id
        project_dir.mkdir(exist_ok=True)
        
        # Write files
        for filepath, content in files.items():
            full_path = project_dir / filepath
            # Ensure subdirectories exist
            full_path.parent.mkdir(parents=True, exist_ok=True)
            with open(full_path, "w", encoding="utf-8") as f:
                f.write(content)
        
        # Write standard Dockerfile
        dockerfile_path = project_dir / "Dockerfile"
        if not dockerfile_path.exists():
            dockerfile_content = """FROM python:3.9-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
ENV FLASK_APP=app.py
ENV FLASK_RUN_HOST=0.0.0.0
CMD ["flask", "run"]
"""
            with open(dockerfile_path, "w", encoding="utf-8") as f:
                f.write(dockerfile_content)

        # Write standard docker-compose.yml
        compose_path = project_dir / "docker-compose.yml"
        if not compose_path.exists():
            compose_content = f"""version: '3.8'
services:
  web:
    build: .
    ports:
      - "5000:5000"
    volumes:
      - .:/app
    environment:
      - FLASK_ENV=development
"""
            with open(compose_path, "w", encoding="utf-8") as f:
                f.write(compose_content)
                
        print(f"[{self.agent_id}] Files written to {project_dir}")

        demo_mode = os.getenv("DEMO_MODE", "")
        
        if demo_mode == "fast":
            print(f"[{self.agent_id}] DEMO_MODE=fast. Skipping Docker build. Launching dev server directly...")
            self._launch_dev_server(project_dir)
        else:
            print(f"[{self.agent_id}] DEMO_MODE not 'fast'. Building Docker container...")
            self._launch_docker(project_dir)

    def _launch_dev_server(self, project_dir: Path):
        """Launch the Flask app directly using python -m flask run or similar."""
        try:
            # Handle port collisions by killing the process we previously spawned ourselves
            if self.dev_server_proc and self.dev_server_proc.poll() is None:
                print(f"[{self.agent_id}] Terminating previous dev server (PID {self.dev_server_proc.pid})...")
                try:
                    self.dev_server_proc.terminate()
                    self.dev_server_proc.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    print(f"[{self.agent_id}] Previous process did not exit. Killing forcefully...")
                    self.dev_server_proc.kill()
                    self.dev_server_proc.wait()
                except Exception as pe:
                    print(f"[{self.agent_id}] Error terminating previous dev server process: {pe}")
                self.dev_server_proc = None

            # Install dependencies locally first if requirements.txt exists
            requirements_path = project_dir / "requirements.txt"
            if requirements_path.exists():
                print(f"[{self.agent_id}] Installing local requirements for fast demo mode...")
                subprocess.run(
                    ["py", "-m", "pip", "install", "-r", "requirements.txt"],
                    cwd=str(project_dir),
                    check=True
                )
            else:
                print(f"[{self.agent_id}] No requirements.txt found. Skipping local requirements installation.")
            
            print(f"[{self.agent_id}] Starting Flask dev server...")
            # We use Popen so we don't block the agent
            env = os.environ.copy()
            env["FLASK_APP"] = "app.py"
            env["FLASK_DEBUG"] = "1"
            
            self.dev_server_proc = subprocess.Popen(
                ["py", "-m", "flask", "run", "--port", "5000"],
                cwd=str(project_dir),
                env=env
            )
            print(f"[{self.agent_id}] Dev server launched successfully (PID {self.dev_server_proc.pid}) on port 5000.")
        except Exception as e:
            print(f"[{self.agent_id}] Error launching dev server: {e}")

    def _launch_docker(self, project_dir: Path):
        """Launch the project using docker-compose."""
        try:
            print(f"[{self.agent_id}] Running docker-compose up -d --build...")
            subprocess.run(
                ["docker-compose", "up", "-d", "--build"],
                cwd=str(project_dir),
                check=True
            )
            print(f"[{self.agent_id}] Docker container launched successfully.")
        except Exception as e:
            print(f"[{self.agent_id}] Error launching Docker container. Ensure Docker is running. Details: {e}")
