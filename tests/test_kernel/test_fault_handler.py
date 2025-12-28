"""Tests for FaultHandler class."""

import pytest
from datetime import datetime
from src.kernel.fault_handler import (
    FaultHandler, FaultType, RecoveryStrategy, FaultRecord
)


class TestFaultHandler:
    """Test cases for FaultHandler class."""
    
    def test_fault_handler_creation(self):
        """Test fault handler creation with defaults."""
        handler = FaultHandler()
        
        assert handler.max_retries == 3
        assert handler.stats.faults_detected == 0
    
    def test_detect_fault(self):
        """Test detecting a fault."""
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
        """Test detecting multiple faults."""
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
        """Test recovery with retry strategy."""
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
        """Test recovery with terminate strategy."""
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
        """Test automatic strategy selection."""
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
        """Test registering custom recovery handler."""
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
        """Test getting fault history."""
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
        """Test getting recent faults."""
        handler = FaultHandler()
        
        for i in range(10):
            handler.detect_fault(FaultType.UNKNOWN, "Test", f"Error {i}")
        
        recent = handler.get_recent_faults(5)
        assert len(recent) == 5
    
    def test_get_unrecovered_faults(self):
        """Test getting unrecovered faults."""
        handler = FaultHandler()
        
        f1 = handler.detect_fault(FaultType.CPU_SILENT_FAILURE, "CPU", "Error 1")
        f2 = handler.detect_fault(FaultType.MEMORY_CORRUPTION, "Memory", "Error 2")
        
        handler.attempt_recovery(f1)
        
        unrecovered = handler.get_unrecovered_faults()
        assert len(unrecovered) == 1
        assert unrecovered[0] == f2
    
    def test_get_fault_rate(self):
        """Test getting fault counts by type."""
        handler = FaultHandler()
        
        handler.detect_fault(FaultType.CPU_SILENT_FAILURE, "CPU", "1")
        handler.detect_fault(FaultType.CPU_SILENT_FAILURE, "CPU", "2")
        handler.detect_fault(FaultType.MEMORY_CORRUPTION, "Memory", "3")
        
        rates = handler.get_fault_rate()
        
        assert rates[FaultType.CPU_SILENT_FAILURE] == 2
        assert rates[FaultType.MEMORY_CORRUPTION] == 1
    
    def test_clear_history(self):
        """Test clearing fault history."""
        handler = FaultHandler()
        
        for i in range(5):
            handler.detect_fault(FaultType.UNKNOWN, "Test", f"Error {i}")
        
        handler.clear_history()
        
        assert len(handler._fault_history) == 0
    
    def test_get_status_report(self):
        """Test status report generation."""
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
        """Test that history is limited to max size."""
        handler = FaultHandler(max_fault_history=10)
        
        for i in range(20):
            handler.detect_fault(FaultType.UNKNOWN, "Test", f"Error {i}")
        
        assert len(handler._fault_history) == 10


class TestFaultRecord:
    """Test cases for FaultRecord."""
    
    def test_fault_record_creation(self):
        """Test creating a fault record."""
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
