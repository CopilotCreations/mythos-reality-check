"""Process scheduler with priority-based scheduling."""

from dataclasses import dataclass, field
from typing import Any, Optional
from collections import deque
import heapq

from .process import Process, ProcessState


@dataclass
class SchedulerStats:
    """Statistics for scheduler operations."""
    total_scheduled: int = 0
    context_switches: int = 0
    idle_cycles: int = 0
    starvation_preventions: int = 0


@dataclass
class Scheduler:
    """
    Priority-based process scheduler for MythOS.
    
    Uses a combination of priority queues and round-robin scheduling
    to ensure fair execution while respecting process priorities.
    """
    time_slice: float = 0.1
    max_priority_boost_cycles: int = 10
    stats: SchedulerStats = field(default_factory=SchedulerStats)
    _ready_queue: list[tuple[int, str, Process]] = field(default_factory=list)
    _waiting_queue: dict[str, Process] = field(default_factory=dict)
    _sleeping_queue: dict[str, tuple[float, Process]] = field(default_factory=dict)
    _all_processes: dict[str, Process] = field(default_factory=dict)
    _current_process: Optional[Process] = None
    _priority_counter: dict[str, int] = field(default_factory=dict)
    _sequence: int = 0
    
    def add_process(self, process: Process) -> None:
        """
        Add a new process to the scheduler.
        
        Args:
            process: The process to add
        """
        self._all_processes[process.pid] = process
        self._priority_counter[process.pid] = 0
        
        if process.state == ProcessState.CREATED:
            process.set_ready()
        
        if process.state == ProcessState.READY:
            self._enqueue_ready(process)
    
    def _enqueue_ready(self, process: Process) -> None:
        """Add process to ready queue with priority ordering."""
        priority = -process.priority
        self._sequence += 1
        heapq.heappush(self._ready_queue, (priority, str(self._sequence), process))
    
    def remove_process(self, pid: str) -> Optional[Process]:
        """
        Remove a process from the scheduler.
        
        Args:
            pid: Process ID to remove
            
        Returns:
            The removed process, or None if not found
        """
        process = self._all_processes.pop(pid, None)
        if process:
            self._priority_counter.pop(pid, None)
            self._waiting_queue.pop(pid, None)
            self._sleeping_queue.pop(pid, None)
            self._ready_queue = [
                (p, s, proc) for p, s, proc in self._ready_queue if proc.pid != pid
            ]
            heapq.heapify(self._ready_queue)
            if self._current_process and self._current_process.pid == pid:
                self._current_process = None
        return process
    
    def get_next_process(self) -> Optional[Process]:
        """
        Get the next process to run.
        
        Returns:
            The next process to execute, or None if no processes are ready
        """
        self._check_sleeping_processes()
        self._prevent_starvation()
        
        if not self._ready_queue:
            self.stats.idle_cycles += 1
            return None
        
        _, _, process = heapq.heappop(self._ready_queue)
        
        while process.state != ProcessState.READY:
            if not self._ready_queue:
                return None
            _, _, process = heapq.heappop(self._ready_queue)
        
        if self._current_process and self._current_process != process:
            if self._current_process.state == ProcessState.RUNNING:
                self._current_process.state = ProcessState.READY
                self._enqueue_ready(self._current_process)
            self.stats.context_switches += 1
        
        process.set_running()
        self._current_process = process
        self.stats.total_scheduled += 1
        self._priority_counter[process.pid] = 0
        
        return process
    
    def yield_current(self) -> None:
        """Yield execution from the current process."""
        if self._current_process:
            if self._current_process.state == ProcessState.RUNNING:
                self._current_process.state = ProcessState.READY
                self._enqueue_ready(self._current_process)
            self._current_process = None
    
    def block_current(self) -> None:
        """Block the current process (waiting for I/O)."""
        if self._current_process:
            self._current_process.set_waiting()
            self._waiting_queue[self._current_process.pid] = self._current_process
            self._current_process = None
    
    def unblock_process(self, pid: str) -> bool:
        """
        Unblock a waiting process.
        
        Args:
            pid: Process ID to unblock
            
        Returns:
            True if process was unblocked, False otherwise
        """
        process = self._waiting_queue.pop(pid, None)
        if process:
            process.set_ready()
            self._enqueue_ready(process)
            return True
        return False
    
    def sleep_current(self, wake_time: float) -> None:
        """
        Put the current process to sleep.
        
        Args:
            wake_time: Timestamp when the process should wake up
        """
        if self._current_process:
            self._current_process.set_sleeping()
            self._sleeping_queue[self._current_process.pid] = (
                wake_time,
                self._current_process
            )
            self._current_process = None
    
    def _check_sleeping_processes(self) -> None:
        """Wake up processes whose sleep time has elapsed."""
        import time
        current_time = time.time()
        
        to_wake = []
        for pid, (wake_time, process) in self._sleeping_queue.items():
            if current_time >= wake_time:
                to_wake.append(pid)
        
        for pid in to_wake:
            wake_time, process = self._sleeping_queue.pop(pid)
            process.set_ready()
            self._enqueue_ready(process)
    
    def _prevent_starvation(self) -> None:
        """Boost priority of processes that have been waiting too long."""
        for pid, count in self._priority_counter.items():
            if count >= self.max_priority_boost_cycles:
                process = self._all_processes.get(pid)
                if process and process.state == ProcessState.READY:
                    self._ready_queue = [
                        (p, s, proc) for p, s, proc in self._ready_queue
                        if proc.pid != pid
                    ]
                    heapq.heapify(self._ready_queue)
                    
                    old_priority = process.priority
                    process.priority = min(10, process.priority + 1)
                    self._enqueue_ready(process)
                    self._priority_counter[pid] = 0
                    self.stats.starvation_preventions += 1
        
        for pid in self._priority_counter:
            self._priority_counter[pid] += 1
    
    def get_process(self, pid: str) -> Optional[Process]:
        """Get a process by PID."""
        return self._all_processes.get(pid)
    
    def get_current_process(self) -> Optional[Process]:
        """Get the currently running process."""
        return self._current_process
    
    def get_all_processes(self) -> list[Process]:
        """Get all processes in the scheduler."""
        return list(self._all_processes.values())
    
    def get_ready_count(self) -> int:
        """Get the number of ready processes."""
        return len([p for p in self._all_processes.values() if p.state == ProcessState.READY])
    
    def get_waiting_count(self) -> int:
        """Get the number of waiting processes."""
        return len(self._waiting_queue)
    
    def get_sleeping_count(self) -> int:
        """Get the number of sleeping processes."""
        return len(self._sleeping_queue)
    
    def get_status_report(self) -> dict[str, Any]:
        """Generate a status report for the scheduler."""
        state_counts = {}
        for state in ProcessState:
            state_counts[state.value] = sum(
                1 for p in self._all_processes.values() if p.state == state
            )
        
        return {
            "total_processes": len(self._all_processes),
            "processes_by_state": state_counts,
            "current_process": self._current_process.pid if self._current_process else None,
            "ready_queue_size": len(self._ready_queue),
            "waiting_queue_size": len(self._waiting_queue),
            "sleeping_queue_size": len(self._sleeping_queue),
            "total_scheduled": self.stats.total_scheduled,
            "context_switches": self.stats.context_switches,
            "idle_cycles": self.stats.idle_cycles,
            "starvation_preventions": self.stats.starvation_preventions
        }
