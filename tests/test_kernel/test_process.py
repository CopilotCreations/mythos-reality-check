"""Tests for Process class."""

import pytest
from src.kernel.process import Process, ProcessState, ProcessContext, ProcessStats


class TestProcess:
    """Test cases for Process class."""
    
    def test_process_creation(self):
        """Test basic process creation."""
        def task(x):
            return x * 2
        
        p = Process(name="test", task=task, args=(5,))
        
        assert p.name == "test"
        assert p.task == task
        assert p.args == (5,)
        assert p.state == ProcessState.CREATED
        assert p.priority == 5
    
    def test_process_creation_with_kwargs(self):
        """Test process creation with keyword arguments."""
        def task(a, b=10):
            return a + b
        
        p = Process(name="test", task=task, args=(5,), kwargs={"b": 20})
        
        assert p.kwargs == {"b": 20}
    
    def test_process_priority_bounds(self):
        """Test priority is clamped to valid range."""
        p1 = Process(name="low", task=lambda: None, priority=0)
        p2 = Process(name="high", task=lambda: None, priority=15)
        
        assert p1.priority == 1
        assert p2.priority == 10
    
    def test_process_pid_generation(self):
        """Test that PIDs are generated and unique."""
        p1 = Process(name="task1", task=lambda: None)
        p2 = Process(name="task2", task=lambda: None)
        
        assert len(p1.pid) == 8
        assert len(p2.pid) == 8
        assert p1.pid != p2.pid
    
    def test_set_ready(self):
        """Test transitioning to ready state."""
        p = Process(name="test", task=lambda: None)
        assert p.state == ProcessState.CREATED
        
        p.set_ready()
        assert p.state == ProcessState.READY
    
    def test_set_running(self):
        """Test transitioning to running state."""
        p = Process(name="test", task=lambda: None)
        p.set_ready()
        p.set_running()
        
        assert p.state == ProcessState.RUNNING
        assert p.stats.context_switches == 1
    
    def test_set_running_from_created_fails(self):
        """Test cannot go directly from created to running."""
        p = Process(name="test", task=lambda: None)
        p.set_running()  # Should not change state
        
        assert p.state == ProcessState.CREATED
    
    def test_set_waiting(self):
        """Test transitioning to waiting state."""
        p = Process(name="test", task=lambda: None)
        p.set_ready()
        p.set_running()
        p.set_waiting()
        
        assert p.state == ProcessState.WAITING
    
    def test_set_sleeping(self):
        """Test transitioning to sleeping state."""
        p = Process(name="test", task=lambda: None)
        p.set_ready()
        p.set_running()
        p.set_sleeping()
        
        assert p.state == ProcessState.SLEEPING
    
    def test_set_terminated(self):
        """Test terminating process with return value."""
        p = Process(name="test", task=lambda: None)
        p.set_terminated(return_value=42)
        
        assert p.state == ProcessState.TERMINATED
        assert p.context.return_value == 42
    
    def test_set_faulted(self):
        """Test marking process as faulted."""
        p = Process(name="test", task=lambda: None)
        p.set_faulted("CPU failure")
        
        assert p.state == ProcessState.FAULTED
        assert p.context.error == "CPU failure"
        assert p.stats.faults_encountered == 1
    
    def test_recover_from_fault(self):
        """Test recovering from faulted state."""
        p = Process(name="test", task=lambda: None)
        p.set_faulted("error")
        
        result = p.recover_from_fault()
        
        assert result == True
        assert p.state == ProcessState.READY
        assert p.context.error is None
        assert p.stats.faults_recovered == 1
    
    def test_recover_from_non_faulted_fails(self):
        """Test recovery fails if not faulted."""
        p = Process(name="test", task=lambda: None)
        
        result = p.recover_from_fault()
        
        assert result == False
    
    def test_memory_allocation_tracking(self):
        """Test memory allocation tracking."""
        p = Process(name="test", task=lambda: None)
        
        p.add_memory_allocation(100, 50)
        p.add_memory_allocation(200, 30)
        
        assert len(p.memory_allocations) == 2
        assert p.get_total_memory() == 80
    
    def test_memory_allocation_removal(self):
        """Test removing memory allocation."""
        p = Process(name="test", task=lambda: None)
        p.add_memory_allocation(100, 50)
        p.add_memory_allocation(200, 30)
        
        removed = p.remove_memory_allocation(100)
        
        assert removed == (100, 50)
        assert len(p.memory_allocations) == 1
        assert p.get_total_memory() == 30
    
    def test_memory_allocation_removal_not_found(self):
        """Test removing non-existent allocation."""
        p = Process(name="test", task=lambda: None)
        
        result = p.remove_memory_allocation(999)
        
        assert result is None
    
    def test_is_runnable(self):
        """Test is_runnable check."""
        p = Process(name="test", task=lambda: None)
        
        assert p.is_runnable() == False  # CREATED
        
        p.set_ready()
        assert p.is_runnable() == True
        
        p.set_running()
        assert p.is_runnable() == True
        
        p.set_terminated()
        assert p.is_runnable() == False
    
    def test_is_alive(self):
        """Test is_alive check."""
        p = Process(name="test", task=lambda: None)
        
        assert p.is_alive() == True
        
        p.set_terminated()
        assert p.is_alive() == False
        
        p2 = Process(name="test2", task=lambda: None)
        p2.set_faulted("error")
        assert p2.is_alive() == False
    
    def test_get_status_report(self):
        """Test status report generation."""
        p = Process(name="test_task", task=lambda: None, priority=7)
        p.stats.instructions_executed = 10
        p.stats.cpu_time = 0.5
        
        report = p.get_status_report()
        
        assert report["pid"] == p.pid
        assert report["name"] == "test_task"
        assert report["state"] == "created"
        assert report["priority"] == 7
        assert report["instructions_executed"] == 10
        assert report["cpu_time"] == 0.5
    
    def test_parent_child_relationship(self):
        """Test parent-child process relationships."""
        parent = Process(name="parent", task=lambda: None)
        child = Process(name="child", task=lambda: None, parent_pid=parent.pid)
        
        parent.children_pids.append(child.pid)
        
        assert child.parent_pid == parent.pid
        assert child.pid in parent.children_pids


class TestProcessContext:
    """Test cases for ProcessContext."""
    
    def test_context_default_values(self):
        """Test context has correct defaults."""
        ctx = ProcessContext()
        
        assert ctx.instruction_pointer == 0
        assert ctx.registers == {}
        assert ctx.stack == []
        assert ctx.return_value is None
        assert ctx.error is None


class TestProcessStats:
    """Test cases for ProcessStats."""
    
    def test_stats_default_values(self):
        """Test stats have correct defaults."""
        stats = ProcessStats()
        
        assert stats.instructions_executed == 0
        assert stats.faults_encountered == 0
        assert stats.faults_recovered == 0
        assert stats.cpu_time == 0.0
        assert stats.wait_time == 0.0
        assert stats.context_switches == 0
