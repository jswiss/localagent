# Local Coding Agent

A coding assistant that runs entirely locally using the Gemma2 2B model via Ollama. This project is based on Martin Fowler's guide for building coding agents, but adapted to use local models instead of cloud services like AWS Bedrock.

## Features

- 🤖 **Local AI Model**: Uses Gemma2 2B via Ollama (no internet required after setup)
- 📁 **Project Context**: Automatically understands your project structure
- 🔍 **Code Analysis**: Analyzes code for issues, complexity, and suggestions
- ⚡ **Code Generation**: Generates code based on natural language descriptions
- 🛠️ **File Operations**: Suggests and executes file modifications
- 💬 **Interactive Chat**: Chat with the agent about your code
- 🧪 **Test Integration**: Run and analyze test results
- 🎨 **Rich CLI**: Beautiful command-line interface with syntax highlighting

## Prerequisites

- Python 3.11+
- Ollama installed on your system
- Gemma2 2B model downloaded

## Installation

1. **Install Ollama** (if not already installed):
   ```bash
   # macOS
   brew install ollama
   
   # Linux
   curl -fsSL https://ollama.com/install.sh | sh
   ```

2. **Start Ollama and download Gemma2**:
   ```bash
   ollama serve  # Run in background
   ollama pull gemma2:2b
   ```

3. **Install the Local Coding Agent**:
   ```bash
   git clone <your-repo>
   cd localagent
   uv sync  # or pip install -e .
   ```

## Usage

### Command Line Interface

The agent provides several commands:

#### Chat with the agent
```bash
localagent chat "How can I improve the performance of my Python code?"
localagent chat "What's the best way to handle errors in this project?"
```

#### Analyze code
```bash
# Analyze a specific file
localagent analyze src/main.py

# Analyze a code snippet
localagent analyze --code "def hello(): print('world')"
```

#### Generate code
```bash
# Generate Python code
localagent generate "Create a function to calculate fibonacci numbers"

# Generate and save to file
localagent generate "Create a REST API endpoint for user registration" --output api/users.py
```

#### Implement features
```bash
# Get suggestions for implementing a feature
localagent implement "Add logging to all API endpoints"

# Auto-execute suggestions (be careful!)
localagent implement "Add input validation to forms" --auto-execute
```

#### Run tests
```bash
localagent test
localagent test --command "python -m pytest -v"
```

#### Project status
```bash
localagent status
```

#### Interactive mode
```bash
localagent interactive
```

### Python API

You can also use the agent programmatically:

```python
from agent import LocalCodingAgent

# Initialize agent
agent = LocalCodingAgent(
    model_name="gemma2:2b",
    working_directory="./my-project"
)

# Analyze code
analysis = agent.analyze_code("my_file.py")
print(f"Issues: {analysis.issues}")
print(f"Suggestions: {analysis.suggestions}")

# Generate code
code = agent.generate_code(
    "Create a function to validate email addresses",
    file_type="python"
)
print(code)

# Chat about your project
response = agent.chat("How should I structure my database models?")
print(response)

# Get improvement suggestions
operations = agent.suggest_improvements("Add authentication to the API")
for op in operations:
    print(f"{op.action}: {op.path} - {op.explanation}")
```

## Configuration

### Model Selection
You can use different models by specifying the `--model` flag:
```bash
localagent --model gemma2:7b chat "Hello"
localagent --model llama3.2:1b analyze my_file.py
```

### Working Directory
Specify a different working directory:
```bash
localagent --directory /path/to/project status
```

### Environment Variables
- `OLLAMA_HOST`: Ollama server host (default: localhost:11434)
- `LOCALAGENT_MAX_FILE_SIZE`: Maximum file size to include in context (default: 100000)

## Project Structure

```
localagent/
├── agent.py          # Core agent implementation
├── cli.py            # Command-line interface
├── main.py           # Entry point
├── pyproject.toml    # Project configuration
└── README.md         # This file
```

## How It Works

1. **Project Context**: The agent scans your project directory, respecting `.gitignore` files, and builds a context of your codebase structure and key files.

2. **Local Model**: All AI processing happens locally using Ollama with the Gemma2 2B model. No data leaves your machine.

3. **Code Understanding**: The agent analyzes code for:
   - Syntax and semantic issues
   - Performance optimization opportunities
   - Security vulnerabilities
   - Code complexity and maintainability

4. **Intelligent Suggestions**: Based on your project context and requests, the agent suggests specific file operations (create, modify, delete) with explanations.

## Examples

### Analyzing a Python Project
```bash
cd my-python-project
localagent analyze app.py
localagent chat "How can I improve error handling in this Flask app?"
```

### Generating a New Feature
```bash
localagent generate "Create a user authentication system with JWT tokens" --output auth.py
localagent implement "Add middleware for request logging"
```

### Code Review Assistance
```bash
localagent analyze problematic_file.py
localagent chat "Review this function for potential security issues"
```

## Limitations

- **Model Size**: Gemma2 2B is a smaller model, so responses may be less sophisticated than larger models
- **Context Window**: Limited context size means very large projects may need to be analyzed in parts
- **Local Resources**: Performance depends on your local hardware (CPU/GPU/RAM)

## Troubleshooting

### Common Issues

1. **"Model not found" error**:
   ```bash
   ollama pull gemma2:2b
   ```

2. **Ollama connection error**:
   ```bash
   ollama serve  # Make sure Ollama is running
   ```

3. **Performance issues**:
   - Try a smaller model: `gemma2:2b` instead of `gemma2:7b`
   - Reduce `max_file_size` in agent configuration
   - Close other resource-intensive applications

4. **Import errors**:
   ```bash
   uv sync  # Reinstall dependencies
   ```

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests
5. Submit a pull request

## License

MIT License - see LICENSE file for details.

## Acknowledgments

- Based on Martin Fowler's guide: "How to build your own coding agent"
- Uses the excellent Ollama project for local model serving
- Built with Rich for beautiful CLI output
- Powered by Google's Gemma2 model

