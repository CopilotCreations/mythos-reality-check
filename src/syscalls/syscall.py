"""System call interface providing user-space API to kernel services."""

from dataclasses import dataclass, field
from typing import Any, Callable, Optional
from enum import Enum

from ..kernel import Kernel, Process


class SyscallResult(Enum):
    """Result codes for system calls."""
    SUCCESS = 0
    ERROR = 1
    INVALID_ARGUMENT = 2
    PERMISSION_DENIED = 3
    RESOURCE_UNAVAILABLE = 4
    FAULT_DETECTED = 5


@dataclass
class SyscallResponse:
    """Response from a system call."""
    result: SyscallResult
    value: Any = None
    error_message: Optional[str] = None


@dataclass
class SyscallInterface:
    """
    User-space interface to MythOS kernel services.
    
    Provides clean system call API for applications running on MythOS.
    """
    kernel: Kernel
    
    def mem_read(self, address: int) -> SyscallResponse:
        """
        Read a value from memory.
        
        Args:
            address: Memory address to read from
            
        Returns:
            SyscallResponse with the read value
        """
        if not isinstance(address, int) or address < 0:
            return SyscallResponse(
                result=SyscallResult.INVALID_ARGUMENT,
                error_message=f"Invalid address: {address}"
            )
        
        success, value = self.kernel.read_memory(address)
        
        if success:
            return SyscallResponse(result=SyscallResult.SUCCESS, value=value)
        else:
            return SyscallResponse(
                result=SyscallResult.ERROR,
                error_message=f"Failed to read from address {address}"
            )
    
    def mem_write(self, address: int, value: Any) -> SyscallResponse:
        """
        Write a value to memory.
        
        Args:
            address: Memory address to write to
            value: Value to write
            
        Returns:
            SyscallResponse indicating success or failure
        """
        if not isinstance(address, int) or address < 0:
            return SyscallResponse(
                result=SyscallResult.INVALID_ARGUMENT,
                error_message=f"Invalid address: {address}"
            )
        
        success = self.kernel.write_memory(address, value)
        
        if success:
            return SyscallResponse(result=SyscallResult.SUCCESS)
        else:
            return SyscallResponse(
                result=SyscallResult.ERROR,
                error_message=f"Failed to write to address {address}"
            )
    
    def mem_alloc(self, size: int, process: Optional[Process] = None) -> SyscallResponse:
        """
        Allocate memory.
        
        Args:
            size: Number of cells to allocate
            process: Optional process to associate with allocation
            
        Returns:
            SyscallResponse with the starting address
        """
        if not isinstance(size, int) or size <= 0:
            return SyscallResponse(
                result=SyscallResult.INVALID_ARGUMENT,
                error_message=f"Invalid size: {size}"
            )
        
        address = self.kernel.allocate_memory(size, process)
        
        if address is not None:
            return SyscallResponse(result=SyscallResult.SUCCESS, value=address)
        else:
            return SyscallResponse(
                result=SyscallResult.RESOURCE_UNAVAILABLE,
                error_message="Failed to allocate memory"
            )
    
    def mem_free(
        self,
        address: int,
        size: int = 1,
        process: Optional[Process] = None
    ) -> SyscallResponse:
        """
        Free allocated memory.
        
        Args:
            address: Starting address to free
            size: Number of cells to free
            process: Optional process to disassociate
            
        Returns:
            SyscallResponse indicating success or failure
        """
        if not isinstance(address, int) or address < 0:
            return SyscallResponse(
                result=SyscallResult.INVALID_ARGUMENT,
                error_message=f"Invalid address: {address}"
            )
        
        success = self.kernel.free_memory(address, size, process)
        
        if success:
            return SyscallResponse(result=SyscallResult.SUCCESS)
        else:
            return SyscallResponse(
                result=SyscallResult.ERROR,
                error_message=f"Failed to free memory at address {address}"
            )
    
    def sleep(self, seconds: float) -> SyscallResponse:
        """
        Sleep for a specified duration.
        
        Args:
            seconds: Duration to sleep in seconds
            
        Returns:
            SyscallResponse with actual sleep duration
        """
        if not isinstance(seconds, (int, float)) or seconds < 0:
            return SyscallResponse(
                result=SyscallResult.INVALID_ARGUMENT,
                error_message=f"Invalid duration: {seconds}"
            )
        
        actual_duration = self.kernel.sleep(seconds)
        
        return SyscallResponse(result=SyscallResult.SUCCESS, value=actual_duration)
    
    def spawn(
        self,
        name: str,
        task: Callable[..., Any],
        *args: Any,
        priority: int = 5,
        **kwargs: Any
    ) -> SyscallResponse:
        """
        Spawn a new task.
        
        Args:
            name: Name for the task
            task: Callable to execute
            *args: Arguments for the task
            priority: Task priority (1-10)
            **kwargs: Keyword arguments for the task
            
        Returns:
            SyscallResponse with the created Process
        """
        if not callable(task):
            return SyscallResponse(
                result=SyscallResult.INVALID_ARGUMENT,
                error_message="Task must be callable"
            )
        
        if not isinstance(priority, int) or not 1 <= priority <= 10:
            priority = max(1, min(10, priority)) if isinstance(priority, int) else 5
        
        current = self.kernel.scheduler.get_current_process()
        parent_pid = current.pid if current else None
        
        process = self.kernel.spawn_task(
            name, task, *args,
            priority=priority,
            parent_pid=parent_pid,
            **kwargs
        )
        
        return SyscallResponse(result=SyscallResult.SUCCESS, value=process)
    
    def exec(self, process: Process) -> SyscallResponse:
        """
        Execute a task immediately.
        
        Args:
            process: The process to execute
            
        Returns:
            SyscallResponse with execution result
        """
        if not isinstance(process, Process):
            return SyscallResponse(
                result=SyscallResult.INVALID_ARGUMENT,
                error_message="Invalid process"
            )
        
        success, result = self.kernel.execute_task(process)
        
        if success:
            return SyscallResponse(result=SyscallResult.SUCCESS, value=result)
        else:
            return SyscallResponse(
                result=SyscallResult.FAULT_DETECTED,
                error_message="Task execution failed due to fault"
            )
    
    def get_time(self) -> SyscallResponse:
        """
        Get current system time.
        
        Returns:
            SyscallResponse with current timestamp
        """
        timestamp = self.kernel.get_time()
        return SyscallResponse(result=SyscallResult.SUCCESS, value=timestamp)
    
    def get_pid(self) -> SyscallResponse:
        """
        Get current process ID.
        
        Returns:
            SyscallResponse with PID
        """
        current = self.kernel.scheduler.get_current_process()
        if current:
            return SyscallResponse(result=SyscallResult.SUCCESS, value=current.pid)
        else:
            return SyscallResponse(
                result=SyscallResult.ERROR,
                error_message="No current process"
            )
    
    def get_process_info(self, pid: str) -> SyscallResponse:
        """
        Get information about a process.
        
        Args:
            pid: Process ID to query
            
        Returns:
            SyscallResponse with process status report
        """
        process = self.kernel.scheduler.get_process(pid)
        if process:
            return SyscallResponse(
                result=SyscallResult.SUCCESS,
                value=process.get_status_report()
            )
        else:
            return SyscallResponse(
                result=SyscallResult.ERROR,
                error_message=f"Process not found: {pid}"
            )
    
    def list_processes(self) -> SyscallResponse:
        """
        List all processes.
        
        Returns:
            SyscallResponse with list of process status reports
        """
        processes = self.kernel.scheduler.get_all_processes()
        reports = [p.get_status_report() for p in processes]
        return SyscallResponse(result=SyscallResult.SUCCESS, value=reports)
    
    def kill(self, pid: str) -> SyscallResponse:
        """
        Terminate a process.
        
        Args:
            pid: Process ID to terminate
            
        Returns:
            SyscallResponse indicating success or failure
        """
        process = self.kernel.scheduler.remove_process(pid)
        if process:
            process.set_terminated()
            return SyscallResponse(result=SyscallResult.SUCCESS)
        else:
            return SyscallResponse(
                result=SyscallResult.ERROR,
                error_message=f"Process not found: {pid}"
            )
    
    def get_health(self) -> SyscallResponse:
        """
        Get system health report.
        
        Returns:
            SyscallResponse with comprehensive health report
        """
        health = self.kernel.get_system_health()
        return SyscallResponse(result=SyscallResult.SUCCESS, value=health)
    
    def get_logs(
        self,
        level: Optional[str] = None,
        component: Optional[str] = None,
        limit: int = 100
    ) -> SyscallResponse:
        """
        Get kernel logs.
        
        Args:
            level: Filter by log level
            component: Filter by component
            limit: Maximum number of logs
            
        Returns:
            SyscallResponse with log entries
        """
        logs = self.kernel.get_logs(level, component, limit)
        log_dicts = [
            {
                "timestamp": l.timestamp.isoformat(),
                "level": l.level,
                "component": l.component,
                "message": l.message,
                "details": l.details
            }
            for l in logs
        ]
        return SyscallResponse(result=SyscallResult.SUCCESS, value=log_dicts)
    
    def get_reality_failures(self, limit: int = 50) -> SyscallResponse:
        """
        Get logs of suspected reality failures.
        
        Args:
            limit: Maximum number of logs
            
        Returns:
            SyscallResponse with reality failure logs
        """
        logs = self.kernel.get_reality_failure_logs(limit)
        log_dicts = [
            {
                "timestamp": l.timestamp.isoformat(),
                "level": l.level,
                "component": l.component,
                "message": l.message,
                "details": l.details
            }
            for l in logs
        ]
        return SyscallResponse(result=SyscallResult.SUCCESS, value=log_dicts)
