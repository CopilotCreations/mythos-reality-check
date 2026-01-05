"""Tests for CorruptibleMemory."""

import pytest
from src.hardware.memory import CorruptibleMemory, MemoryOperationResult, MemoryStats


class TestCorruptibleMemory:
    """Test cases for CorruptibleMemory class."""
    
    def test_memory_creation_default_values(self):
        """Test memory is created with correct default values.

        Verifies that a CorruptibleMemory instance created without arguments
        has the expected default size, corruption rate, and zeroed statistics.
        """
        memory = CorruptibleMemory()
        assert memory.size == 65536
        assert memory.corruption_rate == 0.03
        assert memory.stats.reads == 0
        assert memory.stats.writes == 0
    
    def test_memory_creation_custom_values(self):
        """Test memory can be created with custom values.

        Verifies that a CorruptibleMemory instance can be created with
        custom size and corruption rate parameters.
        """
        memory = CorruptibleMemory(size=1024, corruption_rate=0.1)
        assert memory.size == 1024
        assert memory.corruption_rate == 0.1
    
    def test_set_seed_reproducibility(self):
        """Test that setting seed produces reproducible results.

        Verifies that two CorruptibleMemory instances with the same seed
        produce identical read/write behavior including corruption patterns.
        """
        mem1 = CorruptibleMemory(corruption_rate=0.5)
        mem1.set_seed(42)
        
        mem2 = CorruptibleMemory(corruption_rate=0.5)
        mem2.set_seed(42)
        
        for i in range(10):
            mem1.write(i, i * 10)
            mem2.write(i, i * 10)
        
        for i in range(10):
            r1 = mem1.read(i)
            r2 = mem2.read(i)
            assert r1 == r2
    
    def test_write_success(self):
        """Test successful write operation.

        Verifies that a write operation with zero corruption rate succeeds,
        returns SUCCESS result, and increments the write counter.
        """
        memory = CorruptibleMemory(corruption_rate=0.0)
        result, error = memory.write(100, "hello")
        
        assert result == MemoryOperationResult.SUCCESS
        assert error is None
        assert memory.stats.writes == 1
    
    def test_read_success(self):
        """Test successful read operation.

        Verifies that a read operation returns the previously written value,
        returns SUCCESS result, and increments the read counter.
        """
        memory = CorruptibleMemory(corruption_rate=0.0)
        memory.write(100, "hello")
        result, value, error = memory.read(100)
        
        assert result == MemoryOperationResult.SUCCESS
        assert value == "hello"
        assert error is None
        assert memory.stats.reads == 1
    
    def test_read_uninitialized(self):
        """Test reading uninitialized memory returns None.

        Verifies that reading from an address that has never been written to
        returns None as the value with a SUCCESS result.
        """
        memory = CorruptibleMemory(corruption_rate=0.0)
        result, value, error = memory.read(100)
        
        assert result == MemoryOperationResult.SUCCESS
        assert value is None
    
    def test_write_invalid_address_negative(self):
        """Test write to negative address fails.

        Verifies that attempting to write to a negative address returns
        ADDRESS_ERROR result and increments the address_errors counter.
        """
        memory = CorruptibleMemory()
        result, error = memory.write(-1, "data")
        
        assert result == MemoryOperationResult.ADDRESS_ERROR
        assert error is not None
        assert memory.stats.address_errors == 1
    
    def test_write_invalid_address_overflow(self):
        """Test write to address beyond size fails.

        Verifies that attempting to write to an address equal to or greater
        than the memory size returns ADDRESS_ERROR result.
        """
        memory = CorruptibleMemory(size=100)
        result, error = memory.write(100, "data")
        
        assert result == MemoryOperationResult.ADDRESS_ERROR
    
    def test_read_invalid_address(self):
        """Test read from invalid address fails.

        Verifies that attempting to read from a negative address returns
        ADDRESS_ERROR result, None value, and an error message.
        """
        memory = CorruptibleMemory(size=100)
        result, value, error = memory.read(-5)
        
        assert result == MemoryOperationResult.ADDRESS_ERROR
        assert value is None
        assert error is not None
    
    def test_write_corruption(self):
        """Test that corruption is tracked on write.

        Verifies that with a 100% corruption rate, write operations return
        CORRUPTED result and increment the corruptions counter.
        """
        memory = CorruptibleMemory(corruption_rate=1.0)  # Always corrupt
        result, error = memory.write(0, 42)
        
        assert result == MemoryOperationResult.CORRUPTED
        assert memory.stats.corruptions == 1
    
    def test_read_corruption(self):
        """Test that corruption is tracked on read.

        Verifies that with a 100% corruption rate during read, the operation
        returns CORRUPTED result and the value is modified from the original.
        """
        memory = CorruptibleMemory(corruption_rate=0.0)
        memory.write(0, 42)
        
        memory.corruption_rate = 1.0  # Now always corrupt
        result, value, error = memory.read(0)
        
        assert result == MemoryOperationResult.CORRUPTED
        assert value != 42  # Should be corrupted
    
    def test_allocate_success(self):
        """Test successful memory allocation.

        Verifies that allocating memory returns a valid starting address
        within the bounds that can accommodate the requested size.
        """
        memory = CorruptibleMemory(size=100)
        address = memory.allocate(10)
        
        assert address is not None
        assert 0 <= address <= 90  # 10 contiguous cells needed
    
    def test_allocate_failure_too_large(self):
        """Test allocation fails when size exceeds memory.

        Verifies that attempting to allocate more memory than the total
        available size returns None.
        """
        memory = CorruptibleMemory(size=100)
        address = memory.allocate(101)
        
        assert address is None
    
    def test_allocate_failure_invalid_size(self):
        """Test allocation fails with invalid size.

        Verifies that attempting to allocate zero or negative size returns None.
        """
        memory = CorruptibleMemory()
        assert memory.allocate(0) is None
        assert memory.allocate(-5) is None
    
    def test_allocate_finds_contiguous_space(self):
        """Test allocation finds contiguous space around used cells.

        Verifies that memory allocation correctly identifies and returns
        a contiguous block of free cells that doesn't overlap with used cells.
        """
        memory = CorruptibleMemory(size=100, corruption_rate=0.0)
        
        memory.write(50, "occupied")
        
        addr1 = memory.allocate(10)
        assert addr1 is not None
        assert addr1 + 10 <= 50 or addr1 >= 51
    
    def test_free_success(self):
        """Test successful memory free.

        Verifies that freeing a memory cell returns True and the cell
        becomes uninitialized (reads as None).
        """
        memory = CorruptibleMemory()
        memory.write(100, "data")
        
        result = memory.free(100)
        
        assert result == True
        _, value, _ = memory.read(100)
        assert value is None
    
    def test_free_multiple_cells(self):
        """Test freeing multiple cells.

        Verifies that freeing a range of cells returns True and all cells
        in the range become uninitialized (read as None).
        """
        memory = CorruptibleMemory(corruption_rate=0.0)
        for i in range(10):
            memory.write(100 + i, i)
        
        result = memory.free(100, 10)
        
        assert result == True
        for i in range(10):
            _, value, _ = memory.read(100 + i)
            assert value is None
    
    def test_free_invalid_address(self):
        """Test freeing invalid address fails.

        Verifies that attempting to free a negative address returns False.
        """
        memory = CorruptibleMemory(size=100)
        result = memory.free(-1)
        
        assert result == False
    
    def test_free_range_exceeds_memory(self):
        """Test freeing range that exceeds memory fails.

        Verifies that attempting to free a range that extends beyond the
        memory boundary returns False.
        """
        memory = CorruptibleMemory(size=100)
        result = memory.free(95, 10)  # Would go to 104
        
        assert result == False
    
    def test_corrupt_value_list(self):
        """Test list corruption.

        Verifies that the internal _corrupt_value method modifies list values
        while preserving the list length.
        """
        memory = CorruptibleMemory()
        memory.set_seed(42)
        
        original = [1, 2, 3, 4, 5]
        corrupted = memory._corrupt_value(original)
        
        assert corrupted != original
        assert len(corrupted) == len(original)
    
    def test_get_health_report(self):
        """Test health report generation.

        Verifies that get_health_report returns a dictionary containing
        accurate memory statistics including size, usage, and operation counts.
        """
        memory = CorruptibleMemory(size=1000)
        memory.stats.reads = 50
        memory.stats.writes = 30
        memory.stats.corruptions = 5
        memory._storage = {i: i for i in range(100)}  # 100 used cells
        
        report = memory.get_health_report()
        
        assert report["component"] == "Memory"
        assert report["total_size"] == 1000
        assert report["used_cells"] == 100
        assert report["free_cells"] == 900
        assert report["reads"] == 50
        assert report["writes"] == 30
        assert report["corruptions"] == 5
    
    def test_health_report_degraded_status(self):
        """Test health report shows degraded when corruption rate is high.

        Verifies that the health report status is set to 'degraded' when the
        actual corruption rate exceeds the configured corruption rate.
        """
        memory = CorruptibleMemory(corruption_rate=0.03)
        memory.stats.reads = 100
        memory.stats.writes = 100
        memory.stats.corruptions = 20  # 10% actual vs 3% configured
        
        report = memory.get_health_report()
        assert report["status"] == "degraded"
    
    def test_reset_stats(self):
        """Test statistics reset.

        Verifies that reset_stats clears all statistical counters back to zero.
        """
        memory = CorruptibleMemory()
        memory.stats.reads = 100
        memory.stats.writes = 50
        
        memory.reset_stats()
        
        assert memory.stats.reads == 0
        assert memory.stats.writes == 0
    
    def test_clear(self):
        """Test clearing all memory.

        Verifies that clear removes all stored data and resets statistics.
        """
        memory = CorruptibleMemory(corruption_rate=0.0)
        for i in range(10):
            memory.write(i, i)
        
        memory.clear()
        
        assert len(memory._storage) == 0
        assert memory.stats.reads == 0
    
    def test_corruption_rate_calculation(self):
        """Test corruption rate calculation in stats.

        Verifies that the corruption_rate property correctly calculates
        the ratio of corruptions to total operations.
        """
        stats = MemoryStats(reads=50, writes=50, corruptions=10)
        assert stats.corruption_rate == 0.1
    
    def test_corruption_rate_zero_division(self):
        """Test corruption rate with zero operations.

        Verifies that the corruption_rate property returns 0.0 when there
        are no operations, avoiding division by zero.
        """
        stats = MemoryStats()
        assert stats.corruption_rate == 0.0
    
    def test_various_data_types(self):
        """Test storing various data types.

        Verifies that the memory can correctly store and retrieve different
        Python data types including int, float, str, bool, list, dict, None, and bytes.
        """
        memory = CorruptibleMemory(corruption_rate=0.0)
        
        test_data = [
            (0, 42),
            (1, 3.14),
            (2, "hello"),
            (3, True),
            (4, [1, 2, 3]),
            (5, {"key": "value"}),
            (6, None),
            (7, b"bytes"),
        ]
        
        for addr, value in test_data:
            memory.write(addr, value)
        
        for addr, expected in test_data:
            _, value, _ = memory.read(addr)
            assert value == expected
