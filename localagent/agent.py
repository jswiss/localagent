"""
Local Coding Agent using Gemma2 2B model via Ollama
Based on Martin Fowler's guide but adapted for local models
"""

import subprocess
import json
from pathlib import Path
from typing import List, Optional, Dict, Any
from dataclasses import dataclass
import ollama
from rich.console import Console
from rich.panel import Panel
from gitignore_parser import parse_gitignore


@dataclass
class FileOperation:
    """Represents a file operation to be performed"""
    action: str  # 'create', 'modify', 'delete'
    path: str
    content: Optional[str] = None
    explanation: Optional[str] = None


@dataclass
class CodeAnalysis:
    """Results of code analysis"""
    language: str
    issues: List[str]
    suggestions: List[str]
    complexity_score: Optional[int] = None


class LocalCodingAgent:
    """A coding agent that uses local Gemma2 model via Ollama"""
    
    def __init__(self, 
                 model_name: str = "gemma2:2b",
                 working_directory: str = ".",
                 max_file_size: int = 100000,  # 100KB max file size
                 console: Optional[Console] = None):
        self.model_name = model_name
        self.working_directory = Path(working_directory).resolve()
        self.max_file_size = max_file_size
        self.console = console or Console()
        self.client = ollama.Client()
        
        # Load gitignore patterns
        self.gitignore_spec = self._load_gitignore()
        
    def _load_gitignore(self) -> Optional[callable]:
        """Load .gitignore patterns for filtering files"""
        gitignore_path = self.working_directory / ".gitignore"
        if gitignore_path.exists():
            try:
                return parse_gitignore(str(gitignore_path))
            except Exception as e:
                self.console.print(f"[yellow]Warning: Could not parse .gitignore: {e}[/yellow]")
        return None
    
    def _should_include_file(self, file_path: Path) -> bool:
        """Check if file should be included based on gitignore and size"""
        # Check gitignore
        if self.gitignore_spec and self.gitignore_spec(str(file_path)):
            return False
        
        # Check file size
        try:
            if file_path.stat().st_size > self.max_file_size:
                return False
        except (OSError, FileNotFoundError):
            return False
        
        # Check if it's a text file
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                f.read(1024)  # Try to read first 1KB
            return True
        except (UnicodeDecodeError, IsADirectoryError, PermissionError):
            return False
    
    def get_project_context(self, include_patterns: List[str] = None) -> str:
        """Get context about the current project"""
        include_patterns = include_patterns or ["*.py", "*.js", "*.ts", "*.java", "*.cpp", "*.c", "*.h", "*.go", "*.md", "*.toml", "*.json", "*.yaml", "*.yml"]
        
        context = f"Project Directory: {self.working_directory}\n\n"
        
        # Get file tree
        context += "File Structure:\n"
        context += self._get_file_tree()
        context += "\n\n"
        
        # Get content of key files
        context += "Key Files Content:\n"
        for pattern in include_patterns:
            for file_path in self.working_directory.rglob(pattern):
                if self._should_include_file(file_path):
                    rel_path = file_path.relative_to(self.working_directory)
                    context += f"\n--- {rel_path} ---\n"
                    try:
                        with open(file_path, 'r', encoding='utf-8') as f:
                            content = f.read()
                            if len(content) < 1000:  # Only include smaller files in context
                                context += content
                            else:
                                context += content[:500] + "\n... (truncated) ..."
                    except Exception as e:
                        context += f"Error reading file: {e}"
                    context += "\n"
        
        return context
    
    def _get_file_tree(self, max_depth: int = 3) -> str:
        """Generate a simple file tree representation"""
        tree_lines = []
        
        def add_directory(path: Path, prefix: str = "", depth: int = 0):
            if depth > max_depth:
                return
            
            try:
                items = sorted(path.iterdir(), key=lambda x: (x.is_file(), x.name.lower()))
                for i, item in enumerate(items):
                    if item.name.startswith('.') and item.name not in ['.gitignore', '.env.example']:
                        continue
                    
                    is_last = i == len(items) - 1
                    current_prefix = "└── " if is_last else "├── "
                    tree_lines.append(f"{prefix}{current_prefix}{item.name}")
                    
                    if item.is_dir() and not (self.gitignore_spec and self.gitignore_spec(str(item))):
                        next_prefix = prefix + ("    " if is_last else "│   ")
                        add_directory(item, next_prefix, depth + 1)
            except PermissionError:
                pass
        
        tree_lines.append(self.working_directory.name)
        add_directory(self.working_directory)
        return "\n".join(tree_lines)
    
    def _call_model(self, prompt: str, system_prompt: str = None) -> str:
        """Make a call to the local Gemma2 model"""
        messages = []
        
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        
        messages.append({"role": "user", "content": prompt})
        
        try:
            response = self.client.chat(
                model=self.model_name,
                messages=messages,
                options={
                    "temperature": 0.7,
                    "top_p": 0.9,
                    "num_ctx": 4096
                }
            )
            return response['message']['content']
        except Exception as e:
            raise Exception(f"Failed to call model: {e}")
    
    def analyze_code(self, file_path: str = None, code_snippet: str = None) -> CodeAnalysis:
        """Analyze code for issues and suggestions"""
        if file_path:
            path = Path(file_path)
            if not path.exists():
                raise FileNotFoundError(f"File not found: {file_path}")
            
            with open(path, 'r', encoding='utf-8') as f:
                code = f.read()
            language = path.suffix[1:] if path.suffix else "text"
        else:
            code = code_snippet
            language = "unknown"
        
        system_prompt = """You are a code analysis expert. Analyze the provided code and return a JSON response with:
- language: detected programming language
- issues: list of potential issues or bugs
- suggestions: list of improvement suggestions
- complexity_score: integer from 1-10 (1=simple, 10=very complex)

Focus on code quality, security, performance, and maintainability."""
        
        prompt = f"Analyze this code:\n\n```{language}\n{code}\n```\n\nReturn analysis as JSON."
        
        response = self._call_model(prompt, system_prompt)
        
        try:
            # Extract JSON from response
            start = response.find('{')
            end = response.rfind('}') + 1
            if start != -1 and end != -1:
                json_str = response[start:end]
                analysis_data = json.loads(json_str)
                return CodeAnalysis(**analysis_data)
        except (json.JSONDecodeError, KeyError):
            pass
        
        # Fallback parsing
        return CodeAnalysis(
            language=language,
            issues=["Could not parse analysis response"],
            suggestions=["Manual review recommended"],
            complexity_score=5
        )
    
    def generate_code(self, task_description: str, 
                     context: str = None, 
                     file_type: str = "python") -> str:
        """Generate code based on task description"""
        system_prompt = f"""You are an expert {file_type} developer. Generate clean, well-documented, and efficient code.
Follow best practices for the language and include appropriate comments.
Only return the code, no explanations unless requested."""
        
        prompt = f"Task: {task_description}\n\n"
        
        if context:
            prompt += f"Context:\n{context}\n\n"
        
        prompt += f"Generate {file_type} code for this task."
        
        return self._call_model(prompt, system_prompt)
    
    def suggest_improvements(self, task_description: str) -> List[FileOperation]:
        """Suggest file operations based on task description"""
        project_context = self.get_project_context()
        
        system_prompt = """You are a helpful coding assistant. Based on the project context and task description,
suggest specific file operations needed. Return a JSON list of operations with:
- action: "create", "modify", or "delete" 
- path: file path relative to project root
- content: new/modified file content (for create/modify actions)
- explanation: brief explanation of why this change is needed

Be specific and practical. Only suggest necessary changes."""
        
        prompt = f"""Project Context:
{project_context}

Task: {task_description}

Suggest the file operations needed to complete this task. Return as JSON array."""
        
        response = self._call_model(prompt, system_prompt)
        
        try:
            # Extract JSON from response
            start = response.find('[')
            end = response.rfind(']') + 1
            if start != -1 and end != -1:
                json_str = response[start:end]
                operations_data = json.loads(json_str)
                return [FileOperation(**op) for op in operations_data]
        except (json.JSONDecodeError, KeyError):
            pass
        
        return []
    
    def execute_file_operations(self, operations: List[FileOperation], 
                              confirm: bool = True) -> Dict[str, Any]:
        """Execute a list of file operations"""
        results = {"success": [], "errors": []}
        
        for op in operations:
            try:
                if confirm:
                    self.console.print(Panel(
                        f"Action: {op.action}\nPath: {op.path}\nExplanation: {op.explanation}",
                        title="Proposed Operation"
                    ))
                    
                    if input("Execute this operation? (y/N): ").lower() != 'y':
                        self.console.print("[yellow]Skipped[/yellow]")
                        continue
                
                file_path = self.working_directory / op.path
                
                if op.action == "create":
                    file_path.parent.mkdir(parents=True, exist_ok=True)
                    with open(file_path, 'w', encoding='utf-8') as f:
                        f.write(op.content or "")
                    results["success"].append(f"Created {op.path}")
                    
                elif op.action == "modify":
                    if not file_path.exists():
                        results["errors"].append(f"Cannot modify non-existent file: {op.path}")
                        continue
                    
                    with open(file_path, 'w', encoding='utf-8') as f:
                        f.write(op.content or "")
                    results["success"].append(f"Modified {op.path}")
                    
                elif op.action == "delete":
                    if file_path.exists():
                        file_path.unlink()
                        results["success"].append(f"Deleted {op.path}")
                    else:
                        results["errors"].append(f"Cannot delete non-existent file: {op.path}")
                
            except Exception as e:
                results["errors"].append(f"Error with {op.path}: {str(e)}")
        
        return results
    
    def run_tests(self, test_command: str = None) -> subprocess.CompletedProcess:
        """Run tests in the project"""
        if not test_command:
            # Try to detect test framework
            if (self.working_directory / "pytest.ini").exists() or \
               (self.working_directory / "pyproject.toml").exists():
                test_command = "python -m pytest"
            elif (self.working_directory / "package.json").exists():
                test_command = "npm test"
            else:
                test_command = "python -m unittest discover"
        
        return subprocess.run(
            test_command.split(),
            cwd=self.working_directory,
            capture_output=True,
            text=True
        )
    
    def chat(self, message: str) -> str:
        """Have a conversation with the agent about code"""
        project_context = self.get_project_context()
        
        # Truncate context if too large for the model
        max_context_length = 8000  # Limit context to 8K chars
        if len(project_context) > max_context_length:
            project_context = project_context[:max_context_length] + "\n... (context truncated)"
        
        system_prompt = f"""You are a helpful coding assistant working on this project:

{project_context}

Help the user with coding questions, debugging, and development tasks.
Provide specific, actionable advice based on the project context."""
        
        return self._call_model(message, system_prompt)

