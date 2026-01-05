"""MythOS Shell - Interactive CLI for MythOS."""

from dataclasses import dataclass, field
from typing import Optional
import sys
import traceback

from ..kernel import Kernel
from ..syscalls import SyscallInterface
from .commands import CommandRegistry, create_builtin_commands


@dataclass
class MythOSShell:
    """
    Interactive shell for MythOS.
    
    Provides a command-line interface to interact with the MythOS kernel,
    run programs, inspect system state, and observe hardware anomalies.
    """
    kernel: Kernel = field(default_factory=Kernel)
    prompt: str = "mythos> "
    running: bool = False
    syscalls: SyscallInterface = field(init=False)
    commands: CommandRegistry = field(init=False)
    _history: list[str] = field(default_factory=list)
    _max_history: int = 1000
    
    def __post_init__(self) -> None:
        """Initialize the shell after dataclass fields are set.
        
        Sets up the syscall interface and registers built-in commands.
        """
        self.syscalls = SyscallInterface(kernel=self.kernel)
        self.commands = create_builtin_commands(self)
    
    def print_banner(self) -> None:
        """Print the MythOS welcome banner.
        
        Displays the ASCII art logo and introductory message to stdout.
        """
        banner = """
╔═══════════════════════════════════════════════════════════════╗
║                                                               ║
║   ███╗   ███╗██╗   ██╗████████╗██╗  ██╗ ██████╗ ███████╗     ║
║   ████╗ ████║╚██╗ ██╔╝╚══██╔══╝██║  ██║██╔═══██╗██╔════╝     ║
║   ██╔████╔██║ ╚████╔╝    ██║   ███████║██║   ██║███████╗     ║
║   ██║╚██╔╝██║  ╚██╔╝     ██║   ██╔══██║██║   ██║╚════██║     ║
║   ██║ ╚═╝ ██║   ██║      ██║   ██║  ██║╚██████╔╝███████║     ║
║   ╚═╝     ╚═╝   ╚═╝      ╚═╝   ╚═╝  ╚═╝ ╚═════╝ ╚══════╝     ║
║                                                               ║
║        Reality is Unreliable. Trust Nothing.                  ║
║                                                               ║
╚═══════════════════════════════════════════════════════════════╝

Type 'help' for available commands, 'about' for system information.
"""
        print(banner)
    
    def parse_input(self, line: str) -> tuple[str, list[str]]:
        """
        Parse user input into command and arguments.
        
        Args:
            line: Input line
            
        Returns:
            Tuple of (command, arguments)
        """
        parts = line.strip().split()
        if not parts:
            return ("", [])
        return (parts[0].lower(), parts[1:])
    
    def execute_command(self, command: str, args: list[str]) -> str:
        """
        Execute a shell command.
        
        Args:
            command: Command name
            args: Command arguments
            
        Returns:
            Command output
        """
        if not command:
            return ""
        
        cmd = self.commands.get(command)
        if cmd:
            try:
                return cmd.handler(args)
            except Exception as e:
                return f"Error executing '{command}': {e}"
        
        return f"Unknown command: {command}. Type 'help' for available commands."
    
    def run_interactive(self) -> None:
        """Run the shell in interactive mode.
        
        Starts the main REPL loop, reading commands from stdin and
        executing them until the user exits. Handles keyboard interrupts
        and EOF gracefully. Shuts down the kernel on exit.
        """
        self.running = True
        self.print_banner()
        
        while self.running:
            try:
                line = input(self.prompt)
                
                if line.strip():
                    self._history.append(line)
                    if len(self._history) > self._max_history:
                        self._history = self._history[-self._max_history:]
                
                command, args = self.parse_input(line)
                output = self.execute_command(command, args)
                
                if output:
                    print(output)
                    
            except KeyboardInterrupt:
                print("\nUse 'exit' to quit.")
            except EOFError:
                print()
                self.running = False
            except Exception as e:
                print(f"Shell error: {e}")
                traceback.print_exc()
        
        self.kernel.shutdown()
    
    def run_command(self, command_line: str) -> str:
        """
        Run a single command and return output.
        
        Args:
            command_line: Command line to execute
            
        Returns:
            Command output
        """
        command, args = self.parse_input(command_line)
        return self.execute_command(command, args)
    
    def run_script(self, script: str) -> list[str]:
        """
        Run a script (multiple commands).
        
        Args:
            script: Script with one command per line
            
        Returns:
            List of outputs for each command
        """
        outputs = []
        for line in script.strip().split("\n"):
            line = line.strip()
            if line and not line.startswith("#"):
                outputs.append(self.run_command(line))
        return outputs
    
    def get_history(self, limit: int = 50) -> list[str]:
        """Get command history.
        
        Args:
            limit: Maximum number of history entries to return.
            
        Returns:
            List of the most recent command strings, up to the limit.
        """
        return self._history[-limit:]
