"""
E2B Sandbox Executor Module
Handles code execution in isolated sandbox environments
"""

import os
import logging
from typing import Dict, List, Optional, Any
from datetime import datetime
from dataclasses import dataclass, field
from e2b_code_interpreter import Sandbox

logger = logging.getLogger(__name__)


@dataclass
class ExecutionResult:
    """Result of code execution"""
    success: bool = True
    output: str = ""
    error: Optional[str] = None
    dependencies_installed: List[str] = field(default_factory=list)
    setup_logs: List[str] = field(default_factory=list)
    execution_logs: List[str] = field(default_factory=list)
    images: List[str] = field(default_factory=list)  # Base64 encoded images
    svgs: List[str] = field(default_factory=list)
    html_outputs: List[str] = field(default_factory=list)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for JSON serialization"""
        return {
            "success": self.success,
            "output": self.output,
            "error": self.error,
            "dependencies_installed": self.dependencies_installed,
            "setup_logs": self.setup_logs,
            "execution_logs": self.execution_logs,
            "images": self.images,
            "svgs": self.svgs,
            "html_outputs": self.html_outputs,
        }


class SandboxExecutor:
    """Manages code execution in E2B sandboxes"""
    
    def __init__(self, api_key: str):
        """
        Initialize the sandbox executor
        
        Args:
            api_key: E2B API key for authentication
        """
        self.api_key = api_key
        self.active_sandboxes: List[str] = []
    
    def execute(
        self,
        language: str,
        code: str,
        dependencies: Optional[List[str]] = None,
        setup_commands: Optional[List[str]] = None,
        file_path: Optional[str] = None
    ) -> ExecutionResult:
        """
        Execute code in E2B sandbox
        
        Args:
            language: Programming language ('python', 'nodejs', 'javascript')
            code: Code to execute
            dependencies: List of packages to install
            setup_commands: Additional setup commands
            file_path: Optional file path for the code
            
        Returns:
            ExecutionResult with execution details
        """
        result = ExecutionResult()
        sbx = None
        
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        logger.info(f"[{timestamp}] Starting {language} code execution")
        
        try:
            # Set API key in environment
            os.environ["E2B_API_KEY"] = self.api_key
            
            # Create sandbox
            logger.info("Creating E2B sandbox...")
            sbx = Sandbox.create()
            sandbox_id = sbx.sandbox_id
            self.active_sandboxes.append(sandbox_id)
            logger.info(f"Sandbox created: {sandbox_id}")
            
            # Install dependencies
            if dependencies:
                self._install_dependencies(sbx, language, dependencies, result)
            
            # Run setup commands
            if setup_commands:
                self._run_setup_commands(sbx, setup_commands, result)
            
            # Execute code based on language
            if language == "python":
                self._execute_python(sbx, code, result)
            elif language in ["nodejs", "javascript"]:
                self._execute_javascript(sbx, code, result)
            else:
                result.success = False
                result.error = f"Unsupported language: {language}"
            
            return result
            
        except Exception as e:
            error_msg = f"Sandbox execution error: {str(e)}"
            logger.error(error_msg, exc_info=True)
            result.success = False
            result.error = error_msg
            return result
            
        finally:
            if sbx is not None:
                self._cleanup_sandbox(sbx)
    
    def _install_dependencies(
        self,
        sbx: Sandbox,
        language: str,
        dependencies: List[str],
        result: ExecutionResult
    ) -> None:
        """Install dependencies in the sandbox"""
        logger.info(f"Installing {len(dependencies)} dependencies")
        
        if language == "python":
            install_cmd = f"pip install {' '.join(dependencies)}"
            logger.info(f"Running: {install_cmd}")
            install_result = sbx.commands.run(install_cmd)
            result.setup_logs.append(f"$ {install_cmd}\n{install_result.stdout}")
            result.dependencies_installed.extend(dependencies)
            
        elif language in ["nodejs", "javascript"]:
            sbx.commands.run("npm init -y")
            install_cmd = f"npm install {' '.join(dependencies)}"
            logger.info(f"Running: {install_cmd}")
            install_result = sbx.commands.run(install_cmd)
            result.setup_logs.append(f"$ {install_cmd}\n{install_result.stdout}")
            result.dependencies_installed.extend(dependencies)
    
    def _run_setup_commands(
        self,
        sbx: Sandbox,
        commands: List[str],
        result: ExecutionResult
    ) -> None:
        """Run setup commands in the sandbox"""
        for cmd in commands:
            logger.info(f"Running setup command: {cmd}")
            sbx.commands.run(cmd)
            result.setup_logs.append(f"$ {cmd}")
    
    def _execute_python(
        self,
        sbx: Sandbox,
        code: str,
        result: ExecutionResult
    ) -> None:
        """Execute Python code"""
        logger.info("Executing Python code...")
        execution = sbx.run_code(code)
        
        output_parts = []
        
        # Get text output
        if execution.text:
            output_parts.append(execution.text)
            logger.info(f"Text output: {execution.text[:200]}...")
        
        # Get stdout logs
        if execution.logs and execution.logs.stdout:
            stdout_text = ''.join(execution.logs.stdout)
            if stdout_text.strip():
                output_parts.append(stdout_text)
                result.execution_logs.append(f"[stdout] {stdout_text}")
        
        # Get stderr logs
        if execution.logs and execution.logs.stderr:
            stderr_text = ''.join(execution.logs.stderr)
            if stderr_text.strip():
                result.execution_logs.append(f"[stderr] {stderr_text}")
        
        # Process results (images, charts, etc.)
        if hasattr(execution, 'results') and execution.results:
            self._process_execution_results(execution.results, output_parts, result)
        
        result.output = '\n'.join(output_parts) if output_parts else ""
        
        # Check for errors
        if execution.error:
            result.success = False
            result.error = f"{execution.error.name}: {execution.error.value}"
            if hasattr(execution.error, 'traceback') and execution.error.traceback:
                result.error += f"\n\nTraceback:\n{execution.error.traceback}"
            logger.error(f"Python execution error: {execution.error}")
        else:
            logger.info("Python code executed successfully")
    
    def _execute_javascript(
        self,
        sbx: Sandbox,
        code: str,
        result: ExecutionResult
    ) -> None:
        """Execute JavaScript/Node.js code"""
        logger.info("Executing JavaScript code...")
        execution = sbx.run_code(code, language="js")
        
        output_parts = []
        
        # Get text output
        if execution.text:
            output_parts.append(execution.text)
            logger.info(f"Text output: {execution.text[:200]}...")
        
        # Get stdout logs
        if execution.logs and execution.logs.stdout:
            stdout_text = ''.join(execution.logs.stdout)
            if stdout_text.strip():
                output_parts.append(stdout_text)
                result.execution_logs.append(f"[stdout] {stdout_text}")
        
        # Get stderr logs
        if execution.logs and execution.logs.stderr:
            stderr_text = ''.join(execution.logs.stderr)
            if stderr_text.strip():
                result.execution_logs.append(f"[stderr] {stderr_text}")
        
        # Process results
        if hasattr(execution, 'results') and execution.results:
            self._process_execution_results(execution.results, output_parts, result)
        
        result.output = '\n'.join(output_parts) if output_parts else ""
        
        # Check for errors
        if execution.error:
            result.success = False
            result.error = f"{execution.error.name}: {execution.error.value}"
            if hasattr(execution.error, 'traceback') and execution.error.traceback:
                result.error += f"\n\nTraceback:\n{execution.error.traceback}"
            logger.error(f"JavaScript execution error: {execution.error}")
        else:
            logger.info("JavaScript code executed successfully")
    
    def _process_execution_results(
        self,
        results: List,
        output_parts: List[str],
        result: ExecutionResult
    ) -> None:
        """Process execution results (images, HTML, etc.)"""
        for i, res in enumerate(results):
            formats = []
            
            # Check for PNG images
            if hasattr(res, 'png') and res.png:
                formats.append('png')
                result.images.append(res.png)
                logger.info(f"Captured PNG image from result {i}")
            
            # Check for SVG
            elif hasattr(res, 'svg') and res.svg:
                formats.append('svg')
                result.svgs.append(res.svg)
                logger.info(f"Captured SVG from result {i}")
            
            # Check for text (but not matplotlib figure repr)
            elif hasattr(res, 'text') and res.text:
                formats.append('text')
                if not res.text.startswith('<Figure'):
                    output_parts.append(res.text)
            
            # Check for HTML
            if hasattr(res, 'html') and res.html:
                formats.append('html')
                result.html_outputs.append(res.html)
                logger.info(f"Captured HTML from result {i}")
            
            logger.info(f"Result {i}: available formats={formats}")
    
    def _cleanup_sandbox(self, sbx: Sandbox) -> None:
        """Clean up sandbox after execution"""
        try:
            sandbox_id = sbx.sandbox_id
            logger.info(f"Killing sandbox: {sandbox_id}")
            sbx.kill()
            
            if sandbox_id in self.active_sandboxes:
                self.active_sandboxes.remove(sandbox_id)
                logger.info(f"Removed sandbox from tracking: {sandbox_id}")
        except Exception as e:
            logger.warning(f"Error during sandbox cleanup: {e}")
    
    def cleanup_all(self) -> None:
        """Clean up all active sandboxes"""
        logger.info(f"Cleaning up {len(self.active_sandboxes)} active sandboxes")
        # Note: E2B sandboxes auto-terminate, this just clears tracking
        self.active_sandboxes.clear()
        logger.info("All sandboxes cleaned up")


def create_executor(api_key: Optional[str] = None) -> SandboxExecutor:
    """
    Factory function to create a SandboxExecutor
    
    Args:
        api_key: E2B API key (defaults to E2B_API_KEY env var)
        
    Returns:
        SandboxExecutor instance
    """
    key = api_key or os.getenv("E2B_API_KEY")
    if not key:
        raise ValueError("E2B API key is required")
    return SandboxExecutor(key)
