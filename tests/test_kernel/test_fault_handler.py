"""Tests for FaultHandler class."""

import pytest
from datetime import datetime
from src.kernel.fault_handler import (
    FaultHandler, FaultType, RecoveryStrategy, FaultRecord
)


class TestFaultHandler:
    """Test cases for FaultHandler class."""
    
    def test_fault_handler_creation(self):
        """Test fault handler creation with defaults.
        
        Verifies that a newly created FaultHandler has the expected default
        configuration values including max_retries and initial fault count.
        """
        handler = FaultHandler()
        
        assert handler.max_retries == 3
        assert handler.stats.faults_detected == 0
    
    def test_detect_fault(self):
        """Test detecting a fault.
        
        Verifies that the fault handler correctly records fault information
        including type, component, description, and process PID, and updates
        the fault detection statistics.
        """
        handler = FaultHandler()
        
        record = handler.detect_fault(
            FaultType.CPU_SILENT_FAILURE,
            "CPU",
            "Instruction failed silently",
            "abc123"
        )
        
        assert record.fault_type == FaultType.CPU_SILENT_FAILURE
        assert record.component == "CPU"
        assert record.description == "Instruction failed silently"
        assert record.process_pid == "abc123"
        assert handler.stats.faults_detected == 1
    
    def test_detect_multiple_faults(self):
        """Test detecting multiple faults.
        
        Verifies that the fault handler correctly tracks multiple fault
        detections and maintains an accurate history of all detected faults.
        """
        handler = FaultHandler()
        
        for i in range(5):
            handler.detect_fault(
                FaultType.MEMORY_CORRUPTION,
                "Memory",
                f"Corruption {i}"
            )
        
        assert handler.stats.faults_detected == 5
        assert len(handler._fault_history) == 5
    
    def test_attempt_recovery_retry(self):
        """Test recovery with retry strategy.
        
        Verifies that attempting recovery with the RETRY strategy succeeds,
        marks the fault as recovered, and increments the retry counter.
        """
        handler = FaultHandler()
        record = handler.detect_fault(
            FaultType.CPU_SILENT_FAILURE,
            "CPU",
            "Test failure"
        )
        
        success = handler.attempt_recovery(record, RecoveryStrategy.RETRY)
        
        assert success == True
        assert record.recovered == True
        assert record.recovery_strategy == RecoveryStrategy.RETRY
        assert handler.stats.retries_attempted == 1
    
    def test_attempt_recovery_terminate(self):
        """Test recovery with terminate strategy.
        
        Verifies that attempting recovery with the TERMINATE strategy returns
        failure and increments the process termination counter.
        """
        handler = FaultHandler()
        record = handler.detect_fault(
            FaultType.MEMORY_ADDRESS_ERROR,
            "Memory",
            "Invalid address"
        )
        
        success = handler.attempt_recovery(record, RecoveryStrategy.TERMINATE)
        
        assert success == False
        assert handler.stats.processes_terminated == 1
    
    def test_attempt_recovery_auto_select_strategy(self):
        """Test automatic strategy selection.
        
        Verifies that when no recovery strategy is specified, the fault handler
        automatically selects an appropriate strategy based on the fault type:
        RETRY for CPU faults, ROLLBACK for memory faults, and IGNORE for clock
        anomalies.
        """
        handler = FaultHandler()
        
        cpu_fault = handler.detect_fault(
            FaultType.CPU_SILENT_FAILURE,
            "CPU",
            "CPU error"
        )
        handler.attempt_recovery(cpu_fault)
        assert cpu_fault.recovery_strategy == RecoveryStrategy.RETRY
        
        mem_fault = handler.detect_fault(
            FaultType.MEMORY_CORRUPTION,
            "Memory",
            "Memory error"
        )
        handler.attempt_recovery(mem_fault)
        assert mem_fault.recovery_strategy == RecoveryStrategy.ROLLBACK
        
        clock_fault = handler.detect_fault(
            FaultType.CLOCK_ANOMALY,
            "Clock",
            "Clock error"
        )
        handler.attempt_recovery(clock_fault)
        assert clock_fault.recovery_strategy == RecoveryStrategy.IGNORE
    
    def test_custom_recovery_handler(self):
        """Test registering custom recovery handler.
        
        Verifies that custom recovery handlers can be registered for specific
        fault types and are correctly invoked when recovery is attempted for
        matching faults.
        """
        handler = FaultHandler()
        
        custom_called = [False]
        
        def custom_handler(record: FaultRecord) -> bool:
            custom_called[0] = True
            return True
        
        handler.register_recovery_handler(FaultType.CPU_CORRUPTION, custom_handler)
        
        record = handler.detect_fault(
            FaultType.CPU_CORRUPTION,
            "CPU",
            "Corruption"
        )
        handler.attempt_recovery(record)
        
        assert custom_called[0] == True
        assert record.recovered == True
    
    def test_get_fault_history(self):
        """Test getting fault history.
        
        Verifies that fault history can be retrieved with optional filtering
        by fault type or component name.
        """
        handler = FaultHandler()
        
        handler.detect_fault(FaultType.CPU_SILENT_FAILURE, "CPU", "Error 1")
        handler.detect_fault(FaultType.MEMORY_CORRUPTION, "Memory", "Error 2")
        handler.detect_fault(FaultType.CPU_SILENT_FAILURE, "CPU", "Error 3")
        
        all_faults = handler.get_fault_history()
        assert len(all_faults) == 3
        
        cpu_faults = handler.get_fault_history(fault_type=FaultType.CPU_SILENT_FAILURE)
        assert len(cpu_faults) == 2
        
        mem_faults = handler.get_fault_history(component="Memory")
        assert len(mem_faults) == 1
    
    def test_get_recent_faults(self):
        """Test getting recent faults.
        
        Verifies that the most recent faults can be retrieved up to a
        specified limit.
        """
        handler = FaultHandler()
        
        for i in range(10):
            handler.detect_fault(FaultType.UNKNOWN, "Test", f"Error {i}")
        
        recent = handler.get_recent_faults(5)
        assert len(recent) == 5
    
    def test_get_unrecovered_faults(self):
        """Test getting unrecovered faults.
        
        Verifies that faults which have not been successfully recovered can
        be retrieved separately from those that have been recovered.
        """
        handler = FaultHandler()
        
        f1 = handler.detect_fault(FaultType.CPU_SILENT_FAILURE, "CPU", "Error 1")
        f2 = handler.detect_fault(FaultType.MEMORY_CORRUPTION, "Memory", "Error 2")
        
        handler.attempt_recovery(f1)
        
        unrecovered = handler.get_unrecovered_faults()
        assert len(unrecovered) == 1
        assert unrecovered[0] == f2
    
    def test_get_fault_rate(self):
        """Test getting fault counts by type.
        
        Verifies that the fault handler correctly tracks and reports the
        number of faults detected for each fault type.
        """
        handler = FaultHandler()
        
        handler.detect_fault(FaultType.CPU_SILENT_FAILURE, "CPU", "1")
        handler.detect_fault(FaultType.CPU_SILENT_FAILURE, "CPU", "2")
        handler.detect_fault(FaultType.MEMORY_CORRUPTION, "Memory", "3")
        
        rates = handler.get_fault_rate()
        
        assert rates[FaultType.CPU_SILENT_FAILURE] == 2
        assert rates[FaultType.MEMORY_CORRUPTION] == 1
    
    def test_clear_history(self):
        """Test clearing fault history.
        
        Verifies that the fault history can be cleared, removing all
        previously recorded fault records.
        """
        handler = FaultHandler()
        
        for i in range(5):
            handler.detect_fault(FaultType.UNKNOWN, "Test", f"Error {i}")
        
        handler.clear_history()
        
        assert len(handler._fault_history) == 0
    
    def test_get_status_report(self):
        """Test status report generation.
        
        Verifies that the status report includes key metrics such as total
        faults detected, faults recovered, recovery rate, and breakdown by
        fault type.
        """
        handler = FaultHandler()
        
        f1 = handler.detect_fault(FaultType.CPU_SILENT_FAILURE, "CPU", "1")
        f2 = handler.detect_fault(FaultType.MEMORY_CORRUPTION, "Memory", "2")
        handler.attempt_recovery(f1)
        
        report = handler.get_status_report()
        
        assert report["faults_detected"] == 2
        assert report["faults_recovered"] == 1
        assert "recovery_rate" in report
        assert "faults_by_type" in report
    
    def test_history_limit(self):
        """Test that history is limited to max size.
        
        Verifies that the fault history respects the configured maximum size
        limit and discards older entries when the limit is exceeded.
        """
        handler = FaultHandler(max_fault_history=10)
        
        for i in range(20):
            handler.detect_fault(FaultType.UNKNOWN, "Test", f"Error {i}")
        
        assert len(handler._fault_history) == 10


class TestFaultRecord:
    """Test cases for FaultRecord."""
    
    def test_fault_record_creation(self):
        """Test creating a fault record.
        
        Verifies that a FaultRecord is correctly initialized with the provided
        fault type, timestamp, component, and description, and has appropriate
        default values for recovered status and recovery strategy.
        """
        record = FaultRecord(
            fault_type=FaultType.CPU_CORRUPTION,
            timestamp=datetime.now(),
            component="CPU",
            description="Test corruption"
        )
        
        assert record.fault_type == FaultType.CPU_CORRUPTION
        assert record.component == "CPU"
        assert record.recovered == False
        assert record.recovery_strategy is None
