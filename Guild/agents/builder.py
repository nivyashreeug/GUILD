import json
import os
import time
from typing import Any, Dict
from google import genai
from google.genai import types

class BuilderAgent:
    def __init__(self, agent_id: str, message_bus: Any, memory_store: Any):
        self.agent_id = agent_id
        self.bus = message_bus
        self.memory = memory_store
        
        # Initialize Gemini Client
        api_key = os.getenv("GEMINI_API_KEY")
        if not api_key:
            raise ValueError("GEMINI_API_KEY environment variable is missing.")
        self.client = genai.Client(api_key=api_key)

    def on_task_broadcast(self, task: Dict[str, Any]):
        """Called when Planner broadcasts a new task."""
        profile = self.memory.get_agent_profile(self.agent_id)
        
        # Decide whether to claim based on profile
        if self.should_claim(task, profile):
            self.bus.publish("CLAIM", self.agent_id, task.get("project_id"), task.get("task_id"), payload=task)
            
    def should_claim(self, task: dict, profile: dict) -> bool:
        """
        Since we only have one Builder, we must claim all code generation tasks.
        """
        return True

    def on_claim_confirmed(self, task: dict):
        """Called when claim is accepted."""
        print(f"[{self.agent_id}] Claim confirmed for task {task.get('task_id')}. Generating code...")
        
        profile = self.memory.get_agent_profile(self.agent_id)
        req_cap = task.get("required_capability", "unknown")
        task_profile = profile.get(req_cap, {})
        
        # If we have a bad history, we still claim, but flag it so the Reviewer knows to scrutinize
        low_confidence = (task_profile.get("flag_rate", 0) > 0.5 and task_profile.get("confidence") in ["MEDIUM", "HIGH"])
        
        output = self.generate_code(task)
        
        payload = {
            "files": output,
            "task_type": req_cap
        }
        if low_confidence:
            payload["low_confidence"] = True
            
        self.bus.publish(
            "COMPLETE", 
            self.agent_id, 
            task.get("project_id"), 
            task.get("task_id"),
            payload=payload
        )
        print(f"[{self.agent_id}] Completed task {task.get('task_id')}.")

    def on_flagged(self, flag: dict):
        """Called when Reviewer flags output."""
        print(f"[{self.agent_id}] Task {flag.get('task_id')} flagged. Revising code...")
        revised = self.revise_code(flag)
        self.bus.publish(
            "COMPLETE", 
            self.agent_id, 
            flag.get("project_id"), 
            flag.get("task_id"),
            payload={
                "files": revised, 
                "revision": True,
                "task_type": flag.get("payload", {}).get("task_type", "unknown")
            }
        )
        print(f"[{self.agent_id}] Completed revision for task {flag.get('task_id')}.")
        
    def generate_code(self, task: dict) -> Dict[str, str]:
        prompt = f"""
You are a full-stack developer. Generate production-ready code for this task.

Task ID: {task.get("task_id")}
Description: {task.get("description")}
Required Capability: {task.get("required_capability")}
Acceptance Criteria: {json.dumps(task.get("acceptance_criteria", []))}

CRITICAL TECHNICAL CONSTRAINT:
You MUST use a small, fixed tech stack: Flask + SQLite with server-rendered HTML templates (Jinja2) or just a simple REST API if frontend is not required. Do NOT use React, Vue, Next.js, or complex frontends. Keep everything as simple as possible to ensure reliability during a live demo.
Ensure the implementation code, clear API contracts, and necessary configuration files (like requirements.txt) are generated.

Return your response as a valid JSON object mapping filenames to file contents. For example:
{{
  "app.py": "from flask import Flask\\n...",
  "templates/index.html": "<html>...</html>",
  "requirements.txt": "flask==3.0.0\\n"
}}
"""
        return self._call_gemini_with_retry(prompt)
        
    def revise_code(self, flag: dict) -> Dict[str, str]:
        prompt = f"""
You are a full-stack developer. Your previous code submission was flagged by the Reviewer.

Project ID: {flag.get("project_id")}
Task ID: {flag.get("task_id")}
Flag Details: {json.dumps(flag.get("flag_details", []))}

CRITICAL TECHNICAL CONSTRAINT:
Stick to the small, fixed tech stack: Flask + SQLite with server-rendered HTML templates.

Address ALL flagged issues and regenerate the complete code.
Return your response as a valid JSON object mapping filenames to file contents.
"""
        return self._call_gemini_with_retry(prompt)

    def _call_gemini_with_retry(self, prompt: str, max_retries: int = 1) -> Dict[str, str]:
        """
        Calls Gemini to generate code, expecting a JSON object.
        Implements a simple retry loop for malformed JSON or API errors.
        """
        for attempt in range(max_retries + 1):
            try:
                response = self.client.models.generate_content(
                    model="gemini-2.5-flash",
                    contents=prompt,
                    config=types.GenerateContentConfig(
                        response_mime_type="application/json"
                    )
                )
                
                output = response.text
                if not output:
                    raise ValueError("Empty response from Gemini")
                
                files = json.loads(output)
                if not isinstance(files, dict):
                    raise ValueError("Expected a JSON object mapping filenames to contents")
                
                return files
                
            except Exception as e:
                print(f"[{self.agent_id}] Error calling Gemini or parsing response on attempt {attempt + 1}: {e}")
                if attempt == max_retries:
                    raise RuntimeError(f"[{self.agent_id}] Failed to generate code after {max_retries + 1} attempts.") from e
                time.sleep(2)
        
        return {}
