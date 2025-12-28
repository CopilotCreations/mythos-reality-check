# MythOS Architecture

This document describes the internal architecture of MythOS, a fictional operating system designed to run on unreliable hardware.

## Table of Contents

1. [Overview](#overview)
2. [Hardware Layer](#hardware-layer)
3. [Kernel Architecture](#kernel-architecture)
4. [System Call Interface](#system-call-interface)
5. [Shell Layer](#shell-layer)
6. [Fault Tolerance Strategy](#fault-tolerance-strategy)
7. [Data Flow](#data-flow)

---

## Overview

MythOS is structured in four distinct layers:

```
┌─────────────────────────────────────────────────────────────┐
│                        SHELL LAYER                          │
│     Interactive CLI, Command Parsing, User Interface        │
├─────────────────────────────────────────────────────────────┤
│                    SYSTEM CALL INTERFACE                    │
│        Clean API for Applications, Result Wrapping          │
├─────────────────────────────────────────────────────────────┤
│                       KERNEL LAYER                          │
│   Process Management, Scheduling, Fault Handling, Logging   │
├─────────────────────────────────────────────────────────────┤
│                      HARDWARE LAYER                         │
│        Unreliable CPU, Corruptible Memory, Drifting Clock   │
└─────────────────────────────────────────────────────────────┘
```

Each layer only communicates with adjacent layers, maintaining clean separation of concerns.

---

## Hardware Layer

The hardware layer simulates virtual hardware with intentionally unreliable behavior.

### UnreliableCPU (`src/hardware/cpu.py`)

The CPU executes instructions with probabilistic failure:

```python
@dataclass
class UnreliableCPU:
    failure_rate: float = 0.05      # 5% silent failure
    corruption_rate: float = 0.02   # 2% result corruption
```

**Execution Outcomes:**
- `SUCCESS` - Instruction executed correctly
- `SILENT_FAILURE` - Instruction failed, returned None
- `CORRUPTED_RESULT` - Instruction succeeded but result was corrupted

**Corruption Strategies by Type:**
| Type | Corruption Method |
|------|-------------------|
| `int` | Flip a random bit (0-31) |
| `float` | Apply ±10% random multiplier |
| `str` | Replace random character |
| `bool` | Invert value |
| `bytes` | Modify random byte |

### CorruptibleMemory (`src/hardware/memory.py`)

Memory is organized as addressable cells with corruption during access:

```python
@dataclass
class CorruptibleMemory:
    size: int = 65536               # 64K cells
    corruption_rate: float = 0.03   # 3% corruption
```

**Operations:**
- `write(address, value)` - Store value (may corrupt during write)
- `read(address)` - Retrieve value (may corrupt during read)
- `allocate(size)` - Find and reserve contiguous cells
- `free(address, size)` - Release cells

**Note:** Corruption can occur on BOTH read and write, meaning the same address read twice may return different values.

### DriftingClock (`src/hardware/clock.py`)

The clock exhibits non-monotonic behavior:

```python
@dataclass
class DriftingClock:
    anomaly_rate: float = 0.08      # 8% anomaly rate
    max_drift_seconds: float = 5.0
    max_jump_seconds: float = 60.0
```

**Anomaly Types:**
| Anomaly | Effect |
|---------|--------|
| `DRIFT` | Gradual time shift (accumulates) |
| `JUMP_FORWARD` | Sudden jump into the future |
| `JUMP_BACKWARD` | Sudden jump into the past |
| `STUTTER` | Time repeats (returns previous value) |

### HardwareManager (`src/hardware/hardware_manager.py`)

Coordinates all hardware components and provides unified interface:

```python
@dataclass
class HardwareManager:
    cpu: UnreliableCPU
    memory: CorruptibleMemory
    clock: DriftingClock
```

---

## Kernel Architecture

### Process Model (`src/kernel/process.py`)

Processes are the fundamental unit of execution:

```python
@dataclass
class Process:
    name: str
    task: Callable[..., Any]
    pid: str                    # 8-character UUID
    priority: int               # 1-10, higher = more important
    state: ProcessState
    context: ProcessContext
    stats: ProcessStats
    memory_allocations: list[tuple[int, int]]
```

**Process States:**
```
CREATED ─────► READY ◄────────────────┐
                │                      │
                ▼                      │
            RUNNING ──────► WAITING ───┘
                │              │
                ├──────► SLEEPING ─────┘
                │
                ▼
         TERMINATED / FAULTED
```

### Scheduler (`src/kernel/scheduler.py`)

Priority-based scheduling with starvation prevention:

```python
@dataclass
class Scheduler:
    time_slice: float = 0.1
    max_priority_boost_cycles: int = 10
```

**Algorithm:**
1. Select highest-priority ready process
2. Execute for time slice
3. If process hasn't run in 10 cycles, boost priority
4. Handle sleeping processes (wake when time elapsed)
5. Repeat

**Data Structures:**
- Ready queue: Priority heap `(priority, sequence, process)`
- Waiting queue: Dictionary `{pid: process}`
- Sleeping queue: Dictionary `{pid: (wake_time, process)}`

### Fault Handler (`src/kernel/fault_handler.py`)

Detects and recovers from hardware faults:

```python
@dataclass
class FaultHandler:
    max_retries: int = 3
    max_fault_history: int = 1000
```

**Fault Types:**
| Fault | Source | Default Recovery |
|-------|--------|------------------|
| `CPU_SILENT_FAILURE` | CPU | Retry |
| `CPU_CORRUPTION` | CPU | Retry |
| `MEMORY_CORRUPTION` | Memory | Rollback |
| `MEMORY_ADDRESS_ERROR` | Memory | Terminate |
| `CLOCK_ANOMALY` | Clock | Ignore |
| `PROCESS_FAULT` | Process | Restart |

**Recovery Strategies:**
- `RETRY` - Re-execute the operation
- `ROLLBACK` - Restore previous state
- `RESTART_PROCESS` - Kill and respawn process
- `IGNORE` - Log and continue
- `TERMINATE` - Kill the process

### Kernel (`src/kernel/kernel.py`)

The central coordinator:

```python
@dataclass
class Kernel:
    hardware: HardwareManager
    scheduler: Scheduler
    fault_handler: FaultHandler
    stats: KernelStats
```

**Key Responsibilities:**
1. Task spawning and execution
2. Memory allocation management
3. System call processing
4. Reality failure detection and logging
5. Health monitoring

---

## System Call Interface

The syscall layer (`src/syscalls/syscall.py`) provides a clean API for user-space:

```python
@dataclass
class SyscallInterface:
    kernel: Kernel
```

**Available System Calls:**

| Category | Calls |
|----------|-------|
| Memory | `mem_read`, `mem_write`, `mem_alloc`, `mem_free` |
| Process | `spawn`, `exec`, `kill`, `get_pid`, `get_process_info`, `list_processes` |
| Time | `sleep`, `get_time` |
| System | `get_health`, `get_logs`, `get_reality_failures` |

**Response Format:**
```python
@dataclass
class SyscallResponse:
    result: SyscallResult   # SUCCESS, ERROR, INVALID_ARGUMENT, etc.
    value: Any              # Return value if successful
    error_message: str      # Error description if failed
```

---

## Shell Layer

### Command Processing (`src/shell/shell.py`)

```python
@dataclass
class MythOSShell:
    kernel: Kernel
    prompt: str = "mythos> "
    syscalls: SyscallInterface
    commands: CommandRegistry
```

**Input Processing Pipeline:**
```
User Input ──► Parse ──► Command Lookup ──► Execute Handler ──► Format Output
```

### Command Registry (`src/shell/commands.py`)

Commands are registered with metadata:

```python
@dataclass
class Command:
    name: str
    handler: Callable[..., str]
    description: str
    usage: str
    aliases: list[str]
```

**Built-in Commands:** 16 commands covering system status, process management, memory operations, time functions, logging, and shell control.

---

## Fault Tolerance Strategy

MythOS employs multiple fault tolerance mechanisms:

### 1. Detection

Every hardware operation returns a result indicator:
- CPU: `InstructionResult` (SUCCESS/SILENT_FAILURE/CORRUPTED_RESULT)
- Memory: `MemoryOperationResult` (SUCCESS/CORRUPTED/ADDRESS_ERROR)
- Clock: `ClockAnomalyType` (NONE/DRIFT/JUMP_FORWARD/JUMP_BACKWARD/STUTTER)

### 2. Logging

All suspected reality failures are logged:
```python
def _log_reality_failure(self, component, failure_type, details):
    self.stats.reality_failures_detected += 1
    self.log("WARN", component, f"REALITY FAILURE SUSPECTED: {failure_type}", details)
```

### 3. Recovery

The fault handler applies appropriate recovery strategies:

```python
def attempt_recovery(self, fault_record, strategy=None):
    if strategy is None:
        strategy = self._select_recovery_strategy(fault_record)
    # Execute recovery...
```

### 4. Retry Mechanism

CPU operations support automatic retry:
```python
def execute_with_retry(self, instruction, *args, max_retries=3):
    for attempt in range(max_retries):
        result_type, result = self.execute(instruction, *args)
        if result_type == InstructionResult.SUCCESS:
            return (result_type, result)
    return (result_type, result)  # Return last attempt
```

---

## Data Flow

### Task Execution Flow

```
1. User: spawn("my_task", func)
           │
           ▼
2. Syscall: Create Process object
           │
           ▼
3. Kernel: Add to scheduler
           │
           ▼
4. Scheduler: Enqueue in ready queue
           │
           ▼
5. Kernel: run_scheduler_cycle()
           │
           ▼
6. Scheduler: Select highest priority
           │
           ▼
7. Kernel: execute_task(process)
           │
           ▼
8. CPU: execute_with_retry(process.task)
           │
           ├──► SUCCESS: Return result, mark terminated
           │
           └──► FAILURE: Log fault, attempt recovery
```

### Memory Operation Flow

```
1. User: mem_write(100, "hello")
           │
           ▼
2. Syscall: Validate address
           │
           ▼
3. Kernel: write_memory(100, "hello")
           │
           ▼
4. Memory: Roll for corruption
           │
           ├──► NO CORRUPTION: Store value
           │
           └──► CORRUPTION: Corrupt value, store, log fault
```

### Health Check Flow

```
1. User: status
           │
           ▼
2. Shell: syscalls.get_health()
           │
           ▼
3. Kernel: get_system_health()
           │
           ├──► hardware.get_full_health_report()
           ├──► scheduler.get_status_report()
           └──► fault_handler.get_status_report()
                     │
                     ▼
4. Shell: Format and display
```

---

## Thread Safety Considerations

**Current State:** MythOS is single-threaded and not thread-safe.

**Considerations for Multi-threading:**
- Scheduler queues would need locks
- Memory storage would need atomic operations
- Fault handler history would need synchronization
- Log buffer would need thread-safe appending

---

## Performance Characteristics

| Operation | Complexity |
|-----------|------------|
| Process scheduling | O(log n) - heap operations |
| Memory allocation | O(n) - linear scan for contiguous space |
| Memory read/write | O(1) - dictionary access |
| Log retrieval | O(k) - where k is number of results |
| Fault history lookup | O(n) - linear filter |

---

## Extension Points

MythOS is designed for extensibility:

1. **Custom Fault Handlers:** Register handlers for specific fault types
2. **New Commands:** Add to CommandRegistry
3. **Hardware Variations:** Subclass hardware components
4. **Scheduling Algorithms:** Replace Scheduler class
5. **Additional System Calls:** Extend SyscallInterface

See [SUGGESTIONS.md](SUGGESTIONS.md) for planned enhancements.
