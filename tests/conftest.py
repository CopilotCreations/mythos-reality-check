"""Test configuration and fixtures for MythOS tests."""

import pytest
import random

from src.hardware import HardwareManager, UnreliableCPU, CorruptibleMemory, DriftingClock
from src.kernel import Kernel, Process, Scheduler, FaultHandler
from src.syscalls import SyscallInterface
from src.shell import MythOSShell


@pytest.fixture
def deterministic_cpu():
    """Create a CPU with deterministic behavior for testing."""
    cpu = UnreliableCPU()
    cpu.set_seed(42)
    return cpu


@pytest.fixture
def deterministic_memory():
    """Create memory with deterministic behavior for testing."""
    memory = CorruptibleMemory()
    memory.set_seed(42)
    return memory


@pytest.fixture
def deterministic_clock():
    """Create a clock with deterministic behavior for testing."""
    clock = DriftingClock()
    clock.set_seed(42)
    return clock


@pytest.fixture
def reliable_cpu():
    """Create a CPU that never fails (for isolation testing)."""
    cpu = UnreliableCPU(failure_rate=0.0, corruption_rate=0.0)
    return cpu


@pytest.fixture
def reliable_memory():
    """Create memory that never corrupts (for isolation testing)."""
    memory = CorruptibleMemory(corruption_rate=0.0)
    return memory


@pytest.fixture
def reliable_clock():
    """Create a clock that never has anomalies (for isolation testing)."""
    clock = DriftingClock(anomaly_rate=0.0)
    return clock


@pytest.fixture
def reliable_hardware():
    """Create hardware that never fails (for isolation testing)."""
    hardware = HardwareManager()
    hardware.cpu.failure_rate = 0.0
    hardware.cpu.corruption_rate = 0.0
    hardware.memory.corruption_rate = 0.0
    hardware.clock.anomaly_rate = 0.0
    return hardware


@pytest.fixture
def unreliable_hardware():
    """Create hardware with high failure rates for testing fault handling."""
    hardware = HardwareManager()
    hardware.cpu.failure_rate = 0.5
    hardware.cpu.corruption_rate = 0.3
    hardware.memory.corruption_rate = 0.5
    hardware.clock.anomaly_rate = 0.5
    hardware.set_seed(42)
    return hardware


@pytest.fixture
def scheduler():
    """Create a fresh scheduler."""
    return Scheduler()


@pytest.fixture
def fault_handler():
    """Create a fresh fault handler."""
    return FaultHandler()


@pytest.fixture
def reliable_kernel(reliable_hardware):
    """Create a kernel with reliable hardware."""
    return Kernel(hardware=reliable_hardware)


@pytest.fixture
def unreliable_kernel(unreliable_hardware):
    """Create a kernel with unreliable hardware."""
    return Kernel(hardware=unreliable_hardware)


@pytest.fixture
def syscalls(reliable_kernel):
    """Create syscall interface with reliable kernel."""
    return SyscallInterface(kernel=reliable_kernel)


@pytest.fixture
def shell(reliable_kernel):
    """Create a shell with reliable kernel."""
    return MythOSShell(kernel=reliable_kernel)


@pytest.fixture
def sample_process():
    """Create a sample process for testing."""
    def task(x: int) -> int:
        return x * 2
    
    return Process(
        name="test_task",
        task=task,
        args=(21,),
        priority=5
    )


@pytest.fixture
def sample_processes():
    """Create multiple sample processes for testing."""
    processes = []
    for i in range(5):
        def task(n: int) -> int:
            return n * 2
        
        p = Process(
            name=f"task_{i}",
            task=task,
            args=(i,),
            priority=i + 1
        )
        processes.append(p)
    return processes
