import json
import os
import time
from typing import Any, Dict, List
from google import genai
from google.genai import types

class PlannerAgent:
    def __init__(self, agent_id: str, message_bus: Any, memory_store: Any):
        self.agent_id = agent_id
        self.bus = message_bus
        self.memory = memory_store
        
        # Initialize Gemini Client
        api_key = os.getenv("GEMINI_API_KEY")
        if not api_key:
            raise ValueError("GEMINI_API_KEY environment variable is missing.")
        self.client = genai.Client(api_key=api_key)

    def plan_project(self, project_id: str, project_description: str) -> None:
        """
        Decomposes the project description into tasks based on agent capabilities
        and broadcasts them to the message bus.
        """
        # Retrieve agent capability profiles, optionally excluding those with LOW confidence
        profiles = self.memory.get_all_profiles()
        
        prompt = self._build_prompt(project_description, profiles)
        
        # Call Gemini to get structured output with basic error handling
        tasks = self._call_gemini_with_retry(prompt)
        
        # Broadcast tasks
        for task in tasks:
            task_id = task.get("task_id", f"task_{int(time.time()*1000)}")
            self.bus.publish(
                msg_type="BROADCAST",
                agent_id=self.agent_id,
                project_id=project_id,
                task_id=task_id,
                payload=task
            )
            print(f"[{self.agent_id}] Broadcasted task {task_id}: {task.get('description', '')}")

    def _build_prompt(self, description: str, profiles: List[Dict[str, Any]]) -> str:
        profiles_str = json.dumps(profiles, indent=2)
        
        return f"""
You are a technical architect. Given a user's application description, break it down
into discrete, implementable tasks. For each task, specify:
- "task_id": A unique string identifier for the task
- "description": Task description
- "required_capability": The required capability (database, frontend, api, auth, styling)
- "dependencies": A list of task_ids that this task depends on
- "acceptance_criteria": A list of criteria for the task to be approved

Before planning, review the provided agent capability profiles:
{profiles_str}

Tailor the breakdown to the team's known strengths. If an agent has historically struggled with a task type (e.g. high flag_rate), break that work into smaller, more explicit pieces, and explicitly include instructions/acceptance criteria targeting their historical weaknesses (such as adding explicit input validation or error handling requirements).

User's application description:
{description}

Do not assign tasks to specific agents. The agents will claim work themselves.
Return the output as a valid JSON array of task objects.
"""

    def _call_gemini_with_retry(self, prompt: str, max_retries: int = 1) -> List[Dict[str, Any]]:
        """
        Calls Gemini to generate the task list, expecting a JSON array.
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
                
                tasks = json.loads(output)
                if not isinstance(tasks, list):
                    raise ValueError("Expected a JSON array of tasks")
                
                return tasks
                
            except Exception as e:
                print(f"[{self.agent_id}] Error calling Gemini or parsing response on attempt {attempt + 1}: {e}")
                if attempt == max_retries:
                    raise RuntimeError(f"[{self.agent_id}] Failed to generate project plan after {max_retries + 1} attempts.") from e
                time.sleep(2)  # brief wait before retry
        
        return []
