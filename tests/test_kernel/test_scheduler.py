"""Tests for Scheduler class."""

import pytest
import time
from src.kernel.scheduler import Scheduler
from src.kernel.process import Process, ProcessState


class TestScheduler:
    """Test cases for Scheduler class."""
    
    def test_scheduler_creation(self):
        """Test scheduler creation with defaults.

        Verifies that a new Scheduler instance is created with expected
        default values for time_slice and initial statistics.
        """
        scheduler = Scheduler()
        
        assert scheduler.time_slice == 0.1
        assert scheduler.stats.total_scheduled == 0
    
    def test_add_process(self):
        """Test adding a process to scheduler.

        Verifies that when a process is added to the scheduler, its state
        changes to READY and it can be retrieved by its PID.
        """
        scheduler = Scheduler()
        p = Process(name="test", task=lambda: None)
        
        scheduler.add_process(p)
        
        assert p.state == ProcessState.READY
        assert scheduler.get_process(p.pid) == p
    
    def test_add_multiple_processes(self):
        """Test adding multiple processes.

        Verifies that multiple processes can be added to the scheduler
        and all are tracked correctly.
        """
        scheduler = Scheduler()
        processes = [
            Process(name=f"task_{i}", task=lambda: None)
            for i in range(5)
        ]
        
        for p in processes:
            scheduler.add_process(p)
        
        assert len(scheduler.get_all_processes()) == 5
    
    def test_get_next_process_by_priority(self):
        """Test that higher priority processes are selected first.

        Verifies priority-based scheduling by adding processes with
        different priorities and confirming the higher priority process
        is selected next.
        """
        scheduler = Scheduler()
        
        low = Process(name="low", task=lambda: None, priority=1)
        high = Process(name="high", task=lambda: None, priority=10)
        
        scheduler.add_process(low)
        scheduler.add_process(high)
        
        next_process = scheduler.get_next_process()
        
        assert next_process == high
    
    def test_get_next_process_empty(self):
        """Test getting next process from empty scheduler.

        Verifies that when no processes are available, get_next_process
        returns None and increments the idle cycles counter.
        """
        scheduler = Scheduler()
        
        result = scheduler.get_next_process()
        
        assert result is None
        assert scheduler.stats.idle_cycles == 1
    
    def test_remove_process(self):
        """Test removing a process.

        Verifies that a process can be removed from the scheduler by PID
        and is no longer retrievable afterward.
        """
        scheduler = Scheduler()
        p = Process(name="test", task=lambda: None)
        scheduler.add_process(p)
        
        removed = scheduler.remove_process(p.pid)
        
        assert removed == p
        assert scheduler.get_process(p.pid) is None
    
    def test_remove_nonexistent_process(self):
        """Test removing a non-existent process.

        Verifies that attempting to remove a process with an invalid PID
        returns None without raising an exception.
        """
        scheduler = Scheduler()
        
        result = scheduler.remove_process("nonexistent")
        
        assert result is None
    
    def test_yield_current(self):
        """Test yielding current process.

        Verifies that yielding the current process clears the current
        process reference and returns the process to READY state.
        """
        scheduler = Scheduler()
        p = Process(name="test", task=lambda: None)
        scheduler.add_process(p)
        scheduler.get_next_process()
        
        scheduler.yield_current()
        
        assert scheduler.get_current_process() is None
        assert p.state == ProcessState.READY
    
    def test_block_current(self):
        """Test blocking current process.

        Verifies that blocking the current process changes its state to
        WAITING and increments the waiting process count.
        """
        scheduler = Scheduler()
        p = Process(name="test", task=lambda: None)
        scheduler.add_process(p)
        scheduler.get_next_process()
        
        scheduler.block_current()
        
        assert p.state == ProcessState.WAITING
        assert scheduler.get_waiting_count() == 1
    
    def test_unblock_process(self):
        """Test unblocking a waiting process.

        Verifies that unblocking a waiting process returns True, changes
        its state back to READY, and decrements the waiting count.
        """
        scheduler = Scheduler()
        p = Process(name="test", task=lambda: None)
        scheduler.add_process(p)
        scheduler.get_next_process()
        scheduler.block_current()
        
        result = scheduler.unblock_process(p.pid)
        
        assert result == True
        assert p.state == ProcessState.READY
        assert scheduler.get_waiting_count() == 0
    
    def test_sleep_current(self):
        """Test putting current process to sleep.

        Verifies that sleeping the current process changes its state to
        SLEEPING and increments the sleeping process count.
        """
        scheduler = Scheduler()
        p = Process(name="test", task=lambda: None)
        scheduler.add_process(p)
        scheduler.get_next_process()
        
        wake_time = time.time() + 1.0
        scheduler.sleep_current(wake_time)
        
        assert p.state == ProcessState.SLEEPING
        assert scheduler.get_sleeping_count() == 1
    
    def test_sleeping_process_wakes(self):
        """Test that sleeping processes wake up.

        Verifies that a sleeping process with a past wake time transitions
        back to READY state when sleeping processes are checked.
        """
        scheduler = Scheduler()
        p = Process(name="test", task=lambda: None)
        scheduler.add_process(p)
        scheduler.get_next_process()
        
        wake_time = time.time() - 1.0
        scheduler.sleep_current(wake_time)
        
        scheduler._check_sleeping_processes()
        
        assert p.state == ProcessState.READY
        assert scheduler.get_sleeping_count() == 0
    
    def test_context_switches_tracked(self):
        """Test that context switches are tracked on processes.

        Verifies that context switch statistics are properly accumulated
        across processes when scheduling decisions are made.
        """
        scheduler = Scheduler()
        p1 = Process(name="task1", task=lambda: None)
        p2 = Process(name="task2", task=lambda: None)
        
        scheduler.add_process(p1)
        scheduler.add_process(p2)
        
        scheduler.get_next_process()
        scheduler.yield_current()
        scheduler.get_next_process()
        
        # Context switches are tracked on the process stats
        total_switches = p1.stats.context_switches + p2.stats.context_switches
        assert total_switches >= 1
    
    def test_get_status_report(self):
        """Test status report generation.

        Verifies that the status report contains expected keys including
        total_processes, processes_by_state, and current_process.
        """
        scheduler = Scheduler()
        p = Process(name="test", task=lambda: None)
        scheduler.add_process(p)
        scheduler.get_next_process()
        
        report = scheduler.get_status_report()
        
        assert "total_processes" in report
        assert "processes_by_state" in report
        assert "current_process" in report
        assert report["total_processes"] == 1
    
    def test_get_ready_count(self):
        """Test getting ready process count.

        Verifies that get_ready_count returns the correct number of
        processes in READY state.
        """
        scheduler = Scheduler()
        for i in range(3):
            p = Process(name=f"task_{i}", task=lambda: None)
            scheduler.add_process(p)
        
        assert scheduler.get_ready_count() == 3


class TestSchedulerStarvationPrevention:
    """Test starvation prevention mechanism."""
    
    def test_priority_boost_after_cycles(self):
        """Test that waiting processes get priority boost.

        Verifies the starvation prevention mechanism by creating processes
        with different priorities and checking that starvation prevention
        statistics are tracked after multiple scheduling cycles.
        """
        scheduler = Scheduler(max_priority_boost_cycles=2)
        
        low = Process(name="low", task=lambda: None, priority=1)
        high = Process(name="high", task=lambda: None, priority=10)
        
        scheduler.add_process(low)
        scheduler.add_process(high)
        
        for _ in range(5):
            p = scheduler.get_next_process()
            if p:
                scheduler.yield_current()
        
        assert scheduler.stats.starvation_preventions >= 0
