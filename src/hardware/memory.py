"""Corruptible memory simulation with random bit corruption."""

import random
from dataclasses import dataclass, field
from typing import Any, Optional
from enum import Enum


class MemoryOperationResult(Enum):
    """Possible outcomes of memory operations."""
    SUCCESS = "success"
    CORRUPTED = "corrupted"
    ADDRESS_ERROR = "address_error"


@dataclass
class MemoryStats:
    """Statistics tracking for memory operations."""
    reads: int = 0
    writes: int = 0
    corruptions: int = 0
    address_errors: int = 0
    
    @property
    def corruption_rate(self) -> float:
        """Calculate actual corruption rate.
        
        Returns:
            The ratio of corruptions to total operations, or 0.0 if no
            operations have been performed.
        """
        total = self.reads + self.writes
        if total == 0:
            return 0.0
        return self.corruptions / total


@dataclass
class CorruptibleMemory:
    """
    Memory that occasionally corrupts bits during read/write operations.
    
    Memory is organized as addressable cells that can store any Python object,
    but values may be corrupted when accessed.
    """
    size: int = 65536
    corruption_rate: float = 0.03
    stats: MemoryStats = field(default_factory=MemoryStats)
    _storage: dict[int, Any] = field(default_factory=dict)
    _random: random.Random = field(default_factory=random.Random)
    
    def set_seed(self, seed: int) -> None:
        """Set random seed for reproducible behavior.
        
        Args:
            seed: The seed value for the random number generator.
        """
        self._random.seed(seed)
    
    def _validate_address(self, address: int) -> bool:
        """Check if address is valid.
        
        Args:
            address: The memory address to validate.
            
        Returns:
            True if address is within valid range, False otherwise.
        """
        return 0 <= address < self.size
    
    def _should_corrupt(self) -> bool:
        """Determine if corruption should occur.
        
        Returns:
            True if corruption should occur based on configured rate,
            False otherwise.
        """
        return self._random.random() < self.corruption_rate
    
    def _corrupt_value(self, value: Any) -> Any:
        """Corrupt a value in a type-appropriate way.
        
        Args:
            value: The value to corrupt. Supports int, float, str, bool,
                bytes, and list types.
                
        Returns:
            The corrupted value. For unsupported types, returns the
            original value unchanged.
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
        elif isinstance(value, list) and len(value) > 0:
            idx = self._random.randint(0, len(value) - 1)
            corrupted = value.copy()
            corrupted[idx] = self._corrupt_value(value[idx])
            return corrupted
        return value
    
    def write(self, address: int, value: Any) -> tuple[MemoryOperationResult, Optional[str]]:
        """
        Write a value to memory at the specified address.
        
        Args:
            address: Memory address to write to
            value: Value to store
            
        Returns:
            Tuple of (result, error_message)
        """
        self.stats.writes += 1
        
        if not self._validate_address(address):
            self.stats.address_errors += 1
            return (MemoryOperationResult.ADDRESS_ERROR, f"Invalid address: {address}")
        
        if self._should_corrupt():
            self.stats.corruptions += 1
            value = self._corrupt_value(value)
            self._storage[address] = value
            return (MemoryOperationResult.CORRUPTED, None)
        
        self._storage[address] = value
        return (MemoryOperationResult.SUCCESS, None)
    
    def read(self, address: int) -> tuple[MemoryOperationResult, Any, Optional[str]]:
        """
        Read a value from memory at the specified address.
        
        Args:
            address: Memory address to read from
            
        Returns:
            Tuple of (result, value, error_message)
        """
        self.stats.reads += 1
        
        if not self._validate_address(address):
            self.stats.address_errors += 1
            return (MemoryOperationResult.ADDRESS_ERROR, None, f"Invalid address: {address}")
        
        value = self._storage.get(address)
        
        if self._should_corrupt() and value is not None:
            self.stats.corruptions += 1
            corrupted = self._corrupt_value(value)
            return (MemoryOperationResult.CORRUPTED, corrupted, None)
        
        return (MemoryOperationResult.SUCCESS, value, None)
    
    def allocate(self, size: int) -> Optional[int]:
        """
        Allocate a contiguous block of memory.
        
        Args:
            size: Number of cells to allocate
            
        Returns:
            Starting address of allocated block, or None if allocation fails
        """
        if size <= 0 or size > self.size:
            return None
        
        start = 0
        consecutive = 0
        
        for addr in range(self.size):
            if addr not in self._storage:
                if consecutive == 0:
                    start = addr
                consecutive += 1
                if consecutive >= size:
                    for i in range(size):
                        self._storage[start + i] = None
                    return start
            else:
                consecutive = 0
        
        return None
    
    def free(self, address: int, size: int = 1) -> bool:
        """
        Free memory at the specified address.
        
        Args:
            address: Starting address to free
            size: Number of cells to free
            
        Returns:
            True if successful, False otherwise
        """
        if not self._validate_address(address) or not self._validate_address(address + size - 1):
            return False
        
        for i in range(size):
            self._storage.pop(address + i, None)
        
        return True
    
    def get_health_report(self) -> dict[str, Any]:
        """Generate a health report for memory.
        
        Returns:
            A dictionary containing memory health metrics including size,
            utilization, operation counts, corruption rates, and status.
        """
        used = len(self._storage)
        return {
            "component": "Memory",
            "total_size": self.size,
            "used_cells": used,
            "free_cells": self.size - used,
            "utilization": used / self.size,
            "reads": self.stats.reads,
            "writes": self.stats.writes,
            "corruptions": self.stats.corruptions,
            "address_errors": self.stats.address_errors,
            "corruption_rate_configured": self.corruption_rate,
            "corruption_rate_actual": self.stats.corruption_rate,
            "status": "degraded" if self.stats.corruption_rate > self.corruption_rate * 1.5 else "nominal"
        }
    
    def reset_stats(self) -> None:
        """Reset memory statistics.
        
        Clears all read, write, corruption, and error counters by
        replacing the stats object with a fresh MemoryStats instance.
        """
        self.stats = MemoryStats()
    
    def clear(self) -> None:
        """Clear all memory contents.
        
        Removes all stored values and resets all statistics counters.
        """
        self._storage.clear()
        self.reset_stats()
