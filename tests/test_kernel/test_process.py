"""Tests for Process class."""

import pytest
from src.kernel.process import Process, ProcessState, ProcessContext, ProcessStats


class TestProcess:
    """Test cases for Process class."""
    
    def test_process_creation(self):
        """Test basic process creation.

        Verifies that a Process is created with the correct name, task,
        arguments, initial state, and default priority.
        """
        def task(x):
            return x * 2
        
        p = Process(name="test", task=task, args=(5,))
        
        assert p.name == "test"
        assert p.task == task
        assert p.args == (5,)
        assert p.state == ProcessState.CREATED
        assert p.priority == 5
    
    def test_process_creation_with_kwargs(self):
        """Test process creation with keyword arguments.

        Verifies that a Process correctly stores keyword arguments
        passed during construction.
        """
        def task(a, b=10):
            return a + b
        
        p = Process(name="test", task=task, args=(5,), kwargs={"b": 20})
        
        assert p.kwargs == {"b": 20}
    
    def test_process_priority_bounds(self):
        """Test priority is clamped to valid range.

        Verifies that priority values below minimum are clamped to 1
        and values above maximum are clamped to 10.
        """
        p1 = Process(name="low", task=lambda: None, priority=0)
        p2 = Process(name="high", task=lambda: None, priority=15)
        
        assert p1.priority == 1
        assert p2.priority == 10
    
    def test_process_pid_generation(self):
        """Test that PIDs are generated and unique.

        Verifies that each Process receives an 8-character unique PID
        that differs from other processes.
        """
        p1 = Process(name="task1", task=lambda: None)
        p2 = Process(name="task2", task=lambda: None)
        
        assert len(p1.pid) == 8
        assert len(p2.pid) == 8
        assert p1.pid != p2.pid
    
    def test_set_ready(self):
        """Test transitioning to ready state.

        Verifies that a newly created process can transition
        from CREATED to READY state.
        """
        p = Process(name="test", task=lambda: None)
        assert p.state == ProcessState.CREATED
        
        p.set_ready()
        assert p.state == ProcessState.READY
    
    def test_set_running(self):
        """Test transitioning to running state.

        Verifies that a READY process can transition to RUNNING
        and that the context switch counter is incremented.
        """
        p = Process(name="test", task=lambda: None)
        p.set_ready()
        p.set_running()
        
        assert p.state == ProcessState.RUNNING
        assert p.stats.context_switches == 1
    
    def test_set_running_from_created_fails(self):
        """Test cannot go directly from created to running.

        Verifies that attempting to set a CREATED process to RUNNING
        without first setting it to READY has no effect.
        """
        p = Process(name="test", task=lambda: None)
        p.set_running()  # Should not change state
        
        assert p.state == ProcessState.CREATED
    
    def test_set_waiting(self):
        """Test transitioning to waiting state.

        Verifies that a RUNNING process can transition to WAITING state.
        """
        p = Process(name="test", task=lambda: None)
        p.set_ready()
        p.set_running()
        p.set_waiting()
        
        assert p.state == ProcessState.WAITING
    
    def test_set_sleeping(self):
        """Test transitioning to sleeping state.

        Verifies that a RUNNING process can transition to SLEEPING state.
        """
        p = Process(name="test", task=lambda: None)
        p.set_ready()
        p.set_running()
        p.set_sleeping()
        
        assert p.state == ProcessState.SLEEPING
    
    def test_set_terminated(self):
        """Test terminating process with return value.

        Verifies that a process can be terminated and that the
        return value is stored in the process context.
        """
        p = Process(name="test", task=lambda: None)
        p.set_terminated(return_value=42)
        
        assert p.state == ProcessState.TERMINATED
        assert p.context.return_value == 42
    
    def test_set_faulted(self):
        """Test marking process as faulted.

        Verifies that a process can be marked as FAULTED with an error
        message and that the fault counter is incremented.
        """
        p = Process(name="test", task=lambda: None)
        p.set_faulted("CPU failure")
        
        assert p.state == ProcessState.FAULTED
        assert p.context.error == "CPU failure"
        assert p.stats.faults_encountered == 1
    
    def test_recover_from_fault(self):
        """Test recovering from faulted state.

        Verifies that a FAULTED process can recover to READY state,
        clears the error, and increments the recovery counter.
        """
        p = Process(name="test", task=lambda: None)
        p.set_faulted("error")
        
        result = p.recover_from_fault()
        
        assert result == True
        assert p.state == ProcessState.READY
        assert p.context.error is None
        assert p.stats.faults_recovered == 1
    
    def test_recover_from_non_faulted_fails(self):
        """Test recovery fails if not faulted.

        Verifies that attempting to recover a non-FAULTED process
        returns False and has no effect.
        """
        p = Process(name="test", task=lambda: None)
        
        result = p.recover_from_fault()
        
        assert result == False
    
    def test_memory_allocation_tracking(self):
        """Test memory allocation tracking.

        Verifies that memory allocations are tracked correctly
        and that total memory is calculated as the sum of all allocations.
        """
        p = Process(name="test", task=lambda: None)
        
        p.add_memory_allocation(100, 50)
        p.add_memory_allocation(200, 30)
        
        assert len(p.memory_allocations) == 2
        assert p.get_total_memory() == 80
    
    def test_memory_allocation_removal(self):
        """Test removing memory allocation.

        Verifies that a memory allocation can be removed by address
        and returns the address-size tuple of the removed allocation.
        """
        p = Process(name="test", task=lambda: None)
        p.add_memory_allocation(100, 50)
        p.add_memory_allocation(200, 30)
        
        removed = p.remove_memory_allocation(100)
        
        assert removed == (100, 50)
        assert len(p.memory_allocations) == 1
        assert p.get_total_memory() == 30
    
    def test_memory_allocation_removal_not_found(self):
        """Test removing non-existent allocation.

        Verifies that attempting to remove a non-existent memory
        allocation returns None.
        """
        p = Process(name="test", task=lambda: None)
        
        result = p.remove_memory_allocation(999)
        
        assert result is None
    
    def test_is_runnable(self):
        """Test is_runnable check.

        Verifies that is_runnable returns True only for processes
        in READY or RUNNING states, and False otherwise.
        """
        p = Process(name="test", task=lambda: None)
        
        assert p.is_runnable() == False  # CREATED
        
        p.set_ready()
        assert p.is_runnable() == True
        
        p.set_running()
        assert p.is_runnable() == True
        
        p.set_terminated()
        assert p.is_runnable() == False
    
    def test_is_alive(self):
        """Test is_alive check.

        Verifies that is_alive returns True for active processes
        and False for TERMINATED or FAULTED processes.
        """
        p = Process(name="test", task=lambda: None)
        
        assert p.is_alive() == True
        
        p.set_terminated()
        assert p.is_alive() == False
        
        p2 = Process(name="test2", task=lambda: None)
        p2.set_faulted("error")
        assert p2.is_alive() == False
    
    def test_get_status_report(self):
        """Test status report generation.

        Verifies that get_status_report returns a dictionary containing
        the process's PID, name, state, priority, and statistics.
        """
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
        """Test parent-child process relationships.

        Verifies that processes can establish parent-child relationships
        via parent_pid and children_pids attributes.
        """
        parent = Process(name="parent", task=lambda: None)
        child = Process(name="child", task=lambda: None, parent_pid=parent.pid)
        
        parent.children_pids.append(child.pid)
        
        assert child.parent_pid == parent.pid
        assert child.pid in parent.children_pids


class TestProcessContext:
    """Test cases for ProcessContext."""
    
    def test_context_default_values(self):
        """Test context has correct defaults.

        Verifies that a new ProcessContext is initialized with
        zeroed instruction pointer, empty registers, empty stack,
        and no return value or error.
        """
        ctx = ProcessContext()
        
        assert ctx.instruction_pointer == 0
        assert ctx.registers == {}
        assert ctx.stack == []
        assert ctx.return_value is None
        assert ctx.error is None


class TestProcessStats:
    """Test cases for ProcessStats."""
    
    def test_stats_default_values(self):
        """Test stats have correct defaults.

        Verifies that a new ProcessStats is initialized with all
        counters and time values set to zero.
        """
        stats = ProcessStats()
        
        assert stats.instructions_executed == 0
        assert stats.faults_encountered == 0
        assert stats.faults_recovered == 0
        assert stats.cpu_time == 0.0
        assert stats.wait_time == 0.0
        assert stats.context_switches == 0
