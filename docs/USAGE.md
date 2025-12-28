# MythOS Usage Guide

This comprehensive guide covers all aspects of using MythOS, from basic usage to advanced features.

## Table of Contents

1. [Getting Started](#getting-started)
2. [Interactive Shell](#interactive-shell)
3. [Command Reference](#command-reference)
4. [System Calls API](#system-calls-api)
5. [Hardware Configuration](#hardware-configuration)
6. [Scripting](#scripting)
7. [Extending the Shell](#extending-the-shell)
8. [Troubleshooting](#troubleshooting)

---

## Getting Started

### Prerequisites

- Python 3.11 or higher
- No external dependencies required for core functionality

### Installation

```bash
# Clone the repository
git clone https://github.com/agorevski/CopilotCreations.git
cd CopilotCreations/projects/mythos-reality-check

# (Optional) Install development dependencies
pip install -r requirements.txt
```

### First Run

```bash
# Start MythOS
python run.py
```

You'll see the MythOS banner and prompt:

```
╔═══════════════════════════════════════════════════════════════╗
║   ███╗   ███╗██╗   ██╗████████╗██╗  ██╗ ██████╗ ███████╗     ║
║   ████╗ ████║╚██╗ ██╔╝╚══██╔══╝██║  ██║██╔═══██╗██╔════╝     ║
║   ...                                                         ║
╚═══════════════════════════════════════════════════════════════╝

Type 'help' for available commands, 'about' for system information.

mythos>
```

---

## Interactive Shell

### Basic Usage

The MythOS shell accepts commands and displays output:

```
mythos> help
Available commands:

  about           - About MythOS
  clear           - Clear the screen
  exit            - Exit the shell
  help            - Show help information
  kill            - Terminate a process
  logs            - View kernel logs
  mem             - Memory operations
  ps              - List processes
  reality         - View reality failure logs
  run             - Run a safe expression
  sleep           - Sleep for a duration
  spawn           - Spawn a new task
  status          - Show system status
  time            - Get current system time

Type 'help <command>' for detailed usage.
```

### Getting Help

```bash
# General help
mythos> help

# Help for specific command
mythos> help mem
mem (aliases: memory)
  Memory operations
  Usage: mem [read|write|alloc|free] ...
```

### Keyboard Controls

- **Enter** - Execute command
- **Ctrl+C** - Interrupt (shows message to use 'exit')
- **Ctrl+D** - Exit shell

---

## Command Reference

### System Commands

#### `status` (aliases: `stat`, `health`)
Display comprehensive system health report.

```
mythos> status
=== MythOS System Status ===
Uptime: 45.23 seconds
Syscalls executed: 28
Tasks spawned/completed: 5/4
Reality failures detected: 12

Hardware Status: DEGRADED
  CPU: nominal (156 instructions, 7 failed)
  Memory: nominal (245/65536 used, 8 corruptions)
  Clock: unstable (15 anomalies, drift: +2.341s)

Scheduler: 2 processes, 8 context switches
Fault Handler: 12 faults, 10 recovered
```

#### `about` (aliases: `version`, `info`)
Display information about MythOS.

```
mythos> about
╔═══════════════════════════════════════════════════════════╗
║                         MythOS                            ║
║       An Operating System for Unreliable Hardware         ║
╠═══════════════════════════════════════════════════════════╣
...
```

#### `time` (aliases: `clock`)
Get current system time (may be affected by clock anomalies).

```
mythos> time
System time: 1703749234.567890
```

#### `logs` (aliases: `log`, `dmesg`)
View kernel logs with optional filtering.

```
# View last 20 logs
mythos> logs

# Filter by level
mythos> logs -l WARN

# Filter by component
mythos> logs -c Memory

# Limit results
mythos> logs -n 50
```

#### `reality` (aliases: `lies`, `failures`)
View suspected reality failures.

```
mythos> reality
=== SUSPECTED REALITY FAILURES ===

[14:32:15.12] CPU        REALITY FAILURE SUSPECTED: Silent instruction failure
           pid: a1b2c3d4
           task: compute_sum
```

### Process Commands

#### `ps` (aliases: `processes`, `tasks`)
List all processes.

```
mythos> ps
PID       NAME                 STATE        PRI  CPU_TIME
------------------------------------------------------------
a1b2c3d4  worker_1             running       5  0.0234s
e5f6g7h8  background_task      ready         3  0.0012s
```

#### `spawn <name> [priority]`
Spawn a new demo task.

```
mythos> spawn worker_1
Spawned task 'worker_1' with PID a1b2c3d4

mythos> spawn important_task 9
Spawned task 'important_task' with PID e5f6g7h8
```

#### `run <expression>` (aliases: `eval`, `exec`)
Run a safe Python expression.

```
mythos> run 2 + 2
Result: 4

mythos> run max([1, 5, 3, 9, 2])
Result: 9

mythos> run len("hello world")
Result: 11
```

**Allowed functions:** `abs`, `len`, `max`, `min`, `sum`, `range`, `str`, `int`, `float`, `list`, `tuple`

#### `kill <pid>` (aliases: `terminate`)
Terminate a process.

```
mythos> kill a1b2c3d4
Process a1b2c3d4 terminated.
```

### Memory Commands

#### `mem` (aliases: `memory`)
Memory operations with various subcommands.

**View memory status:**
```
mythos> mem
Memory Status: nominal
Total: 65536 cells
Used: 245 cells
Free: 65291 cells
Corruptions: 8
Corruption rate: 0.0312
```

**Read from memory:**
```
mythos> mem read 100
[100] = hello

mythos> mem read 999
[999] = None
```

**Write to memory:**
```
mythos> mem write 100 hello
Written to [100]

mythos> mem write 200 42
Written to [200]

mythos> mem write 300 [1, 2, 3]
Written to [300]
```

**Allocate memory:**
```
mythos> mem alloc 10
Allocated 10 cells at address 1024
```

**Free memory:**
```
mythos> mem free 1024
Freed 1 cells at address 1024

mythos> mem free 1024 10
Freed 10 cells at address 1024
```

### Time Commands

#### `sleep <seconds>` (aliases: `wait`)
Sleep for a duration (observe clock drift).

```
mythos> sleep 1.0
Requested: 1.000s
Actual:    1.234s
Drift:     +0.234s (+23.4%)
```

### Shell Commands

#### `help` (aliases: `?`)
Show help information.

#### `clear` (aliases: `cls`)
Clear the terminal screen.

#### `exit` (aliases: `quit`, `q`)
Exit the MythOS shell.

---

## System Calls API

For programmatic access, use the `SyscallInterface` class:

```python
from src.kernel import Kernel
from src.syscalls import SyscallInterface

# Create kernel and syscall interface
kernel = Kernel()
syscalls = SyscallInterface(kernel=kernel)

# Memory operations
result = syscalls.mem_write(100, "hello")
if result.result.value == 0:  # SUCCESS
    print("Write successful")

result = syscalls.mem_read(100)
print(f"Value: {result.value}")

# Process operations
result = syscalls.spawn("my_task", lambda x: x * 2, 21)
process = result.value
print(f"Spawned PID: {process.pid}")

# Execute task
result = syscalls.exec(process)
print(f"Result: {result.value}")

# System information
health = syscalls.get_health()
print(f"Uptime: {health.value['uptime']}")
```

### SyscallResult Codes

| Code | Meaning |
|------|---------|
| `SUCCESS` (0) | Operation completed successfully |
| `ERROR` (1) | General error |
| `INVALID_ARGUMENT` (2) | Invalid argument provided |
| `PERMISSION_DENIED` (3) | Operation not permitted |
| `RESOURCE_UNAVAILABLE` (4) | Resource not available |
| `FAULT_DETECTED` (5) | Hardware fault detected |

---

## Hardware Configuration

### Command-Line Options

```bash
# Custom CPU failure rate (default: 0.05)
python run.py --cpu-failure-rate 0.1

# Custom memory corruption rate (default: 0.03)
python run.py --memory-corruption-rate 0.05

# Custom clock anomaly rate (default: 0.08)
python run.py --clock-anomaly-rate 0.15

# Reproducible randomness
python run.py --seed 42

# Combine options
python run.py --seed 42 --cpu-failure-rate 0.2 --memory-corruption-rate 0.1
```

### Environment Variables

Create a `.env` file (copy from `.env.example`):

```bash
MYTHOS_CPU_FAILURE_RATE=0.05
MYTHOS_MEMORY_CORRUPTION_RATE=0.03
MYTHOS_CLOCK_ANOMALY_RATE=0.08
MYTHOS_MEMORY_SIZE=65536
MYTHOS_SEED=42
```

### Programmatic Configuration

```python
from src.hardware import HardwareManager
from src.kernel import Kernel

# Create custom hardware
hardware = HardwareManager()
hardware.cpu.failure_rate = 0.10       # 10% CPU failure
hardware.cpu.corruption_rate = 0.05    # 5% result corruption
hardware.memory.corruption_rate = 0.08 # 8% memory corruption
hardware.clock.anomaly_rate = 0.12     # 12% clock anomalies

# Set deterministic seed
hardware.set_seed(42)

# Create kernel with custom hardware
kernel = Kernel(hardware=hardware)
```

---

## Scripting

### Script Files

Create `.myth` script files with one command per line:

```bash
# script.myth
# This is a comment
status
spawn worker_1
spawn worker_2 8
mem alloc 100
ps
reality
```

Run with:
```bash
python run.py -s script.myth
```

### Programmatic Scripting

```python
from src.shell import MythOSShell

shell = MythOSShell()

# Run script
script = """
status
spawn task_1
mem alloc 50
ps
"""

outputs = shell.run_script(script)
for output in outputs:
    print(output)
```

### Single Command Mode

```bash
python run.py -c "status"
python run.py -c "ps"
python run.py -c "mem alloc 100"
```

---

## Extending the Shell

### Adding Custom Commands

```python
from src.shell import MythOSShell
from src.shell.commands import create_builtin_commands

# Create shell
shell = MythOSShell()

# Register custom command
def cmd_echo(args: list[str]) -> str:
    return " ".join(args)

shell.commands.register(
    name="echo",
    handler=cmd_echo,
    description="Echo arguments",
    usage="echo <text>",
    aliases=["say"]
)

# Run shell with custom command
shell.run_interactive()
```

### Command Handler Interface

Command handlers must:
- Accept a `list[str]` of arguments
- Return a `str` (output to display)

```python
def my_command(args: list[str]) -> str:
    """
    Args:
        args: List of string arguments after the command name
        
    Returns:
        String to display to user
    """
    if not args:
        return "Usage: my_command <required_arg>"
    
    # Process arguments
    result = process(args[0])
    
    return f"Result: {result}"
```

### Accessing Kernel from Commands

Commands have access to the shell instance:

```python
def cmd_custom(shell):
    def handler(args: list[str]) -> str:
        # Access syscalls
        health = shell.syscalls.get_health()
        
        # Access kernel directly
        processes = shell.kernel.scheduler.get_all_processes()
        
        return f"Found {len(processes)} processes"
    
    return handler

# Register
shell.commands.register(
    "custom",
    cmd_custom(shell),
    "Custom command with kernel access",
    "custom"
)
```

---

## Troubleshooting

### Common Issues

#### "Reality failures happening too frequently"

Reduce hardware failure rates:
```bash
python run.py --cpu-failure-rate 0.01 --memory-corruption-rate 0.01
```

#### "Commands timing out"

The clock anomalies may cause sleep operations to take longer than expected. Use `--clock-anomaly-rate 0.01` for more stable timing.

#### "Memory allocation failing"

Check memory usage with `mem` command. If memory is full, use `mem free` to release cells.

#### "Reproducibility issues"

Use `--seed` flag for deterministic behavior:
```bash
python run.py --seed 12345
```

### Debug Mode

Enable verbose logging:

```python
# In code
kernel.log("DEBUG", "MyComponent", "Debug message", {"key": "value"})

# View debug logs
mythos> logs -l DEBUG
```

### Getting Help

1. Check this documentation
2. Run `help <command>` in the shell
3. Review [ARCHITECTURE.md](ARCHITECTURE.md) for system internals
4. Open an issue on GitHub

---

## Examples

### Example 1: Observing Reality Failures

```
mythos> run 1 + 1
Result: 2

mythos> run 1 + 1
Result: 2

mythos> run 1 + 1
Execution fault: Task execution failed due to fault

mythos> reality
=== SUSPECTED REALITY FAILURES ===
[15:42:33.12] CPU        REALITY FAILURE SUSPECTED: Silent instruction failure
           pid: abc12345
           task: eval:1 + 1
```

### Example 2: Memory Corruption

```
mythos> mem write 100 42
Written to [100]

mythos> mem read 100
[100] = 42

mythos> mem read 100
[100] = 42

mythos> mem read 100
[100] = 46    # Bit flip! 42 ^ 4 = 46

mythos> reality
=== SUSPECTED REALITY FAILURES ===
[15:43:12.45] Memory     REALITY FAILURE SUSPECTED: Read corruption detected
           address: 100
```

### Example 3: Clock Drift

```
mythos> sleep 1.0
Requested: 1.000s
Actual:    1.000s
Drift:     +0.000s (+0.0%)

mythos> sleep 1.0
Requested: 1.000s
Actual:    0.523s
Drift:     -0.477s (-47.7%)

mythos> sleep 1.0
Requested: 1.000s
Actual:    1.892s
Drift:     +0.892s (+89.2%)
```

---

*"In MythOS, trust is a bug, not a feature."*
