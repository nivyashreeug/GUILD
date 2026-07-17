import json
import os
import time
from typing import Any, Dict
from google import genai
from google.genai import types

class ReviewerAgent:
    def __init__(self, agent_id: str, message_bus: Any, memory_store: Any):
        self.agent_id = agent_id
        self.bus = message_bus
        self.memory = memory_store
        
        api_key = os.getenv("GEMINI_API_KEY")
        if not api_key:
            raise ValueError("GEMINI_API_KEY environment variable is missing.")
        self.client = genai.Client(api_key=api_key)

    def on_task_complete(self, task: Dict[str, Any]):
        """Called when Builder emits a COMPLETE message."""
        payload = task.get("payload", {})
        files = payload.get("files", {})
        builder_id = task.get("agent_id")
        
        print(f"[{self.agent_id}] Reviewing completion for task {task.get('task_id')} from {builder_id}...")
        
        # Check memory for builder's historical weaknesses
        profile = self.memory.get_agent_profile(builder_id)
        # We can pass the profile into the prompt to focus scrutiny, or use the payload flag.
        is_low_confidence = payload.get("low_confidence", False)
        
        review_result = self._review_code(task, files, profile, is_low_confidence)
        
        flags = review_result.get("flags", [])
        
        # Check if there are any CRITICAL flags
        has_critical = any(f.get("severity") == "CRITICAL" for f in flags)
        
        task_type = payload.get("task_type", "unknown")
        
        if has_critical:
            # Emit FLAG message
            print(f"[{self.agent_id}] Found CRITICAL issues in task {task.get('task_id')}. Flagging.")
            self.bus.publish(
                "FLAG",
                self.agent_id,
                task.get("project_id"),
                task.get("task_id"),
                payload={
                    "flag_details": flags,
                    "builder_id": builder_id,
                    "task_type": task_type
                }
            )
        else:
            # Emit APPROVE message
            print(f"[{self.agent_id}] Task {task.get('task_id')} approved.")
            self.bus.publish(
                "APPROVE",
                self.agent_id,
                task.get("project_id"),
                task.get("task_id"),
                payload={
                    "files": files, 
                    "warnings": flags,
                    "builder_id": builder_id,
                    "task_type": task_type
                }
            )

    def _review_code(self, task: Dict[str, Any], files: Dict[str, str], profile: dict, is_low_confidence: bool) -> Dict[str, Any]:
        """Calls Gemini to review the code files against constraints and acceptance criteria."""
        
        # Context about the builder
        builder_context = "Normal review process."
        if is_low_confidence:
            builder_context = "WARNING: The submitting agent has a historically high failure rate for this task type. SCRUTINIZE CAREFULLY."

        files_json = json.dumps(files, indent=2)
        
        prompt = f"""
You are an expert code reviewer. Review the following code submission against the constraints and acceptance criteria.

Task ID: {task.get("task_id")}
{builder_context}

CRITICAL CONSTRAINTS TO ENFORCE:
1. Tech stack MUST be Flask + SQLite with server-rendered HTML (Jinja2). 
2. NO JavaScript frameworks (React, Vue, Next.js, etc.) are allowed.
3. Check for correct file extensions (.py, .html, .txt).
4. All data-modifying REST API endpoints (POST, PUT, PATCH, DELETE) MUST have robust input validation (e.g., verifying fields are present, not empty, and type-checked). If validation is missing, you MUST flag it as CRITICAL.

SUBMITTED FILES:
{files_json}

If there are any violations of the critical constraints or any functional bugs, you MUST flag them.
For each issue, specify:
- "issue": The specific problem
- "file": The file where the issue exists
- "suggested_fix": A suggested fix
- "severity": "CRITICAL" (must fix before deploy, e.g. constraint violation, syntax error, bug) or "WARNING" (should fix, e.g. code style)

Return your response as a valid JSON object matching this structure:
{{
  "flags": [
    {{
      "issue": "Used React instead of Jinja2",
      "file": "templates/index.jsx",
      "suggested_fix": "Rewrite as standard HTML template",
      "severity": "CRITICAL"
    }}
  ]
}}
If the code is perfectly fine and follows all constraints, return an empty flags array: {{ "flags": [] }}
"""
        return self._call_gemini_with_retry(prompt)

    def _call_gemini_with_retry(self, prompt: str, max_retries: int = 1) -> Dict[str, Any]:
        """
        Calls Gemini to generate the review output, expecting a JSON object.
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
                
                result = json.loads(output)
                if not isinstance(result, dict) or "flags" not in result:
                    raise ValueError("Expected a JSON object with a 'flags' key")
                
                return result
                
            except Exception as e:
                print(f"[{self.agent_id}] Error calling Gemini or parsing response on attempt {attempt + 1}: {e}")
                if attempt == max_retries:
                    raise RuntimeError(f"[{self.agent_id}] Failed to review code after {max_retries + 1} attempts.") from e
                time.sleep(2)
        
        return {"flags": []}
