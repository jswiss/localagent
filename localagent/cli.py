"""
CLI interface for the Local Coding Agent
"""

import click
from pathlib import Path
from rich.console import Console
from rich.panel import Panel
from rich.syntax import Syntax
from rich.table import Table
from rich.prompt import Prompt, Confirm

from .agent import LocalCodingAgent, FileOperation


console = Console()


@click.group()
@click.option('--model', '-m', default='gemma2:2b', help='Model name to use')
@click.option('--directory', '-d', default='.', help='Working directory')
@click.pass_context
def cli(ctx, model, directory):
    """Local Coding Agent CLI - A coding assistant using local Gemma2 model"""
    ctx.ensure_object(dict)
    ctx.obj['agent'] = LocalCodingAgent(
        model_name=model,
        working_directory=directory,
        console=console
    )


@cli.command()
@click.argument('message', nargs=-1, required=True)
@click.pass_context
def chat(ctx, message):
    """Chat with the coding agent about your project"""
    agent = ctx.obj['agent']
    user_message = ' '.join(message)
    
    console.print(Panel(f"[bold blue]You:[/bold blue] {user_message}"))
    
    try:
        response = agent.chat(user_message)
        console.print(Panel(f"[bold green]Agent:[/bold green] {response}"))
    except Exception as e:
        console.print(f"[red]Error: {e}[/red]")


@cli.command()
@click.argument('file_path', required=False)
@click.option('--code', '-c', help='Code snippet to analyze instead of file')
@click.pass_context
def analyze(ctx, file_path, code):
    """Analyze code for issues and suggestions"""
    agent = ctx.obj['agent']
    
    try:
        if file_path:
            analysis = agent.analyze_code(file_path=file_path)
            console.print(f"[bold]Analyzing file: {file_path}[/bold]")
        elif code:
            analysis = agent.analyze_code(code_snippet=code)
            console.print("[bold]Analyzing code snippet[/bold]")
        else:
            console.print("[red]Error: Provide either a file path or code snippet[/red]")
            return
        
        # Display results in a table
        table = Table(title="Code Analysis Results")
        table.add_column("Aspect", style="cyan")
        table.add_column("Details", style="magenta")
        
        table.add_row("Language", analysis.language)
        table.add_row("Complexity Score", str(analysis.complexity_score or "N/A"))
        
        if analysis.issues:
            issues_text = "\n".join(f"• {issue}" for issue in analysis.issues)
            table.add_row("Issues", issues_text)
        
        if analysis.suggestions:
            suggestions_text = "\n".join(f"• {suggestion}" for suggestion in analysis.suggestions)
            table.add_row("Suggestions", suggestions_text)
        
        console.print(table)
        
    except Exception as e:
        console.print(f"[red]Error: {e}[/red]")


@cli.command()
@click.argument('description', nargs=-1, required=True)
@click.option('--file-type', '-t', default='python', help='Type of code to generate')
@click.option('--output', '-o', help='Output file path')
@click.pass_context
def generate(ctx, description, file_type, output):
    """Generate code based on description"""
    agent = ctx.obj['agent']
    task = ' '.join(description)
    
    console.print(f"[bold]Generating {file_type} code for: {task}[/bold]")
    
    try:
        # Get project context for better code generation
        context = agent.get_project_context()
        code = agent.generate_code(task, context, file_type)
        
        # Display generated code
        syntax = Syntax(code, file_type, theme="monokai", line_numbers=True)
        console.print(Panel(syntax, title="Generated Code"))
        
        # Optionally save to file
        if output:
            if Confirm.ask(f"Save to {output}?"):
                Path(output).parent.mkdir(parents=True, exist_ok=True)
                with open(output, 'w') as f:
                    f.write(code)
                console.print(f"[green]Code saved to {output}[/green]")
        elif Confirm.ask("Save to file?"):
            filename = Prompt.ask("Enter filename")
            Path(filename).parent.mkdir(parents=True, exist_ok=True)
            with open(filename, 'w') as f:
                f.write(code)
            console.print(f"[green]Code saved to {filename}[/green]")
    
    except Exception as e:
        console.print(f"[red]Error: {e}[/red]")


@cli.command()
@click.argument('task', nargs=-1, required=True)
@click.option('--auto-execute', '-y', is_flag=True, help='Execute operations without confirmation')
@click.pass_context
def implement(ctx, task, auto_execute):
    """Suggest and optionally execute file operations for a task"""
    agent = ctx.obj['agent']
    task_description = ' '.join(task)
    
    console.print(f"[bold]Analyzing task: {task_description}[/bold]")
    
    try:
        operations = agent.suggest_improvements(task_description)
        
        if not operations:
            console.print("[yellow]No operations suggested[/yellow]")
            return
        
        # Display suggested operations
        table = Table(title="Suggested Operations")
        table.add_column("Action", style="cyan")
        table.add_column("Path", style="green")
        table.add_column("Explanation", style="yellow")
        
        for op in operations:
            table.add_row(op.action, op.path, op.explanation or "")
        
        console.print(table)
        
        # Execute operations
        if auto_execute or Confirm.ask("Execute these operations?"):
            results = agent.execute_file_operations(operations, confirm=not auto_execute)
            
            # Display results
            if results["success"]:
                console.print("[green]Successful operations:[/green]")
                for success in results["success"]:
                    console.print(f"  ✓ {success}")
            
            if results["errors"]:
                console.print("[red]Failed operations:[/red]")
                for error in results["errors"]:
                    console.print(f"  ✗ {error}")
    
    except Exception as e:
        console.print(f"[red]Error: {e}[/red]")


@cli.command()
@click.option('--command', '-c', help='Custom test command')
@click.pass_context
def test(ctx, command):
    """Run tests in the project"""
    agent = ctx.obj['agent']
    
    console.print("[bold]Running tests...[/bold]")
    
    try:
        result = agent.run_tests(command)
        
        if result.returncode == 0:
            console.print("[green]✓ Tests passed![/green]")
        else:
            console.print("[red]✗ Tests failed[/red]")
        
        # Display output
        if result.stdout:
            console.print(Panel(result.stdout, title="Test Output"))
        
        if result.stderr:
            console.print(Panel(result.stderr, title="Test Errors", border_style="red"))
    
    except Exception as e:
        console.print(f"[red]Error: {e}[/red]")


@cli.command()
@click.pass_context
def status(ctx):
    """Show project status and context"""
    agent = ctx.obj['agent']
    
    console.print("[bold]Project Status[/bold]")
    console.print(f"Working Directory: {agent.working_directory}")
    console.print(f"Model: {agent.model_name}")
    
    # Show file tree
    console.print("\n[bold]File Structure:[/bold]")
    tree = agent._get_file_tree()
    console.print(tree)
    
    # Check if model is available
    try:
        test_response = agent._call_model("Hello")
        console.print(f"\n[green]✓ Model {agent.model_name} is responding[/green]")
    except Exception as e:
        console.print(f"\n[red]✗ Model error: {e}[/red]")


@cli.command()
@click.pass_context
def interactive(ctx):
    """Start interactive chat mode"""
    agent = ctx.obj['agent']
    
    console.print(Panel(
        "[bold green]Local Coding Agent Interactive Mode[/bold green]\n\n"
        "Commands:\n"
        "  /analyze <file>  - Analyze a file\n"
        "  /generate <task> - Generate code\n"
        "  /status          - Show project status\n"
        "  /quit or /exit   - Exit interactive mode\n\n"
        "Just type your message to chat with the agent!",
        title="Interactive Mode"
    ))
    
    while True:
        try:
            user_input = Prompt.ask("[bold blue]You[/bold blue]", default="")
            
            if user_input.lower() in ['/quit', '/exit', 'quit', 'exit']:
                break
            elif user_input.startswith('/status'):
                ctx.invoke(status)
            elif user_input.startswith('/analyze '):
                file_path = user_input[9:].strip()
                ctx.invoke(analyze, file_path=file_path)
            elif user_input.startswith('/generate '):
                task = user_input[10:].strip()
                ctx.invoke(generate, description=[task])
            elif user_input:
                # Regular chat
                response = agent.chat(user_input)
                console.print(Panel(f"[bold green]Agent:[/bold green] {response}"))
        
        except KeyboardInterrupt:
            break
        except Exception as e:
            console.print(f"[red]Error: {e}[/red]")
    
    console.print("[yellow]Goodbye![/yellow]")


if __name__ == '__main__':
    cli()

