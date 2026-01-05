"""Tests for SyscallInterface."""

import pytest
from src.syscalls import SyscallInterface, SyscallResult
from src.syscalls.syscall import SyscallResponse
from src.kernel import Kernel, Process


class TestSyscallInterface:
    """Test cases for SyscallInterface class."""
    
    def test_syscall_interface_creation(self, reliable_kernel):
        """Test creating syscall interface.

        Args:
            reliable_kernel: Pytest fixture providing a reliable kernel instance.
        """
        syscalls = SyscallInterface(kernel=reliable_kernel)
        
        assert syscalls.kernel == reliable_kernel
    
    def test_mem_read(self, syscalls):
        """Test memory read syscall.

        Args:
            syscalls: Pytest fixture providing a SyscallInterface instance.
        """
        syscalls.mem_write(100, "test_value")
        response = syscalls.mem_read(100)
        
        assert response.result == SyscallResult.SUCCESS
        assert response.value == "test_value"
    
    def test_mem_read_invalid_address(self, syscalls):
        """Test memory read with invalid address.

        Args:
            syscalls: Pytest fixture providing a SyscallInterface instance.
        """
        response = syscalls.mem_read(-5)
        
        assert response.result == SyscallResult.INVALID_ARGUMENT
        assert response.error_message is not None
    
    def test_mem_read_uninitialized(self, syscalls):
        """Test reading uninitialized memory.

        Args:
            syscalls: Pytest fixture providing a SyscallInterface instance.
        """
        response = syscalls.mem_read(999)
        
        assert response.result == SyscallResult.SUCCESS
        assert response.value is None
    
    def test_mem_write(self, syscalls):
        """Test memory write syscall.

        Args:
            syscalls: Pytest fixture providing a SyscallInterface instance.
        """
        response = syscalls.mem_write(200, 42)
        
        assert response.result == SyscallResult.SUCCESS
    
    def test_mem_write_invalid_address(self, syscalls):
        """Test memory write with invalid address.

        Args:
            syscalls: Pytest fixture providing a SyscallInterface instance.
        """
        response = syscalls.mem_write(-1, "data")
        
        assert response.result == SyscallResult.INVALID_ARGUMENT
    
    def test_mem_alloc(self, syscalls):
        """Test memory allocation syscall.

        Args:
            syscalls: Pytest fixture providing a SyscallInterface instance.
        """
        response = syscalls.mem_alloc(50)
        
        assert response.result == SyscallResult.SUCCESS
        assert response.value is not None
        assert response.value >= 0
    
    def test_mem_alloc_invalid_size(self, syscalls):
        """Test memory allocation with invalid size.

        Args:
            syscalls: Pytest fixture providing a SyscallInterface instance.
        """
        response = syscalls.mem_alloc(0)
        
        assert response.result == SyscallResult.INVALID_ARGUMENT
        
        response = syscalls.mem_alloc(-10)
        assert response.result == SyscallResult.INVALID_ARGUMENT
    
    def test_mem_free(self, syscalls):
        """Test memory free syscall.

        Args:
            syscalls: Pytest fixture providing a SyscallInterface instance.
        """
        alloc_response = syscalls.mem_alloc(10)
        address = alloc_response.value
        
        response = syscalls.mem_free(address, 10)
        
        assert response.result == SyscallResult.SUCCESS
    
    def test_mem_free_invalid_address(self, syscalls):
        """Test memory free with invalid address.

        Args:
            syscalls: Pytest fixture providing a SyscallInterface instance.
        """
        response = syscalls.mem_free(-1)
        
        assert response.result == SyscallResult.INVALID_ARGUMENT
    
    def test_sleep(self, syscalls):
        """Test sleep syscall.

        Args:
            syscalls: Pytest fixture providing a SyscallInterface instance.
        """
        response = syscalls.sleep(0.01)
        
        assert response.result == SyscallResult.SUCCESS
        assert response.value >= 0.01
    
    def test_sleep_invalid_duration(self, syscalls):
        """Test sleep with invalid duration.

        Args:
            syscalls: Pytest fixture providing a SyscallInterface instance.
        """
        response = syscalls.sleep(-1.0)
        
        assert response.result == SyscallResult.INVALID_ARGUMENT
    
    def test_spawn(self, syscalls):
        """Test spawn syscall.

        Args:
            syscalls: Pytest fixture providing a SyscallInterface instance.
        """
        def task(x):
            return x * 2
        
        response = syscalls.spawn("test_task", task, 21)
        
        assert response.result == SyscallResult.SUCCESS
        assert isinstance(response.value, Process)
        assert response.value.name == "test_task"
    
    def test_spawn_with_priority(self, syscalls):
        """Test spawn with custom priority.

        Args:
            syscalls: Pytest fixture providing a SyscallInterface instance.
        """
        response = syscalls.spawn("high_task", lambda: None, priority=9)
        
        assert response.result == SyscallResult.SUCCESS
        assert response.value.priority == 9
    
    def test_spawn_invalid_task(self, syscalls):
        """Test spawn with non-callable task.

        Args:
            syscalls: Pytest fixture providing a SyscallInterface instance.
        """
        response = syscalls.spawn("invalid", "not a function")
        
        assert response.result == SyscallResult.INVALID_ARGUMENT
    
    def test_exec(self, syscalls):
        """Test exec syscall.

        Args:
            syscalls: Pytest fixture providing a SyscallInterface instance.
        """
        spawn_response = syscalls.spawn("test", lambda x: x + 10, 5)
        process = spawn_response.value
        
        response = syscalls.exec(process)
        
        assert response.result == SyscallResult.SUCCESS
        assert response.value == 15
    
    def test_exec_invalid_process(self, syscalls):
        """Test exec with invalid process.

        Args:
            syscalls: Pytest fixture providing a SyscallInterface instance.
        """
        response = syscalls.exec("not a process")
        
        assert response.result == SyscallResult.INVALID_ARGUMENT
    
    def test_get_time(self, syscalls):
        """Test get_time syscall.

        Args:
            syscalls: Pytest fixture providing a SyscallInterface instance.
        """
        response = syscalls.get_time()
        
        assert response.result == SyscallResult.SUCCESS
        assert isinstance(response.value, float)
        assert response.value > 0
    
    def test_get_pid_no_current(self, syscalls):
        """Test get_pid with no current process.

        Args:
            syscalls: Pytest fixture providing a SyscallInterface instance.
        """
        response = syscalls.get_pid()
        
        assert response.result == SyscallResult.ERROR
    
    def test_get_process_info(self, syscalls):
        """Test get_process_info syscall.

        Args:
            syscalls: Pytest fixture providing a SyscallInterface instance.
        """
        spawn_response = syscalls.spawn("info_test", lambda: None)
        process = spawn_response.value
        
        response = syscalls.get_process_info(process.pid)
        
        assert response.result == SyscallResult.SUCCESS
        assert response.value["name"] == "info_test"
    
    def test_get_process_info_not_found(self, syscalls):
        """Test get_process_info with invalid pid.

        Args:
            syscalls: Pytest fixture providing a SyscallInterface instance.
        """
        response = syscalls.get_process_info("nonexistent")
        
        assert response.result == SyscallResult.ERROR
    
    def test_list_processes(self, syscalls):
        """Test list_processes syscall.

        Args:
            syscalls: Pytest fixture providing a SyscallInterface instance.
        """
        syscalls.spawn("task1", lambda: None)
        syscalls.spawn("task2", lambda: None)
        
        response = syscalls.list_processes()
        
        assert response.result == SyscallResult.SUCCESS
        assert len(response.value) == 2
    
    def test_kill(self, syscalls):
        """Test kill syscall.

        Args:
            syscalls: Pytest fixture providing a SyscallInterface instance.
        """
        spawn_response = syscalls.spawn("to_kill", lambda: None)
        process = spawn_response.value
        
        response = syscalls.kill(process.pid)
        
        assert response.result == SyscallResult.SUCCESS
    
    def test_kill_not_found(self, syscalls):
        """Test kill with invalid pid.

        Args:
            syscalls: Pytest fixture providing a SyscallInterface instance.
        """
        response = syscalls.kill("nonexistent")
        
        assert response.result == SyscallResult.ERROR
    
    def test_get_health(self, syscalls):
        """Test get_health syscall.

        Args:
            syscalls: Pytest fixture providing a SyscallInterface instance.
        """
        response = syscalls.get_health()
        
        assert response.result == SyscallResult.SUCCESS
        assert "uptime" in response.value
        assert "hardware" in response.value
    
    def test_get_logs(self, syscalls):
        """Test get_logs syscall.

        Args:
            syscalls: Pytest fixture providing a SyscallInterface instance.
        """
        syscalls.spawn("log_test", lambda: None)
        
        response = syscalls.get_logs()
        
        assert response.result == SyscallResult.SUCCESS
        assert isinstance(response.value, list)
    
    def test_get_logs_filtered(self, syscalls):
        """Test get_logs with filters.

        Args:
            syscalls: Pytest fixture providing a SyscallInterface instance.
        """
        response = syscalls.get_logs(level="INFO", limit=10)
        
        assert response.result == SyscallResult.SUCCESS
        assert len(response.value) <= 10
    
    def test_get_reality_failures(self, syscalls):
        """Test get_reality_failures syscall.

        Args:
            syscalls: Pytest fixture providing a SyscallInterface instance.
        """
        response = syscalls.get_reality_failures()
        
        assert response.result == SyscallResult.SUCCESS
        assert isinstance(response.value, list)


class TestSyscallResponse:
    """Test cases for SyscallResponse."""
    
    def test_response_success(self):
        """Test successful response.

        Verifies that a SyscallResponse with SUCCESS result correctly
        stores the value and has no error message.
        """
        response = SyscallResponse(
            result=SyscallResult.SUCCESS,
            value=42
        )
        
        assert response.result == SyscallResult.SUCCESS
        assert response.value == 42
        assert response.error_message is None
    
    def test_response_error(self):
        """Test error response.

        Verifies that a SyscallResponse with ERROR result correctly
        stores the error message.
        """
        response = SyscallResponse(
            result=SyscallResult.ERROR,
            error_message="Something went wrong"
        )
        
        assert response.result == SyscallResult.ERROR
        assert response.error_message == "Something went wrong"
