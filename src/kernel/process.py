"""Process representation and state management."""

from dataclasses import dataclass, field
from typing import Any, Callable, Optional
from enum import Enum
import uuid


class ProcessState(Enum):
    """Possible states for a process."""
    CREATED = "created"
    READY = "ready"
    RUNNING = "running"
    WAITING = "waiting"
    SLEEPING = "sleeping"
    TERMINATED = "terminated"
    FAULTED = "faulted"


@dataclass
class ProcessContext:
    """Execution context for a process."""
    instruction_pointer: int = 0
    registers: dict[str, Any] = field(default_factory=dict)
    stack: list[Any] = field(default_factory=list)
    return_value: Any = None
    error: Optional[str] = None


@dataclass
class ProcessStats:
    """Statistics for process execution."""
    instructions_executed: int = 0
    faults_encountered: int = 0
    faults_recovered: int = 0
    cpu_time: float = 0.0
    wait_time: float = 0.0
    context_switches: int = 0


@dataclass
class Process:
    """
    Represents a process in MythOS.
    
    Processes encapsulate executable tasks with their own state,
    memory allocations, and execution statistics.
    """
    name: str
    task: Callable[..., Any]
    args: tuple = field(default_factory=tuple)
    kwargs: dict[str, Any] = field(default_factory=dict)
    pid: str = field(default_factory=lambda: str(uuid.uuid4())[:8])
    priority: int = 5
    state: ProcessState = ProcessState.CREATED
    context: ProcessContext = field(default_factory=ProcessContext)
    stats: ProcessStats = field(default_factory=ProcessStats)
    memory_allocations: list[tuple[int, int]] = field(default_factory=list)
    parent_pid: Optional[str] = None
    children_pids: list[str] = field(default_factory=list)
    
    def __post_init__(self) -> None:
        if self.priority < 1:
            self.priority = 1
        elif self.priority > 10:
            self.priority = 10
    
    def set_ready(self) -> None:
        """Mark process as ready to run."""
        if self.state in (ProcessState.CREATED, ProcessState.WAITING, ProcessState.SLEEPING):
            self.state = ProcessState.READY
    
    def set_running(self) -> None:
        """Mark process as currently running."""
        if self.state == ProcessState.READY:
            self.state = ProcessState.RUNNING
            self.stats.context_switches += 1
    
    def set_waiting(self) -> None:
        """Mark process as waiting for I/O or resources."""
        if self.state == ProcessState.RUNNING:
            self.state = ProcessState.WAITING
    
    def set_sleeping(self) -> None:
        """Mark process as sleeping."""
        if self.state == ProcessState.RUNNING:
            self.state = ProcessState.SLEEPING
    
    def set_terminated(self, return_value: Any = None) -> None:
        """Mark process as terminated."""
        self.state = ProcessState.TERMINATED
        self.context.return_value = return_value
    
    def set_faulted(self, error: str) -> None:
        """Mark process as faulted."""
        self.state = ProcessState.FAULTED
        self.context.error = error
        self.stats.faults_encountered += 1
    
    def recover_from_fault(self) -> bool:
        """
        Attempt to recover from a faulted state.
        
        Returns:
            True if recovery was successful, False otherwise
        """
        if self.state != ProcessState.FAULTED:
            return False
        
        self.state = ProcessState.READY
        self.context.error = None
        self.stats.faults_recovered += 1
        return True
    
    def add_memory_allocation(self, address: int, size: int) -> None:
        """Record a memory allocation for this process."""
        self.memory_allocations.append((address, size))
    
    def remove_memory_allocation(self, address: int) -> Optional[tuple[int, int]]:
        """Remove a memory allocation record."""
        for i, (addr, size) in enumerate(self.memory_allocations):
            if addr == address:
                return self.memory_allocations.pop(i)
        return None
    
    def get_total_memory(self) -> int:
        """Get total memory allocated to this process."""
        return sum(size for _, size in self.memory_allocations)
    
    def is_runnable(self) -> bool:
        """Check if process can be scheduled to run."""
        return self.state in (ProcessState.READY, ProcessState.RUNNING)
    
    def is_alive(self) -> bool:
        """Check if process is still alive (not terminated or faulted)."""
        return self.state not in (ProcessState.TERMINATED, ProcessState.FAULTED)
    
    def get_status_report(self) -> dict[str, Any]:
        """Generate a status report for this process."""
        return {
            "pid": self.pid,
            "name": self.name,
            "state": self.state.value,
            "priority": self.priority,
            "instructions_executed": self.stats.instructions_executed,
            "faults_encountered": self.stats.faults_encountered,
            "faults_recovered": self.stats.faults_recovered,
            "cpu_time": self.stats.cpu_time,
            "memory_used": self.get_total_memory(),
            "parent_pid": self.parent_pid,
            "children_count": len(self.children_pids)
        }
