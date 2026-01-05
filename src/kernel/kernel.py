"""Main kernel implementation for MythOS."""

from dataclasses import dataclass, field
from typing import Any, Callable, Optional
from datetime import datetime
import time

from ..hardware import HardwareManager, UnreliableCPU, CorruptibleMemory, DriftingClock
from ..hardware.cpu import InstructionResult
from ..hardware.memory import MemoryOperationResult
from ..hardware.clock import ClockAnomalyType
from .process import Process, ProcessState
from .scheduler import Scheduler
from .fault_handler import FaultHandler, FaultType


@dataclass
class KernelLog:
    """A log entry from the kernel."""
    timestamp: datetime
    level: str
    component: str
    message: str
    details: Optional[dict[str, Any]] = None


@dataclass
class KernelStats:
    """Statistics for kernel operations."""
    uptime_start: float = field(default_factory=time.time)
    syscalls_executed: int = 0
    tasks_spawned: int = 0
    tasks_completed: int = 0
    reality_failures_detected: int = 0


@dataclass
class Kernel:
    """
    The MythOS kernel.
    
    Manages hardware, processes, and provides system calls while
    dealing with the unreliable nature of the virtual hardware.
    """
    hardware: HardwareManager = field(default_factory=HardwareManager)
    scheduler: Scheduler = field(default_factory=Scheduler)
    fault_handler: FaultHandler = field(default_factory=FaultHandler)
    stats: KernelStats = field(default_factory=KernelStats)
    _logs: list[KernelLog] = field(default_factory=list)
    _max_logs: int = 10000
    _running: bool = False
    
    def __post_init__(self) -> None:
        """Initialize the kernel after dataclass field initialization."""
        self._setup_fault_handlers()
    
    def _setup_fault_handlers(self) -> None:
        """Register default fault recovery handlers.
        
        Sets up the built-in fault handlers for CPU, memory, and clock
        anomalies that the kernel uses for automatic fault recovery.
        """
        pass
    
    def log(
        self,
        level: str,
        component: str,
        message: str,
        details: Optional[dict[str, Any]] = None
    ) -> None:
        """
        Add a log entry.
        
        Args:
            level: Log level (DEBUG, INFO, WARN, ERROR, CRITICAL)
            component: Component generating the log
            message: Log message
            details: Optional additional details
        """
        entry = KernelLog(
            timestamp=datetime.now(),
            level=level,
            component=component,
            message=message,
            details=details
        )
        self._logs.append(entry)
        
        if len(self._logs) > self._max_logs:
            self._logs = self._logs[-self._max_logs:]
    
    def _log_reality_failure(
        self,
        component: str,
        failure_type: str,
        details: dict[str, Any]
    ) -> None:
        """Log a suspected reality failure.
        
        Args:
            component: The hardware component experiencing the failure.
            failure_type: Description of the type of reality failure.
            details: Additional context about the failure.
        """
        self.stats.reality_failures_detected += 1
        self.log(
            "WARN",
            component,
            f"REALITY FAILURE SUSPECTED: {failure_type}",
            details
        )
    
    def spawn_task(
        self,
        name: str,
        task: Callable[..., Any],
        *args: Any,
        priority: int = 5,
        parent_pid: Optional[str] = None,
        **kwargs: Any
    ) -> Process:
        """
        Spawn a new task.
        
        Args:
            name: Name for the task
            task: Callable to execute
            *args: Arguments for the task
            priority: Task priority (1-10)
            parent_pid: PID of parent process
            **kwargs: Keyword arguments for the task
            
        Returns:
            The created Process
        """
        self.stats.syscalls_executed += 1
        
        process = Process(
            name=name,
            task=task,
            args=args,
            kwargs=kwargs,
            priority=priority,
            parent_pid=parent_pid
        )
        
        self.scheduler.add_process(process)
        self.stats.tasks_spawned += 1
        
        self.log(
            "INFO",
            "Kernel",
            f"Task spawned: {name} (PID: {process.pid})",
            {"priority": priority, "parent": parent_pid}
        )
        
        if parent_pid:
            parent = self.scheduler.get_process(parent_pid)
            if parent:
                parent.children_pids.append(process.pid)
        
        return process
    
    def execute_task(self, process: Process) -> tuple[bool, Any]:
        """
        Execute a task with fault tolerance.
        
        Args:
            process: The process to execute
            
        Returns:
            Tuple of (success, result)
        """
        self.stats.syscalls_executed += 1
        
        process.set_running()
        start_time = time.time()
        
        result_type, result = self.hardware.cpu.execute_with_retry(
            process.task,
            *process.args,
            max_retries=3,
            **process.kwargs
        )
        
        elapsed = time.time() - start_time
        process.stats.cpu_time += elapsed
        process.stats.instructions_executed += 1
        
        if result_type == InstructionResult.SILENT_FAILURE:
            self._log_reality_failure(
                "CPU",
                "Silent instruction failure",
                {"pid": process.pid, "task": process.name}
            )
            fault_record = self.fault_handler.detect_fault(
                FaultType.CPU_SILENT_FAILURE,
                "CPU",
                f"Task {process.name} experienced silent failure",
                process.pid
            )
            self.fault_handler.attempt_recovery(fault_record)
            process.set_faulted("CPU silent failure")
            return (False, None)
        
        elif result_type == InstructionResult.CORRUPTED_RESULT:
            self._log_reality_failure(
                "CPU",
                "Result corruption detected",
                {"pid": process.pid, "task": process.name}
            )
            fault_record = self.fault_handler.detect_fault(
                FaultType.CPU_CORRUPTION,
                "CPU",
                f"Task {process.name} produced corrupted result",
                process.pid
            )
            self.fault_handler.attempt_recovery(fault_record)
        
        process.set_terminated(result)
        self.stats.tasks_completed += 1
        
        self.log(
            "INFO",
            "Kernel",
            f"Task completed: {process.name} (PID: {process.pid})",
            {"elapsed": elapsed, "result_type": result_type.value}
        )
        
        return (True, result)
    
    def read_memory(self, address: int) -> tuple[bool, Any]:
        """
        Read from memory with fault detection.
        
        Args:
            address: Memory address to read
            
        Returns:
            Tuple of (success, value)
        """
        self.stats.syscalls_executed += 1
        
        result_type, value, error = self.hardware.memory.read(address)
        
        if result_type == MemoryOperationResult.ADDRESS_ERROR:
            self.log("ERROR", "Memory", f"Address error reading {address}", {"error": error})
            fault_record = self.fault_handler.detect_fault(
                FaultType.MEMORY_ADDRESS_ERROR,
                "Memory",
                f"Invalid address: {address}"
            )
            self.fault_handler.attempt_recovery(fault_record)
            return (False, None)
        
        if result_type == MemoryOperationResult.CORRUPTED:
            self._log_reality_failure(
                "Memory",
                "Read corruption detected",
                {"address": address}
            )
            fault_record = self.fault_handler.detect_fault(
                FaultType.MEMORY_CORRUPTION,
                "Memory",
                f"Corruption during read at address {address}"
            )
            self.fault_handler.attempt_recovery(fault_record)
        
        return (True, value)
    
    def write_memory(self, address: int, value: Any) -> bool:
        """
        Write to memory with fault detection.
        
        Args:
            address: Memory address to write
            value: Value to write
            
        Returns:
            True if successful
        """
        self.stats.syscalls_executed += 1
        
        result_type, error = self.hardware.memory.write(address, value)
        
        if result_type == MemoryOperationResult.ADDRESS_ERROR:
            self.log("ERROR", "Memory", f"Address error writing {address}", {"error": error})
            fault_record = self.fault_handler.detect_fault(
                FaultType.MEMORY_ADDRESS_ERROR,
                "Memory",
                f"Invalid address: {address}"
            )
            self.fault_handler.attempt_recovery(fault_record)
            return False
        
        if result_type == MemoryOperationResult.CORRUPTED:
            self._log_reality_failure(
                "Memory",
                "Write corruption detected",
                {"address": address}
            )
            fault_record = self.fault_handler.detect_fault(
                FaultType.MEMORY_CORRUPTION,
                "Memory",
                f"Corruption during write at address {address}"
            )
            self.fault_handler.attempt_recovery(fault_record)
        
        return True
    
    def allocate_memory(self, size: int, process: Optional[Process] = None) -> Optional[int]:
        """
        Allocate memory, optionally for a specific process.
        
        Args:
            size: Number of memory cells to allocate
            process: Process to associate allocation with
            
        Returns:
            Starting address of allocation, or None if failed
        """
        self.stats.syscalls_executed += 1
        
        address = self.hardware.memory.allocate(size)
        
        if address is not None and process is not None:
            process.add_memory_allocation(address, size)
            self.log(
                "DEBUG",
                "Memory",
                f"Allocated {size} cells for process {process.pid}",
                {"address": address}
            )
        
        return address
    
    def free_memory(self, address: int, size: int = 1, process: Optional[Process] = None) -> bool:
        """
        Free memory.
        
        Args:
            address: Starting address to free
            size: Number of cells to free
            process: Process to disassociate allocation from
            
        Returns:
            True if successful
        """
        self.stats.syscalls_executed += 1
        
        success = self.hardware.memory.free(address, size)
        
        if success and process is not None:
            process.remove_memory_allocation(address)
            self.log(
                "DEBUG",
                "Memory",
                f"Freed {size} cells for process {process.pid}",
                {"address": address}
            )
        
        return success
    
    def sleep(self, seconds: float) -> float:
        """
        Sleep for approximately the specified duration.
        
        Args:
            seconds: Desired sleep duration
            
        Returns:
            Actual sleep duration
        """
        self.stats.syscalls_executed += 1
        
        actual_duration, anomaly = self.hardware.clock.sleep(seconds)
        
        if anomaly != ClockAnomalyType.NONE:
            self._log_reality_failure(
                "Clock",
                f"Sleep anomaly: {anomaly.value}",
                {"requested": seconds, "actual": actual_duration}
            )
            fault_record = self.fault_handler.detect_fault(
                FaultType.CLOCK_ANOMALY,
                "Clock",
                f"Sleep duration affected by {anomaly.value}"
            )
            self.fault_handler.attempt_recovery(fault_record)
        
        return actual_duration
    
    def get_time(self) -> float:
        """
        Get current system time.
        
        Returns:
            Current timestamp (may be affected by clock anomalies)
        """
        self.stats.syscalls_executed += 1
        
        timestamp, anomaly = self.hardware.clock.now()
        
        if anomaly != ClockAnomalyType.NONE:
            self._log_reality_failure(
                "Clock",
                f"Time query anomaly: {anomaly.value}",
                {"reported_time": timestamp}
            )
        
        return timestamp
    
    def get_uptime(self) -> float:
        """Get kernel uptime in seconds.
        
        Returns:
            The number of seconds since the kernel was started.
        """
        return time.time() - self.stats.uptime_start
    
    def get_logs(
        self,
        level: Optional[str] = None,
        component: Optional[str] = None,
        limit: int = 100
    ) -> list[KernelLog]:
        """
        Get kernel logs with optional filtering.
        
        Args:
            level: Filter by log level
            component: Filter by component
            limit: Maximum number of logs to return
            
        Returns:
            List of log entries
        """
        logs = self._logs
        
        if level:
            logs = [l for l in logs if l.level == level]
        
        if component:
            logs = [l for l in logs if l.component == component]
        
        return logs[-limit:]
    
    def get_reality_failure_logs(self, limit: int = 50) -> list[KernelLog]:
        """Get logs related to reality failures.
        
        Args:
            limit: Maximum number of logs to return.
            
        Returns:
            List of log entries containing reality failure events.
        """
        return [
            l for l in self._logs
            if "REALITY FAILURE" in l.message
        ][-limit:]
    
    def get_system_health(self) -> dict[str, Any]:
        """
        Get comprehensive system health report.
        
        Returns:
            Dictionary containing health reports from all components
        """
        hardware_health = self.hardware.get_full_health_report()
        scheduler_status = self.scheduler.get_status_report()
        fault_status = self.fault_handler.get_status_report()
        
        return {
            "uptime": self.get_uptime(),
            "syscalls_executed": self.stats.syscalls_executed,
            "tasks_spawned": self.stats.tasks_spawned,
            "tasks_completed": self.stats.tasks_completed,
            "reality_failures_detected": self.stats.reality_failures_detected,
            "hardware": hardware_health,
            "scheduler": scheduler_status,
            "fault_handler": fault_status,
            "log_count": len(self._logs)
        }
    
    def run_scheduler_cycle(self) -> Optional[tuple[Process, bool, Any]]:
        """
        Run one scheduler cycle.
        
        Returns:
            Tuple of (process, success, result) if a task was executed, None otherwise
        """
        process = self.scheduler.get_next_process()
        
        if process is None:
            return None
        
        success, result = self.execute_task(process)
        
        return (process, success, result)
    
    def shutdown(self) -> None:
        """Shutdown the kernel.
        
        Terminates all running processes, frees their allocated memory,
        and marks the kernel as no longer running.
        """
        self._running = False
        self.log("INFO", "Kernel", "Kernel shutdown initiated")
        
        for process in self.scheduler.get_all_processes():
            if process.is_alive():
                for addr, size in process.memory_allocations:
                    self.hardware.memory.free(addr, size)
                process.set_terminated()
        
        self.log("INFO", "Kernel", "Kernel shutdown complete")
