"""Unreliable CPU simulation with probabilistic instruction execution."""

import random
from dataclasses import dataclass, field
from typing import Any, Callable, Optional
from enum import Enum


class InstructionResult(Enum):
    """Possible outcomes of CPU instruction execution."""
    SUCCESS = "success"
    SILENT_FAILURE = "silent_failure"
    CORRUPTED_RESULT = "corrupted_result"


@dataclass
class CPUStats:
    """Statistics tracking for CPU operations."""
    instructions_executed: int = 0
    instructions_failed: int = 0
    silent_failures: int = 0
    
    @property
    def failure_rate(self) -> float:
        """Calculate the actual failure rate.
        
        Returns:
            float: The ratio of failed instructions to total executed,
                or 0.0 if no instructions have been executed.
        """
        if self.instructions_executed == 0:
            return 0.0
        return self.instructions_failed / self.instructions_executed


@dataclass
class UnreliableCPU:
    """
    A CPU that fails silently 5% of the time.
    
    Instructions may execute correctly, fail silently (returning None or wrong value),
    or produce corrupted results.
    """
    failure_rate: float = 0.05
    corruption_rate: float = 0.02
    stats: CPUStats = field(default_factory=CPUStats)
    _random: random.Random = field(default_factory=random.Random)
    
    def set_seed(self, seed: int) -> None:
        """Set random seed for reproducible behavior.
        
        Args:
            seed: The seed value for the random number generator.
        """
        self._random.seed(seed)
    
    def execute(self, instruction: Callable[..., Any], *args: Any, **kwargs: Any) -> tuple[InstructionResult, Any]:
        """
        Execute an instruction with probabilistic failure.
        
        Args:
            instruction: The callable to execute
            *args: Positional arguments for the instruction
            **kwargs: Keyword arguments for the instruction
            
        Returns:
            Tuple of (result_type, result_value)
        """
        self.stats.instructions_executed += 1
        
        roll = self._random.random()
        
        if roll < self.failure_rate:
            self.stats.instructions_failed += 1
            self.stats.silent_failures += 1
            return (InstructionResult.SILENT_FAILURE, None)
        
        try:
            result = instruction(*args, **kwargs)
        except Exception as e:
            self.stats.instructions_failed += 1
            return (InstructionResult.SILENT_FAILURE, None)
        
        if roll < self.failure_rate + self.corruption_rate:
            corrupted = self._corrupt_value(result)
            return (InstructionResult.CORRUPTED_RESULT, corrupted)
        
        return (InstructionResult.SUCCESS, result)
    
    def _corrupt_value(self, value: Any) -> Any:
        """Corrupt a value in a type-appropriate way.
        
        Args:
            value: The value to corrupt. Supports int, float, str, bool, and bytes.
        
        Returns:
            Any: The corrupted value, modified based on its type:
                - int: A single bit is flipped.
                - float: Multiplied by a random factor near 1.0.
                - str: A single character is replaced.
                - bool: The value is inverted.
                - bytes: A single byte is modified.
                - Other types are returned unchanged.
        """
        if isinstance(value, int):
            bit_to_flip = self._random.randint(0, 31)
            return value ^ (1 << bit_to_flip)
        elif isinstance(value, float):
            return value * (1 + self._random.uniform(-0.1, 0.1))
        elif isinstance(value, str) and len(value) > 0:
            idx = self._random.randint(0, len(value) - 1)
            chars = list(value)
            chars[idx] = chr((ord(chars[idx]) + self._random.randint(1, 10)) % 128)
            return "".join(chars)
        elif isinstance(value, bool):
            return not value
        elif isinstance(value, bytes) and len(value) > 0:
            idx = self._random.randint(0, len(value) - 1)
            byte_list = list(value)
            byte_list[idx] = (byte_list[idx] + self._random.randint(1, 255)) % 256
            return bytes(byte_list)
        return value
    
    def execute_with_retry(
        self, 
        instruction: Callable[..., Any], 
        *args: Any, 
        max_retries: int = 3,
        **kwargs: Any
    ) -> tuple[InstructionResult, Any]:
        """
        Execute an instruction with automatic retry on failure.
        
        Args:
            instruction: The callable to execute
            *args: Positional arguments
            max_retries: Maximum number of retry attempts
            **kwargs: Keyword arguments
            
        Returns:
            Tuple of (result_type, result_value)
        """
        for attempt in range(max_retries):
            result_type, result = self.execute(instruction, *args, **kwargs)
            if result_type == InstructionResult.SUCCESS:
                return (result_type, result)
        return (result_type, result)
    
    def get_health_report(self) -> dict[str, Any]:
        """Generate a health report for the CPU.
        
        Returns:
            dict[str, Any]: A dictionary containing CPU health metrics including
                component name, execution statistics, failure rates, and status.
        """
        return {
            "component": "CPU",
            "instructions_executed": self.stats.instructions_executed,
            "instructions_failed": self.stats.instructions_failed,
            "silent_failures": self.stats.silent_failures,
            "failure_rate_configured": self.failure_rate,
            "failure_rate_actual": self.stats.failure_rate,
            "corruption_rate": self.corruption_rate,
            "status": "degraded" if self.stats.failure_rate > self.failure_rate * 1.5 else "nominal"
        }
    
    def reset_stats(self) -> None:
        """Reset CPU statistics.
        
        Replaces the current stats with a fresh CPUStats instance,
        clearing all execution and failure counters.
        """
        self.stats = CPUStats()
