"""Command registry and built-in commands for MythOS shell."""

from dataclasses import dataclass, field
from typing import Any, Callable, Optional
import textwrap


@dataclass
class Command:
    """Represents a shell command."""
    name: str
    handler: Callable[..., str]
    description: str
    usage: str
    aliases: list[str] = field(default_factory=list)


@dataclass
class CommandRegistry:
    """Registry of available shell commands."""
    _commands: dict[str, Command] = field(default_factory=dict)
    _aliases: dict[str, str] = field(default_factory=dict)
    
    def register(
        self,
        name: str,
        handler: Callable[..., str],
        description: str,
        usage: str,
        aliases: Optional[list[str]] = None
    ) -> None:
        """
        Register a new command.
        
        Args:
            name: Command name
            handler: Function that executes the command
            description: Brief description
            usage: Usage string
            aliases: Optional command aliases
        """
        cmd = Command(
            name=name,
            handler=handler,
            description=description,
            usage=usage,
            aliases=aliases or []
        )
        self._commands[name] = cmd
        
        for alias in cmd.aliases:
            self._aliases[alias] = name
    
    def get(self, name: str) -> Optional[Command]:
        """Get a command by name or alias.
        
        Args:
            name: Command name or alias to look up.
            
        Returns:
            The Command if found, None otherwise.
        """
        if name in self._commands:
            return self._commands[name]
        if name in self._aliases:
            return self._commands[self._aliases[name]]
        return None
    
    def list_commands(self) -> list[Command]:
        """Get all registered commands.
        
        Returns:
            List of all registered Command objects.
        """
        return list(self._commands.values())
    
    def get_help(self, command_name: Optional[str] = None) -> str:
        """
        Get help text.
        
        Args:
            command_name: Specific command to get help for
            
        Returns:
            Help text string
        """
        if command_name:
            cmd = self.get(command_name)
            if cmd:
                aliases = f" (aliases: {', '.join(cmd.aliases)})" if cmd.aliases else ""
                return f"{cmd.name}{aliases}\n  {cmd.description}\n  Usage: {cmd.usage}"
            return f"Unknown command: {command_name}"
        
        lines = ["Available commands:", ""]
        for cmd in sorted(self._commands.values(), key=lambda c: c.name):
            lines.append(f"  {cmd.name:15} - {cmd.description}")
        lines.append("")
        lines.append("Type 'help <command>' for detailed usage.")
        return "\n".join(lines)


def create_builtin_commands(shell: Any) -> CommandRegistry:
    """
    Create and register built-in commands.
    
    Args:
        shell: The MythOSShell instance
        
    Returns:
        CommandRegistry with built-in commands
    """
    registry = CommandRegistry()
    
    def cmd_help(args: list[str]) -> str:
        """Display help information for commands.
        
        Args:
            args: Optional list containing a command name to get help for.
            
        Returns:
            Help text for the specified command or all commands.
        """
        if args:
            return registry.get_help(args[0])
        return registry.get_help()
    
    registry.register(
        "help",
        cmd_help,
        "Show help information",
        "help [command]",
        ["?"]
    )
    
    def cmd_status(args: list[str]) -> str:
        """Display system status including hardware and kernel health.
        
        Args:
            args: Unused command arguments.
            
        Returns:
            Formatted system status report.
        """
        health = shell.syscalls.get_health()
        if health.result.value != 0:
            return f"Error: {health.error_message}"
        
        h = health.value
        lines = [
            "=== MythOS System Status ===",
            f"Uptime: {h['uptime']:.2f} seconds",
            f"Syscalls executed: {h['syscalls_executed']}",
            f"Tasks spawned/completed: {h['tasks_spawned']}/{h['tasks_completed']}",
            f"Reality failures detected: {h['reality_failures_detected']}",
            "",
            f"Hardware Status: {h['hardware']['overall_status'].upper()}",
            f"  CPU: {h['hardware']['cpu']['status']} "
            f"({h['hardware']['cpu']['instructions_executed']} instructions, "
            f"{h['hardware']['cpu']['instructions_failed']} failed)",
            f"  Memory: {h['hardware']['memory']['status']} "
            f"({h['hardware']['memory']['used_cells']}/{h['hardware']['memory']['total_size']} used, "
            f"{h['hardware']['memory']['corruptions']} corruptions)",
            f"  Clock: {h['hardware']['clock']['status']} "
            f"({h['hardware']['clock']['anomalies']} anomalies, "
            f"drift: {h['hardware']['clock']['accumulated_drift']:.3f}s)",
            "",
            f"Scheduler: {h['scheduler']['total_processes']} processes, "
            f"{h['scheduler']['context_switches']} context switches",
            f"Fault Handler: {h['fault_handler']['faults_detected']} faults, "
            f"{h['fault_handler']['faults_recovered']} recovered"
        ]
        return "\n".join(lines)
    
    registry.register(
        "status",
        cmd_status,
        "Show system status",
        "status",
        ["stat", "health"]
    )
    
    def cmd_ps(args: list[str]) -> str:
        """List all running processes.
        
        Args:
            args: Unused command arguments.
            
        Returns:
            Formatted table of processes with PID, name, state, priority, and CPU time.
        """
        result = shell.syscalls.list_processes()
        if result.result.value != 0:
            return f"Error: {result.error_message}"
        
        processes = result.value
        if not processes:
            return "No processes running."
        
        lines = ["PID       NAME                 STATE        PRI  CPU_TIME"]
        lines.append("-" * 60)
        for p in processes:
            lines.append(
                f"{p['pid']:9} {p['name'][:20]:20} {p['state']:12} "
                f"{p['priority']:3}  {p['cpu_time']:.4f}s"
            )
        return "\n".join(lines)
    
    registry.register(
        "ps",
        cmd_ps,
        "List processes",
        "ps",
        ["processes", "tasks"]
    )
    
    def cmd_spawn(args: list[str]) -> str:
        """Spawn a new task process.
        
        Args:
            args: List containing task name and optional priority (default 5).
            
        Returns:
            Success message with PID or error message.
        """
        if not args:
            return "Usage: spawn <task_name> [priority]"
        
        name = args[0]
        priority = int(args[1]) if len(args) > 1 else 5
        
        def demo_task(n: str) -> str:
            return f"Task {n} completed"
        
        result = shell.syscalls.spawn(name, demo_task, name, priority=priority)
        if result.result.value != 0:
            return f"Error: {result.error_message}"
        
        process = result.value
        return f"Spawned task '{name}' with PID {process.pid}"
    
    registry.register(
        "spawn",
        cmd_spawn,
        "Spawn a new task",
        "spawn <name> [priority]"
    )
    
    def cmd_run(args: list[str]) -> str:
        """Run a safe Python expression in a sandboxed environment.
        
        Args:
            args: List of strings forming the expression to evaluate.
            
        Returns:
            The result of the expression or an error message.
        """
        if not args:
            return "Usage: run <expression>"
        
        expr = " ".join(args)
        
        def eval_task(e: str) -> Any:
            allowed = {"__builtins__": {}}
            safe_builtins = {
                "abs": abs, "len": len, "max": max, "min": min,
                "sum": sum, "range": range, "str": str, "int": int,
                "float": float, "list": list, "tuple": tuple,
                "True": True, "False": False, "None": None
            }
            allowed["__builtins__"] = safe_builtins
            return eval(e, allowed)
        
        spawn_result = shell.syscalls.spawn(f"eval:{expr[:20]}", eval_task, expr)
        if spawn_result.result.value != 0:
            return f"Error spawning: {spawn_result.error_message}"
        
        process = spawn_result.value
        exec_result = shell.syscalls.exec(process)
        
        if exec_result.result.value != 0:
            return f"Execution fault: {exec_result.error_message}"
        
        return f"Result: {exec_result.value}"
    
    registry.register(
        "run",
        cmd_run,
        "Run a safe expression",
        "run <expression>",
        ["eval", "exec"]
    )
    
    def cmd_mem(args: list[str]) -> str:
        """Perform memory operations (read, write, alloc, free).
        
        Args:
            args: Subcommand and arguments. Empty shows memory status.
            
        Returns:
            Memory status or operation result.
        """
        if not args:
            health = shell.syscalls.get_health()
            mem = health.value["hardware"]["memory"]
            return (
                f"Memory Status: {mem['status']}\n"
                f"Total: {mem['total_size']} cells\n"
                f"Used: {mem['used_cells']} cells\n"
                f"Free: {mem['free_cells']} cells\n"
                f"Corruptions: {mem['corruptions']}\n"
                f"Corruption rate: {mem['corruption_rate_actual']:.4f}"
            )
        
        subcmd = args[0]
        
        if subcmd == "read":
            if len(args) < 2:
                return "Usage: mem read <address>"
            addr = int(args[1])
            result = shell.syscalls.mem_read(addr)
            if result.result.value != 0:
                return f"Error: {result.error_message}"
            return f"[{addr}] = {result.value}"
        
        elif subcmd == "write":
            if len(args) < 3:
                return "Usage: mem write <address> <value>"
            addr = int(args[1])
            value = " ".join(args[2:])
            try:
                value = eval(value)
            except Exception:
                pass
            result = shell.syscalls.mem_write(addr, value)
            if result.result.value != 0:
                return f"Error: {result.error_message}"
            return f"Written to [{addr}]"
        
        elif subcmd == "alloc":
            if len(args) < 2:
                return "Usage: mem alloc <size>"
            size = int(args[1])
            result = shell.syscalls.mem_alloc(size)
            if result.result.value != 0:
                return f"Error: {result.error_message}"
            return f"Allocated {size} cells at address {result.value}"
        
        elif subcmd == "free":
            if len(args) < 2:
                return "Usage: mem free <address> [size]"
            addr = int(args[1])
            size = int(args[2]) if len(args) > 2 else 1
            result = shell.syscalls.mem_free(addr, size)
            if result.result.value != 0:
                return f"Error: {result.error_message}"
            return f"Freed {size} cells at address {addr}"
        
        return "Usage: mem [read|write|alloc|free] ..."
    
    registry.register(
        "mem",
        cmd_mem,
        "Memory operations",
        "mem [read|write|alloc|free] ...",
        ["memory"]
    )
    
    def cmd_sleep(args: list[str]) -> str:
        """Sleep for a specified duration and report clock drift.
        
        Args:
            args: List containing the number of seconds to sleep.
            
        Returns:
            Report showing requested time, actual time, and drift.
        """
        if not args:
            return "Usage: sleep <seconds>"
        
        seconds = float(args[0])
        result = shell.syscalls.sleep(seconds)
        actual = result.value
        
        drift = actual - seconds
        drift_pct = (drift / seconds * 100) if seconds > 0 else 0
        
        return (
            f"Requested: {seconds:.3f}s\n"
            f"Actual:    {actual:.3f}s\n"
            f"Drift:     {drift:+.3f}s ({drift_pct:+.1f}%)"
        )
    
    registry.register(
        "sleep",
        cmd_sleep,
        "Sleep for a duration",
        "sleep <seconds>",
        ["wait"]
    )
    
    def cmd_time(args: list[str]) -> str:
        """Get the current system time.
        
        Args:
            args: Unused command arguments.
            
        Returns:
            Current system time in seconds.
        """
        result = shell.syscalls.get_time()
        return f"System time: {result.value:.6f}"
    
    registry.register(
        "time",
        cmd_time,
        "Get current system time",
        "time",
        ["clock"]
    )
    
    def cmd_logs(args: list[str]) -> str:
        """View kernel logs with optional filtering.
        
        Args:
            args: Optional flags: -l level, -c component, -n limit.
            
        Returns:
            Formatted log entries or error message.
        """
        level = None
        component = None
        limit = 20
        
        i = 0
        while i < len(args):
            if args[i] == "-l" and i + 1 < len(args):
                level = args[i + 1].upper()
                i += 2
            elif args[i] == "-c" and i + 1 < len(args):
                component = args[i + 1]
                i += 2
            elif args[i] == "-n" and i + 1 < len(args):
                limit = int(args[i + 1])
                i += 2
            else:
                i += 1
        
        result = shell.syscalls.get_logs(level, component, limit)
        if result.result.value != 0:
            return f"Error: {result.error_message}"
        
        logs = result.value
        if not logs:
            return "No logs found."
        
        lines = []
        for log in logs:
            ts = log["timestamp"].split("T")[1][:12]
            lines.append(f"[{ts}] {log['level']:5} {log['component']:10} {log['message']}")
        
        return "\n".join(lines)
    
    registry.register(
        "logs",
        cmd_logs,
        "View kernel logs",
        "logs [-l level] [-c component] [-n limit]",
        ["log", "dmesg"]
    )
    
    def cmd_reality(args: list[str]) -> str:
        """View reality failure logs from unreliable hardware.
        
        Args:
            args: Optional list containing the number of entries to show (default 20).
            
        Returns:
            Formatted reality failure report or status message.
        """
        limit = int(args[0]) if args else 20
        result = shell.syscalls.get_reality_failures(limit)
        
        if result.result.value != 0:
            return f"Error: {result.error_message}"
        
        logs = result.value
        if not logs:
            return "No reality failures detected. Reality appears stable... for now."
        
        lines = ["=== SUSPECTED REALITY FAILURES ===", ""]
        for log in logs:
            ts = log["timestamp"].split("T")[1][:12]
            lines.append(f"[{ts}] {log['component']:10} {log['message']}")
            if log["details"]:
                for k, v in log["details"].items():
                    lines.append(f"           {k}: {v}")
        
        return "\n".join(lines)
    
    registry.register(
        "reality",
        cmd_reality,
        "View reality failure logs",
        "reality [limit]",
        ["lies", "failures"]
    )
    
    def cmd_kill(args: list[str]) -> str:
        """Terminate a process by PID.
        
        Args:
            args: List containing the process ID to terminate.
            
        Returns:
            Confirmation message or error.
        """
        if not args:
            return "Usage: kill <pid>"
        
        pid = args[0]
        result = shell.syscalls.kill(pid)
        
        if result.result.value != 0:
            return f"Error: {result.error_message}"
        
        return f"Process {pid} terminated."
    
    registry.register(
        "kill",
        cmd_kill,
        "Terminate a process",
        "kill <pid>",
        ["terminate"]
    )
    
    def cmd_clear(args: list[str]) -> str:
        """Clear the terminal screen.
        
        Args:
            args: Unused command arguments.
            
        Returns:
            ANSI escape sequence to clear screen.
        """
        return "\033[2J\033[H"
    
    registry.register(
        "clear",
        cmd_clear,
        "Clear the screen",
        "clear",
        ["cls"]
    )
    
    def cmd_exit(args: list[str]) -> str:
        """Exit the MythOS shell.
        
        Args:
            args: Unused command arguments.
            
        Returns:
            Farewell message.
        """
        shell.running = False
        return "Goodbye. May your reality remain uncorrupted."
    
    registry.register(
        "exit",
        cmd_exit,
        "Exit the shell",
        "exit",
        ["quit", "q"]
    )
    
    def cmd_about(args: list[str]) -> str:
        """Display information about MythOS.
        
        Args:
            args: Unused command arguments.
            
        Returns:
            ASCII art banner with MythOS description.
        """
        return textwrap.dedent("""
        ╔═══════════════════════════════════════════════════════════╗
        ║                         MythOS                            ║
        ║       An Operating System for Unreliable Hardware         ║
        ╠═══════════════════════════════════════════════════════════╣
        ║                                                           ║
        ║  MythOS runs on imaginary hardware with adversarial       ║
        ║  properties where reality itself is unreliable:           ║
        ║                                                           ║
        ║  • CPU instructions fail silently 5% of the time          ║
        ║  • Memory occasionally corrupts bits during access        ║
        ║  • The system clock drifts unpredictably                  ║
        ║                                                           ║
        ║  The kernel detects these "reality failures" and          ║
        ║  attempts recovery through fault-tolerant execution.      ║
        ║                                                           ║
        ║  Use 'reality' command to observe the hardware lies.      ║
        ╚═══════════════════════════════════════════════════════════╝
        """).strip()
    
    registry.register(
        "about",
        cmd_about,
        "About MythOS",
        "about",
        ["version", "info"]
    )
    
    return registry
