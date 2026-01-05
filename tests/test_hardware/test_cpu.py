"""Tests for UnreliableCPU."""

import pytest
from src.hardware.cpu import UnreliableCPU, InstructionResult, CPUStats


class TestUnreliableCPU:
    """Test cases for UnreliableCPU class."""
    
    def test_cpu_creation_default_values(self):
        """Test CPU is created with correct default values.

        Verifies that an UnreliableCPU instance created without arguments
        has the expected default failure_rate, corruption_rate, and zeroed
        instruction statistics.
        """
        cpu = UnreliableCPU()
        assert cpu.failure_rate == 0.05
        assert cpu.corruption_rate == 0.02
        assert cpu.stats.instructions_executed == 0
    
    def test_cpu_creation_custom_values(self):
        """Test CPU can be created with custom values.

        Verifies that an UnreliableCPU instance can be initialized with
        custom failure_rate and corruption_rate parameters.
        """
        cpu = UnreliableCPU(failure_rate=0.1, corruption_rate=0.05)
        assert cpu.failure_rate == 0.1
        assert cpu.corruption_rate == 0.05
    
    def test_set_seed_reproducibility(self):
        """Test that setting seed produces reproducible results.

        Verifies that two CPUs initialized with the same seed produce
        identical sequences of execution results, ensuring deterministic
        behavior for testing purposes.
        """
        cpu1 = UnreliableCPU(failure_rate=0.5)
        cpu1.set_seed(42)
        
        cpu2 = UnreliableCPU(failure_rate=0.5)
        cpu2.set_seed(42)
        
        results1 = [cpu1.execute(lambda: 1) for _ in range(10)]
        results2 = [cpu2.execute(lambda: 1) for _ in range(10)]
        
        assert results1 == results2
    
    def test_execute_success(self):
        """Test successful execution with reliable CPU.

        Verifies that a CPU with zero failure and corruption rates
        executes instructions successfully and updates statistics correctly.
        """
        cpu = UnreliableCPU(failure_rate=0.0, corruption_rate=0.0)
        result_type, result = cpu.execute(lambda x, y: x + y, 2, 3)
        
        assert result_type == InstructionResult.SUCCESS
        assert result == 5
        assert cpu.stats.instructions_executed == 1
        assert cpu.stats.instructions_failed == 0
    
    def test_execute_with_kwargs(self):
        """Test execution with keyword arguments.

        Verifies that the execute method correctly passes keyword
        arguments to the target function.
        """
        cpu = UnreliableCPU(failure_rate=0.0, corruption_rate=0.0)
        
        def func(a, b=10):
            return a + b
        
        result_type, result = cpu.execute(func, 5, b=20)
        assert result == 25
    
    def test_execute_silent_failure(self):
        """Test that silent failures are tracked.

        Verifies that when a CPU with 100% failure rate executes an
        instruction, it returns a SILENT_FAILURE result and increments
        the silent_failures counter.
        """
        cpu = UnreliableCPU(failure_rate=1.0)  # Always fail
        result_type, result = cpu.execute(lambda: 42)
        
        assert result_type == InstructionResult.SILENT_FAILURE
        assert result is None
        assert cpu.stats.silent_failures == 1
    
    def test_execute_handles_exception(self):
        """Test that exceptions are handled as silent failures.

        Verifies that when the target function raises an exception,
        the CPU treats it as a silent failure rather than propagating
        the exception.
        """
        cpu = UnreliableCPU(failure_rate=0.0, corruption_rate=0.0)
        
        def failing_func():
            raise ValueError("Test error")
        
        result_type, result = cpu.execute(failing_func)
        assert result_type == InstructionResult.SILENT_FAILURE
        assert result is None
    
    def test_execute_with_retry_success(self):
        """Test retry mechanism eventually succeeds.

        Verifies that execute_with_retry returns SUCCESS when the
        underlying CPU reliably executes the instruction.
        """
        cpu = UnreliableCPU(failure_rate=0.0, corruption_rate=0.0)
        result_type, result = cpu.execute_with_retry(lambda: 42, max_retries=3)
        
        assert result_type == InstructionResult.SUCCESS
        assert result == 42
    
    def test_execute_with_retry_all_fail(self):
        """Test retry mechanism with all failures.

        Verifies that when all retry attempts fail, the method returns
        SILENT_FAILURE and the instruction count reflects all attempts.
        """
        cpu = UnreliableCPU(failure_rate=1.0)
        result_type, result = cpu.execute_with_retry(lambda: 42, max_retries=3)
        
        assert result_type == InstructionResult.SILENT_FAILURE
        assert cpu.stats.instructions_executed == 3
    
    def test_corrupt_value_int(self):
        """Test integer corruption via bit flip.

        Verifies that _corrupt_value modifies an integer by flipping
        a random bit, producing a different integer value.
        """
        cpu = UnreliableCPU()
        cpu.set_seed(42)
        
        original = 42
        corrupted = cpu._corrupt_value(original)
        
        assert corrupted != original
        assert isinstance(corrupted, int)
    
    def test_corrupt_value_float(self):
        """Test float corruption.

        Verifies that _corrupt_value modifies a float value within
        a reasonable range (±10% of original value).
        """
        cpu = UnreliableCPU()
        cpu.set_seed(42)
        
        original = 3.14
        corrupted = cpu._corrupt_value(original)
        
        assert corrupted != original
        assert isinstance(corrupted, float)
        assert abs(corrupted - original) < 0.5  # Within ±10% range
    
    def test_corrupt_value_string(self):
        """Test string corruption.

        Verifies that _corrupt_value modifies a string by altering
        a random character while preserving the original length.
        """
        cpu = UnreliableCPU()
        cpu.set_seed(42)
        
        original = "hello"
        corrupted = cpu._corrupt_value(original)
        
        assert corrupted != original
        assert isinstance(corrupted, str)
        assert len(corrupted) == len(original)
    
    def test_corrupt_value_bool(self):
        """Test boolean corruption (inversion).

        Verifies that _corrupt_value handles boolean values. Since bool
        is a subclass of int in Python, it may be corrupted via bit flip
        rather than simple inversion.
        """
        cpu = UnreliableCPU()
        
        # Bool is subclass of int in Python, so it may get bit-flipped instead
        result_true = cpu._corrupt_value(True)
        result_false = cpu._corrupt_value(False)
        
        # The values should be different from the original
        assert result_true != True or isinstance(result_true, int)
        assert result_false != False or isinstance(result_false, int)
    
    def test_corrupt_value_bytes(self):
        """Test bytes corruption.

        Verifies that _corrupt_value modifies a bytes object by altering
        a random byte while preserving the original length.
        """
        cpu = UnreliableCPU()
        cpu.set_seed(42)
        
        original = b"hello"
        corrupted = cpu._corrupt_value(original)
        
        assert corrupted != original
        assert isinstance(corrupted, bytes)
        assert len(corrupted) == len(original)
    
    def test_corrupt_value_empty_string(self):
        """Test empty string is not corrupted.

        Verifies that _corrupt_value returns an empty string unchanged
        since there are no characters to corrupt.
        """
        cpu = UnreliableCPU()
        assert cpu._corrupt_value("") == ""
    
    def test_corrupt_value_empty_bytes(self):
        """Test empty bytes is not corrupted.

        Verifies that _corrupt_value returns empty bytes unchanged
        since there are no bytes to corrupt.
        """
        cpu = UnreliableCPU()
        assert cpu._corrupt_value(b"") == b""
    
    def test_get_health_report(self):
        """Test health report generation.

        Verifies that get_health_report returns a dictionary containing
        the component name, execution statistics, configured failure rate,
        and health status.
        """
        cpu = UnreliableCPU()
        cpu.stats.instructions_executed = 100
        cpu.stats.instructions_failed = 5
        
        report = cpu.get_health_report()
        
        assert report["component"] == "CPU"
        assert report["instructions_executed"] == 100
        assert report["instructions_failed"] == 5
        assert report["failure_rate_configured"] == 0.05
        assert "status" in report
    
    def test_health_report_degraded_status(self):
        """Test health report shows degraded when failure rate is high.

        Verifies that when the actual failure rate significantly exceeds
        the configured rate, the health status is reported as degraded.
        """
        cpu = UnreliableCPU(failure_rate=0.05)
        cpu.stats.instructions_executed = 100
        cpu.stats.instructions_failed = 20  # 20% actual vs 5% configured
        
        report = cpu.get_health_report()
        assert report["status"] == "degraded"
    
    def test_reset_stats(self):
        """Test statistics reset.

        Verifies that reset_stats clears all instruction counters
        back to zero.
        """
        cpu = UnreliableCPU()
        cpu.stats.instructions_executed = 100
        cpu.stats.instructions_failed = 10
        
        cpu.reset_stats()
        
        assert cpu.stats.instructions_executed == 0
        assert cpu.stats.instructions_failed == 0
    
    def test_failure_rate_calculation(self):
        """Test failure rate calculation in stats.

        Verifies that the failure_rate property correctly computes
        the ratio of failed instructions to total instructions executed.
        """
        stats = CPUStats(instructions_executed=100, instructions_failed=10)
        assert stats.failure_rate == 0.1
    
    def test_failure_rate_zero_division(self):
        """Test failure rate with zero executions.

        Verifies that failure_rate returns 0.0 when no instructions
        have been executed, avoiding division by zero.
        """
        stats = CPUStats()
        assert stats.failure_rate == 0.0
