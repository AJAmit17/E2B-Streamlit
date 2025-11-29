"""
Configuration module for Code Execution Chat
"""

import os
from dataclasses import dataclass
from typing import Optional


@dataclass
class AppConfig:
    """Application configuration"""
    page_title: str = "Code Execution Chat"
    page_icon: str = "💻"
    layout: str = "wide"
    
    # Model settings
    default_model: str = "gpt-4o"
    available_models: tuple = ("gpt-4o", "gpt-4o-mini", "gpt-4-turbo", "gpt-3.5-turbo")
    default_temperature: float = 0.7
    
    # Supported languages
    supported_languages: tuple = ("python", "nodejs", "javascript")


@dataclass
class APIKeys:
    """API Keys configuration"""
    openai_api_key: Optional[str] = None
    e2b_api_key: Optional[str] = None
    
    @classmethod
    def from_env(cls) -> "APIKeys":
        """Load API keys from environment variables"""
        return cls(
            openai_api_key=os.getenv("OPENAI_API_KEY"),
            e2b_api_key=os.getenv("E2B_API_KEY")
        )
    
    @property
    def is_configured(self) -> bool:
        """Check if all required API keys are configured"""
        return bool(self.openai_api_key and self.e2b_api_key)


# System prompt for the AI assistant
SYSTEM_PROMPT = """You are a helpful coding assistant that can execute Python and Node.js code in a secure sandbox environment.
When asked to create or run code, use the execute_code function to run the code.
Always include necessary dependencies in the dependencies array.
For Python, use 'python' as the language. For Node.js/JavaScript, use 'nodejs' or 'javascript'.
Provide clear explanations of what the code does.

IMPORTANT for matplotlib/plotting:
- Always call plt.show() at the end to display plots
- The sandbox will automatically capture and return the plot image
- Use print() statements to show any text output you want the user to see

IMPORTANT for JavaScript/Node.js:
- The sandbox supports ES modules (import syntax) and top-level await
- Use console.log() to output meaningful results to the user
- For Express servers: DON'T call app.listen() as it blocks forever. Instead:
  1. Show the Express app setup code
  2. Make a test request using axios to demonstrate the endpoints work
  3. Log the response data to show the API is working
- For APIs/servers, demonstrate the functionality by making test requests
- Always end with a clear console.log() showing the result

Example Express pattern:
```javascript
import express from 'express';
import axios from 'axios';

const app = express();
app.use(express.json());

// Define routes
app.get('/api/hello', (req, res) => {
  res.json({ message: 'Hello World!' });
});

// Start server on a port
const server = app.listen(3000);

// Test the endpoint
const response = await axios.get('http://localhost:3000/api/hello');
console.log('Server is running! Test response:', response.data);

// Clean up
server.close();
```"""


# OpenAI Tool definitions for function calling
TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "execute_code",
            "description": "Execute code in an E2B sandbox environment. Supports Python and Node.js. Can install dependencies and run applications.",
            "parameters": {
                "type": "object",
                "properties": {
                    "language": {
                        "type": "string",
                        "enum": ["python", "nodejs", "javascript"],
                        "description": "Programming language to use"
                    },
                    "code": {
                        "type": "string",
                        "description": "The code to execute in the sandbox"
                    },
                    "dependencies": {
                        "type": "array",
                        "items": {"type": "string"},
                        "description": "List of packages to install (e.g., ['requests', 'pandas'] for Python or ['express', 'axios'] for Node.js)"
                    },
                    "setup_commands": {
                        "type": "array",
                        "items": {"type": "string"},
                        "description": "Additional setup commands to run before executing code"
                    },
                    "file_path": {
                        "type": "string",
                        "description": "Optional file path to save the code (e.g., 'app.py' or 'server.js')"
                    }
                },
                "required": ["language", "code"]
            }
        }
    }
]


# Custom CSS for the chat interface
CUSTOM_CSS = """
<style>
    .main {
        background-color: #0e1117;
    }
    .stTextInput > div > div > input {
        background-color: #1e2127;
        color: white;
    }
    .chat-message {
        padding: 1rem;
        border-radius: 0.5rem;
        margin-bottom: 1rem;
        display: flex;
        flex-direction: column;
    }
    .user-message {
        background-color: #2b313e;
        color: white;
    }
    .assistant-message {
        background-color: #1e2127;
        color: white;
    }
    .code-block {
        background-color: #0d1117;
        padding: 1rem;
        border-radius: 0.5rem;
        border: 1px solid #30363d;
        margin: 0.5rem 0;
        overflow-x: auto;
    }
    .execution-output {
        background-color: #161b22;
        padding: 1rem;
        border-radius: 0.5rem;
        border-left: 3px solid #58a6ff;
        margin: 0.5rem 0;
    }
    .success {
        border-left-color: #3fb950;
    }
    .error {
        border-left-color: #f85149;
    }
    .dependency-info {
        background-color: #1f2937;
        padding: 0.75rem;
        border-radius: 0.375rem;
        margin: 0.5rem 0;
        border-left: 3px solid #fbbf24;
    }
</style>
"""
