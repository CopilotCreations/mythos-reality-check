"""Test configuration and fixtures for MythOS tests."""

import pytest
import random

from src.hardware import HardwareManager, UnreliableCPU, CorruptibleMemory, DriftingClock
from src.kernel import Kernel, Process, Scheduler, FaultHandler
from src.syscalls import SyscallInterface
from src.shell import MythOSShell


@pytest.fixture
def deterministic_cpu():
    """Create a CPU with deterministic behavior for testing.

    Sets a fixed random seed to ensure reproducible test results
    when testing CPU behavior.

    Yields:
        UnreliableCPU: A CPU instance with seed set to 42 for deterministic behavior.
    """
    cpu = UnreliableCPU()
    cpu.set_seed(42)
    return cpu


@pytest.fixture
def deterministic_memory():
    """Create memory with deterministic behavior for testing.

    Sets a fixed random seed to ensure reproducible test results
    when testing memory corruption behavior.

    Yields:
        CorruptibleMemory: A memory instance with seed set to 42 for deterministic behavior.
    """
    memory = CorruptibleMemory()
    memory.set_seed(42)
    return memory


@pytest.fixture
def deterministic_clock():
    """Create a clock with deterministic behavior for testing.

    Sets a fixed random seed to ensure reproducible test results
    when testing clock drift and anomaly behavior.

    Yields:
        DriftingClock: A clock instance with seed set to 42 for deterministic behavior.
    """
    clock = DriftingClock()
    clock.set_seed(42)
    return clock


@pytest.fixture
def reliable_cpu():
    """Create a CPU that never fails for isolation testing.

    Configures a CPU with zero failure and corruption rates to allow
    testing of other components without CPU-related interference.

    Yields:
        UnreliableCPU: A CPU instance with failure_rate=0.0 and corruption_rate=0.0.
    """
    cpu = UnreliableCPU(failure_rate=0.0, corruption_rate=0.0)
    return cpu


@pytest.fixture
def reliable_memory():
    """Create memory that never corrupts for isolation testing.

    Configures memory with zero corruption rate to allow testing of
    other components without memory-related interference.

    Yields:
        CorruptibleMemory: A memory instance with corruption_rate=0.0.
    """
    memory = CorruptibleMemory(corruption_rate=0.0)
    return memory


@pytest.fixture
def reliable_clock():
    """Create a clock that never has anomalies for isolation testing.

    Configures a clock with zero anomaly rate to allow testing of
    other components without clock-related interference.

    Yields:
        DriftingClock: A clock instance with anomaly_rate=0.0.
    """
    clock = DriftingClock(anomaly_rate=0.0)
    return clock


@pytest.fixture
def reliable_hardware():
    """Create hardware that never fails for isolation testing.

    Configures a complete hardware stack (CPU, memory, clock) with all
    failure, corruption, and anomaly rates set to zero.

    Yields:
        HardwareManager: A hardware manager with all components configured
            to never fail or exhibit anomalous behavior.
    """
    hardware = HardwareManager()
    hardware.cpu.failure_rate = 0.0
    hardware.cpu.corruption_rate = 0.0
    hardware.memory.corruption_rate = 0.0
    hardware.clock.anomaly_rate = 0.0
    return hardware


@pytest.fixture
def unreliable_hardware():
    """Create hardware with high failure rates for testing fault handling.

    Configures a complete hardware stack with elevated failure rates to
    stress test fault handling and recovery mechanisms. Uses a fixed seed
    for reproducibility.

    Yields:
        HardwareManager: A hardware manager with components configured to:
            - CPU failure_rate=0.5, corruption_rate=0.3
            - Memory corruption_rate=0.5
            - Clock anomaly_rate=0.5
            - Seed set to 42 for deterministic behavior.
    """
    hardware = HardwareManager()
    hardware.cpu.failure_rate = 0.5
    hardware.cpu.corruption_rate = 0.3
    hardware.memory.corruption_rate = 0.5
    hardware.clock.anomaly_rate = 0.5
    hardware.set_seed(42)
    return hardware


@pytest.fixture
def scheduler():
    """Create a fresh scheduler instance.

    Yields:
        Scheduler: A new scheduler instance with default configuration.
    """
    return Scheduler()


@pytest.fixture
def fault_handler():
    """Create a fresh fault handler instance.

    Yields:
        FaultHandler: A new fault handler instance with default configuration.
    """
    return FaultHandler()


@pytest.fixture
def reliable_kernel(reliable_hardware):
    """Create a kernel with reliable hardware.

    Args:
        reliable_hardware: A hardware manager fixture with all failure rates
            set to zero.

    Yields:
        Kernel: A kernel instance backed by reliable hardware that will not
            exhibit random failures during testing.
    """
    return Kernel(hardware=reliable_hardware)


@pytest.fixture
def unreliable_kernel(unreliable_hardware):
    """Create a kernel with unreliable hardware.

    Args:
        unreliable_hardware: A hardware manager fixture with elevated failure
            rates for stress testing.

    Yields:
        Kernel: A kernel instance backed by unreliable hardware for testing
            fault handling and recovery mechanisms.
    """
    return Kernel(hardware=unreliable_hardware)


@pytest.fixture
def syscalls(reliable_kernel):
    """Create syscall interface with reliable kernel.

    Args:
        reliable_kernel: A kernel fixture backed by reliable hardware.

    Yields:
        SyscallInterface: A syscall interface connected to a reliable kernel
            for testing system call behavior without hardware failures.
    """
    return SyscallInterface(kernel=reliable_kernel)


@pytest.fixture
def shell(reliable_kernel):
    """Create a shell with reliable kernel.

    Args:
        reliable_kernel: A kernel fixture backed by reliable hardware.

    Yields:
        MythOSShell: A shell instance connected to a reliable kernel for
            testing shell commands without hardware failures.
    """
    return MythOSShell(kernel=reliable_kernel)


@pytest.fixture
def sample_process():
    """Create a sample process for testing.

    Creates a simple process that doubles its input value. The process
    is configured with name="test_task", args=(21,), and priority=5.

    Yields:
        Process: A process instance that executes task(21) -> 42.
    """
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
    """Create multiple sample processes for testing.

    Creates a list of 5 processes, each doubling its input value.
    Processes are named "task_0" through "task_4" with priorities 1-5
    and args (0,) through (4,) respectively.

    Yields:
        list[Process]: A list of 5 process instances for batch testing
            of scheduler and process management functionality.
    """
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
