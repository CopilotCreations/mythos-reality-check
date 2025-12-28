"""Tests for HardwareManager."""

import pytest
from src.hardware import HardwareManager, UnreliableCPU, CorruptibleMemory, DriftingClock


class TestHardwareManager:
    """Test cases for HardwareManager class."""
    
    def test_hardware_manager_creation(self):
        """Test hardware manager is created with all components."""
        hw = HardwareManager()
        
        assert isinstance(hw.cpu, UnreliableCPU)
        assert isinstance(hw.memory, CorruptibleMemory)
        assert isinstance(hw.clock, DriftingClock)
    
    def test_set_seed_all_components(self):
        """Test setting seed affects all components."""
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
        """Test comprehensive health report."""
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
        """Test resetting all component stats."""
        hw = HardwareManager()
        
        hw.cpu.stats.instructions_executed = 100
        hw.memory.stats.reads = 50
        hw.clock.stats.time_queries = 25
        
        hw.reset_all_stats()
        
        assert hw.cpu.stats.instructions_executed == 0
        assert hw.memory.stats.reads == 0
        assert hw.clock.stats.time_queries == 0
    
    def test_recalibrate_clock(self):
        """Test clock recalibration through manager."""
        hw = HardwareManager()
        hw.clock._accumulated_drift = 100.0
        
        hw.recalibrate_clock()
        
        assert hw.clock._accumulated_drift == 0.0
    
    def test_clear_memory(self):
        """Test memory clearing through manager."""
        hw = HardwareManager()
        hw.memory.corruption_rate = 0.0
        
        hw.memory.write(0, "data")
        hw.clear_memory()
        
        _, value, _ = hw.memory.read(0)
        assert value is None
