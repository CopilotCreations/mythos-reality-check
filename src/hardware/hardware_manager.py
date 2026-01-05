"""Hardware manager that coordinates all virtual hardware components."""

from dataclasses import dataclass, field
from typing import Any, Optional

from .cpu import UnreliableCPU
from .memory import CorruptibleMemory
from .clock import DriftingClock


@dataclass
class HardwareManager:
    """
    Central manager for all virtual hardware components.
    
    Provides a unified interface to CPU, Memory, and Clock subsystems.
    """
    cpu: UnreliableCPU = field(default_factory=UnreliableCPU)
    memory: CorruptibleMemory = field(default_factory=CorruptibleMemory)
    clock: DriftingClock = field(default_factory=DriftingClock)
    
    def set_seed(self, seed: int) -> None:
        """Set random seeds for all hardware components for reproducible behavior.

        Args:
            seed: The base seed value. CPU uses seed, memory uses seed+1,
                clock uses seed+2.
        """
        self.cpu.set_seed(seed)
        self.memory.set_seed(seed + 1)
        self.clock.set_seed(seed + 2)
    
    def get_full_health_report(self) -> dict[str, Any]:
        """
        Generate a comprehensive health report for all hardware.
        
        Returns:
            Dictionary containing health reports from all components
        """
        cpu_report = self.cpu.get_health_report()
        memory_report = self.memory.get_health_report()
        clock_report = self.clock.get_health_report()
        
        overall_status = "nominal"
        if any(r.get("status") != "nominal" for r in [cpu_report, memory_report, clock_report]):
            overall_status = "degraded"
        
        return {
            "overall_status": overall_status,
            "cpu": cpu_report,
            "memory": memory_report,
            "clock": clock_report,
            "summary": {
                "total_cpu_instructions": cpu_report["instructions_executed"],
                "total_memory_operations": memory_report["reads"] + memory_report["writes"],
                "total_time_queries": clock_report["time_queries"],
                "total_failures": (
                    cpu_report["instructions_failed"] +
                    memory_report["corruptions"] +
                    clock_report["anomalies"]
                )
            }
        }
    
    def reset_all_stats(self) -> None:
        """Reset statistics on all hardware components.

        Clears instruction counts, failure counts, and other metrics
        tracked by CPU, memory, and clock subsystems.
        """
        self.cpu.reset_stats()
        self.memory.reset_stats()
        self.clock.reset_stats()
    
    def recalibrate_clock(self) -> None:
        """Recalibrate the system clock.

        Resets drift and synchronizes the virtual clock to reduce
        time anomalies.
        """
        self.clock.recalibrate()
    
    def clear_memory(self) -> None:
        """Clear all memory contents.

        Removes all stored data from the virtual memory subsystem.
        """
        self.memory.clear()
