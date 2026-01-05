"""Tests for HardwareManager."""

import pytest
from src.hardware import HardwareManager, UnreliableCPU, CorruptibleMemory, DriftingClock


class TestHardwareManager:
    """Test cases for HardwareManager class."""
    
    def test_hardware_manager_creation(self):
        """Test hardware manager is created with all components.

        Verifies that a new HardwareManager instance contains properly
        initialized CPU, Memory, and Clock components of the expected types.
        """
        hw = HardwareManager()
        
        assert isinstance(hw.cpu, UnreliableCPU)
        assert isinstance(hw.memory, CorruptibleMemory)
        assert isinstance(hw.clock, DriftingClock)
    
    def test_set_seed_all_components(self):
        """Test setting seed affects all components.

        Verifies that setting the same seed on two HardwareManager instances
        produces deterministic and reproducible behavior across all components.
        """
        hw1 = HardwareManager()
        hw1.set_seed(42)
        
        hw2 = HardwareManager()
        hw2.set_seed(42)
        
        hw1.cpu.failure_rate = 0.5
        hw2.cpu.failure_rate = 0.5
        
        results1 = [hw1.cpu.execute(lambda: 1)[0] for _ in range(10)]
        results2 = [hw2.cpu.execute(lambda: 1)[0] for _ in range(10)]
        
        assert results1 == results2
    
    def test_get_full_health_report(self):
        """Test comprehensive health report.

        Verifies that the health report contains all expected sections
        including overall status, individual component reports, and summary.
        """
        hw = HardwareManager()
        
        hw.cpu.stats.instructions_executed = 100
        hw.memory.stats.reads = 50
        hw.clock.stats.time_queries = 25
        
        report = hw.get_full_health_report()
        
        assert "overall_status" in report
        assert "cpu" in report
        assert "memory" in report
        assert "clock" in report
        assert "summary" in report
    
    def test_reset_all_stats(self):
        """Test resetting all component stats.

        Verifies that calling reset_all_stats() zeroes out the statistics
        counters for CPU, Memory, and Clock components.
        """
        hw = HardwareManager()
        
        hw.cpu.stats.instructions_executed = 100
        hw.memory.stats.reads = 50
        hw.clock.stats.time_queries = 25
        
        hw.reset_all_stats()
        
        assert hw.cpu.stats.instructions_executed == 0
        assert hw.memory.stats.reads == 0
        assert hw.clock.stats.time_queries == 0
    
    def test_recalibrate_clock(self):
        """Test clock recalibration through manager.

        Verifies that recalibrate_clock() resets the accumulated drift
        on the clock component back to zero.
        """
        hw = HardwareManager()
        hw.clock._accumulated_drift = 100.0
        
        hw.recalibrate_clock()
        
        assert hw.clock._accumulated_drift == 0.0
    
    def test_clear_memory(self):
        """Test memory clearing through manager.

        Verifies that clear_memory() removes all stored data from the
        memory component, causing subsequent reads to return None.
        """
        hw = HardwareManager()
        hw.memory.corruption_rate = 0.0
        
        hw.memory.write(0, "data")
        hw.clear_memory()
        
        _, value, _ = hw.memory.read(0)
        assert value is None
