"""Fault handler for error detection and recovery."""

from dataclasses import dataclass, field
from typing import Any, Callable, Optional
from enum import Enum
from datetime import datetime


class FaultType(Enum):
    """Types of faults that can occur in MythOS."""
    CPU_SILENT_FAILURE = "cpu_silent_failure"
    CPU_CORRUPTION = "cpu_corruption"
    MEMORY_CORRUPTION = "memory_corruption"
    MEMORY_ADDRESS_ERROR = "memory_address_error"
    CLOCK_ANOMALY = "clock_anomaly"
    PROCESS_FAULT = "process_fault"
    UNKNOWN = "unknown"


class RecoveryStrategy(Enum):
    """Strategies for recovering from faults."""
    RETRY = "retry"
    ROLLBACK = "rollback"
    RESTART_PROCESS = "restart_process"
    IGNORE = "ignore"
    TERMINATE = "terminate"


@dataclass
class FaultRecord:
    """Record of a detected fault."""
    fault_type: FaultType
    timestamp: datetime
    component: str
    description: str
    process_pid: Optional[str] = None
    recovered: bool = False
    recovery_strategy: Optional[RecoveryStrategy] = None
    recovery_details: Optional[str] = None


@dataclass
class FaultHandlerStats:
    """Statistics for fault handling."""
    faults_detected: int = 0
    faults_recovered: int = 0
    faults_unrecoverable: int = 0
    retries_attempted: int = 0
    processes_terminated: int = 0


@dataclass
class FaultHandler:
    """
    Fault detection and recovery system for MythOS.
    
    Monitors for hardware and software faults, logs them, and attempts
    recovery using various strategies.
    """
    max_retries: int = 3
    max_fault_history: int = 1000
    stats: FaultHandlerStats = field(default_factory=FaultHandlerStats)
    _fault_history: list[FaultRecord] = field(default_factory=list)
    _recovery_handlers: dict[FaultType, Callable[[FaultRecord], bool]] = field(
        default_factory=dict
    )
    
    def register_recovery_handler(
        self,
        fault_type: FaultType,
        handler: Callable[[FaultRecord], bool]
    ) -> None:
        """
        Register a custom recovery handler for a fault type.
        
        Args:
            fault_type: The type of fault to handle
            handler: Function that attempts recovery, returns True if successful
        """
        self._recovery_handlers[fault_type] = handler
    
    def detect_fault(
        self,
        fault_type: FaultType,
        component: str,
        description: str,
        process_pid: Optional[str] = None
    ) -> FaultRecord:
        """
        Record a detected fault.
        
        Args:
            fault_type: Type of fault detected
            component: Component where fault occurred
            description: Description of the fault
            process_pid: PID of affected process, if any
            
        Returns:
            The created fault record
        """
        record = FaultRecord(
            fault_type=fault_type,
            timestamp=datetime.now(),
            component=component,
            description=description,
            process_pid=process_pid
        )
        
        self._fault_history.append(record)
        self.stats.faults_detected += 1
        
        if len(self._fault_history) > self.max_fault_history:
            self._fault_history = self._fault_history[-self.max_fault_history:]
        
        return record
    
    def attempt_recovery(
        self,
        fault_record: FaultRecord,
        strategy: Optional[RecoveryStrategy] = None
    ) -> bool:
        """
        Attempt to recover from a fault.
        
        Args:
            fault_record: The fault to recover from
            strategy: Recovery strategy to use (auto-selected if None)
            
        Returns:
            True if recovery was successful
        """
        if strategy is None:
            strategy = self._select_recovery_strategy(fault_record)
        
        fault_record.recovery_strategy = strategy
        
        if fault_record.fault_type in self._recovery_handlers:
            try:
                success = self._recovery_handlers[fault_record.fault_type](fault_record)
                if success:
                    fault_record.recovered = True
                    fault_record.recovery_details = "Custom handler succeeded"
                    self.stats.faults_recovered += 1
                    return True
            except Exception as e:
                fault_record.recovery_details = f"Custom handler failed: {e}"
        
        success = self._execute_recovery_strategy(fault_record, strategy)
        
        if success:
            fault_record.recovered = True
            self.stats.faults_recovered += 1
        else:
            self.stats.faults_unrecoverable += 1
        
        return success
    
    def _select_recovery_strategy(self, fault_record: FaultRecord) -> RecoveryStrategy:
        """Select an appropriate recovery strategy based on fault type.
        
        Args:
            fault_record: The fault record to select a strategy for.
            
        Returns:
            The recommended recovery strategy for the fault type.
        """
        strategy_map = {
            FaultType.CPU_SILENT_FAILURE: RecoveryStrategy.RETRY,
            FaultType.CPU_CORRUPTION: RecoveryStrategy.RETRY,
            FaultType.MEMORY_CORRUPTION: RecoveryStrategy.ROLLBACK,
            FaultType.MEMORY_ADDRESS_ERROR: RecoveryStrategy.TERMINATE,
            FaultType.CLOCK_ANOMALY: RecoveryStrategy.IGNORE,
            FaultType.PROCESS_FAULT: RecoveryStrategy.RESTART_PROCESS,
            FaultType.UNKNOWN: RecoveryStrategy.RETRY,
        }
        return strategy_map.get(fault_record.fault_type, RecoveryStrategy.RETRY)
    
    def _execute_recovery_strategy(
        self,
        fault_record: FaultRecord,
        strategy: RecoveryStrategy
    ) -> bool:
        """Execute a recovery strategy.
        
        Args:
            fault_record: The fault record to recover from.
            strategy: The recovery strategy to execute.
            
        Returns:
            True if the strategy was executed successfully, False otherwise.
        """
        if strategy == RecoveryStrategy.RETRY:
            self.stats.retries_attempted += 1
            fault_record.recovery_details = "Marked for retry"
            return True
        
        elif strategy == RecoveryStrategy.ROLLBACK:
            fault_record.recovery_details = "State rollback requested"
            return True
        
        elif strategy == RecoveryStrategy.RESTART_PROCESS:
            fault_record.recovery_details = "Process restart requested"
            return True
        
        elif strategy == RecoveryStrategy.IGNORE:
            fault_record.recovery_details = "Fault ignored"
            return True
        
        elif strategy == RecoveryStrategy.TERMINATE:
            self.stats.processes_terminated += 1
            fault_record.recovery_details = "Process termination requested"
            return False
        
        return False
    
    def get_fault_history(
        self,
        fault_type: Optional[FaultType] = None,
        component: Optional[str] = None,
        limit: int = 100
    ) -> list[FaultRecord]:
        """
        Get fault history with optional filtering.
        
        Args:
            fault_type: Filter by fault type
            component: Filter by component
            limit: Maximum number of records to return
            
        Returns:
            List of fault records
        """
        records = self._fault_history
        
        if fault_type:
            records = [r for r in records if r.fault_type == fault_type]
        
        if component:
            records = [r for r in records if r.component == component]
        
        return records[-limit:]
    
    def get_recent_faults(self, count: int = 10) -> list[FaultRecord]:
        """Get the most recent faults.
        
        Args:
            count: Maximum number of recent faults to return.
            
        Returns:
            List of the most recent fault records.
        """
        return self._fault_history[-count:]
    
    def get_unrecovered_faults(self) -> list[FaultRecord]:
        """Get all faults that have not been recovered.
        
        Returns:
            List of fault records that remain unrecovered.
        """
        return [r for r in self._fault_history if not r.recovered]
    
    def get_fault_rate(self, component: Optional[str] = None) -> dict[FaultType, int]:
        """
        Get fault counts by type.
        
        Args:
            component: Filter by component
            
        Returns:
            Dictionary mapping fault types to counts
        """
        records = self._fault_history
        if component:
            records = [r for r in records if r.component == component]
        
        counts: dict[FaultType, int] = {}
        for record in records:
            counts[record.fault_type] = counts.get(record.fault_type, 0) + 1
        
        return counts
    
    def clear_history(self) -> None:
        """Clear fault history.
        
        Removes all fault records from the history.
        """
        self._fault_history.clear()
    
    def get_status_report(self) -> dict[str, Any]:
        """Generate a status report for the fault handler.
        
        Returns:
            Dictionary containing fault statistics including detection counts,
            recovery rates, and fault type breakdowns.
        """
        fault_counts = self.get_fault_rate()
        
        return {
            "faults_detected": self.stats.faults_detected,
            "faults_recovered": self.stats.faults_recovered,
            "faults_unrecoverable": self.stats.faults_unrecoverable,
            "recovery_rate": (
                self.stats.faults_recovered / self.stats.faults_detected
                if self.stats.faults_detected > 0 else 1.0
            ),
            "retries_attempted": self.stats.retries_attempted,
            "processes_terminated": self.stats.processes_terminated,
            "fault_history_size": len(self._fault_history),
            "faults_by_type": {k.value: v for k, v in fault_counts.items()},
            "unrecovered_count": len(self.get_unrecovered_faults())
        }
