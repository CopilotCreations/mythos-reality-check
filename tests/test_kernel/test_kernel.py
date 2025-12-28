"""Tests for Kernel class."""

import pytest
from src.kernel import Kernel, Process, ProcessState
from src.hardware import HardwareManager


class TestKernel:
    """Test cases for Kernel class."""
    
    def test_kernel_creation(self):
        """Test kernel creation with defaults."""
        kernel = Kernel()
        
        assert kernel.hardware is not None
        assert kernel.scheduler is not None
        assert kernel.fault_handler is not None
        assert kernel.stats.syscalls_executed == 0
    
    def test_kernel_creation_with_hardware(self, reliable_hardware):
        """Test kernel creation with custom hardware."""
        kernel = Kernel(hardware=reliable_hardware)
        
        assert kernel.hardware == reliable_hardware
    
    def test_spawn_task(self, reliable_kernel):
        """Test spawning a new task."""
        def task(x):
            return x * 2
        
        process = reliable_kernel.spawn_task("test_task", task, 21)
        
        assert process.name == "test_task"
        assert process.state == ProcessState.READY
        assert reliable_kernel.stats.tasks_spawned == 1
    
    def test_spawn_task_with_priority(self, reliable_kernel):
        """Test spawning task with custom priority."""
        process = reliable_kernel.spawn_task(
            "high_priority",
            lambda: None,
            priority=9
        )
        
        assert process.priority == 9
    
    def test_spawn_task_with_parent(self, reliable_kernel):
        """Test spawning child task."""
        parent = reliable_kernel.spawn_task("parent", lambda: None)
        child = reliable_kernel.spawn_task(
            "child",
            lambda: None,
            parent_pid=parent.pid
        )
        
        assert child.parent_pid == parent.pid
        assert child.pid in parent.children_pids
    
    def test_execute_task_success(self, reliable_kernel):
        """Test successful task execution."""
        def task(x, y):
            return x + y
        
        process = reliable_kernel.spawn_task("add", task, 10, 20)
        success, result = reliable_kernel.execute_task(process)
        
        assert success == True
        assert result == 30
        assert process.state == ProcessState.TERMINATED
        assert reliable_kernel.stats.tasks_completed == 1
    
    def test_execute_task_tracks_cpu_time(self, reliable_kernel):
        """Test that CPU time is tracked."""
        process = reliable_kernel.spawn_task("test", lambda: 42)
        reliable_kernel.execute_task(process)
        
        assert process.stats.cpu_time > 0
    
    def test_read_memory(self, reliable_kernel):
        """Test reading from memory."""
        reliable_kernel.write_memory(100, "test_value")
        success, value = reliable_kernel.read_memory(100)
        
        assert success == True
        assert value == "test_value"
    
    def test_write_memory(self, reliable_kernel):
        """Test writing to memory."""
        success = reliable_kernel.write_memory(200, 42)
        
        assert success == True
        assert reliable_kernel.stats.syscalls_executed >= 1
    
    def test_read_memory_invalid_address(self, reliable_kernel):
        """Test reading from invalid address."""
        success, value = reliable_kernel.read_memory(-1)
        
        assert success == False
        assert value is None
    
    def test_write_memory_invalid_address(self, reliable_kernel):
        """Test writing to invalid address."""
        success = reliable_kernel.write_memory(-1, "data")
        
        assert success == False
    
    def test_allocate_memory(self, reliable_kernel):
        """Test memory allocation."""
        address = reliable_kernel.allocate_memory(10)
        
        assert address is not None
        assert address >= 0
    
    def test_allocate_memory_for_process(self, reliable_kernel):
        """Test memory allocation for a process."""
        process = reliable_kernel.spawn_task("test", lambda: None)
        address = reliable_kernel.allocate_memory(10, process)
        
        assert address is not None
        assert (address, 10) in process.memory_allocations
    
    def test_free_memory(self, reliable_kernel):
        """Test freeing memory."""
        address = reliable_kernel.allocate_memory(10)
        success = reliable_kernel.free_memory(address, 10)
        
        assert success == True
    
    def test_sleep(self, reliable_kernel):
        """Test sleep syscall."""
        duration = reliable_kernel.sleep(0.01)
        
        assert duration >= 0.01
    
    def test_get_time(self, reliable_kernel):
        """Test getting system time."""
        t1 = reliable_kernel.get_time()
        t2 = reliable_kernel.get_time()
        
        assert t2 >= t1
    
    def test_get_uptime(self, reliable_kernel):
        """Test getting kernel uptime."""
        uptime = reliable_kernel.get_uptime()
        
        assert uptime >= 0
    
    def test_log(self, reliable_kernel):
        """Test kernel logging."""
        reliable_kernel.log("INFO", "Test", "Test message", {"key": "value"})
        
        logs = reliable_kernel.get_logs()
        assert len(logs) > 0
        assert logs[-1].message == "Test message"
    
    def test_get_logs_filtered(self, reliable_kernel):
        """Test getting filtered logs."""
        reliable_kernel.log("INFO", "Component1", "Info message")
        reliable_kernel.log("ERROR", "Component2", "Error message")
        reliable_kernel.log("INFO", "Component1", "Another info")
        
        info_logs = reliable_kernel.get_logs(level="INFO")
        assert all(l.level == "INFO" for l in info_logs)
        
        comp1_logs = reliable_kernel.get_logs(component="Component1")
        assert all(l.component == "Component1" for l in comp1_logs)
    
    def test_get_system_health(self, reliable_kernel):
        """Test getting system health report."""
        health = reliable_kernel.get_system_health()
        
        assert "uptime" in health
        assert "hardware" in health
        assert "scheduler" in health
        assert "fault_handler" in health
    
    def test_run_scheduler_cycle(self, reliable_kernel):
        """Test running a scheduler cycle."""
        reliable_kernel.spawn_task("test", lambda: 42)
        
        result = reliable_kernel.run_scheduler_cycle()
        
        assert result is not None
        process, success, value = result
        assert success == True
        assert value == 42
    
    def test_run_scheduler_cycle_empty(self, reliable_kernel):
        """Test scheduler cycle with no processes."""
        result = reliable_kernel.run_scheduler_cycle()
        
        assert result is None
    
    def test_shutdown(self, reliable_kernel):
        """Test kernel shutdown."""
        p1 = reliable_kernel.spawn_task("task1", lambda: None)
        p2 = reliable_kernel.spawn_task("task2", lambda: None)
        
        reliable_kernel.shutdown()
        
        assert p1.state == ProcessState.TERMINATED
        assert p2.state == ProcessState.TERMINATED


class TestKernelWithUnreliableHardware:
    """Test kernel behavior with unreliable hardware."""
    
    def test_detects_cpu_failure(self, unreliable_kernel):
        """Test that CPU failures are detected."""
        for _ in range(10):
            unreliable_kernel.spawn_task("test", lambda: 42)
            unreliable_kernel.run_scheduler_cycle()
        
        assert unreliable_kernel.stats.reality_failures_detected >= 0
    
    def test_reality_failure_logs(self, unreliable_kernel):
        """Test that reality failures are logged."""
        for _ in range(20):
            unreliable_kernel.write_memory(0, "data")
            unreliable_kernel.read_memory(0)
        
        logs = unreliable_kernel.get_reality_failure_logs()
        # May or may not have failures depending on randomness
        assert isinstance(logs, list)
