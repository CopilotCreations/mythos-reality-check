"""Drifting clock simulation with non-monotonic behavior."""

import random
import time
from dataclasses import dataclass, field
from typing import Any, Optional
from enum import Enum


class ClockAnomalyType(Enum):
    """Types of clock anomalies that can occur."""
    NONE = "none"
    DRIFT = "drift"
    JUMP_FORWARD = "jump_forward"
    JUMP_BACKWARD = "jump_backward"
    STUTTER = "stutter"


@dataclass
class ClockStats:
    """Statistics tracking for clock operations."""
    time_queries: int = 0
    anomalies: int = 0
    drifts: int = 0
    forward_jumps: int = 0
    backward_jumps: int = 0
    stutters: int = 0
    
    @property
    def anomaly_rate(self) -> float:
        """Calculate actual anomaly rate."""
        if self.time_queries == 0:
            return 0.0
        return self.anomalies / self.time_queries


@dataclass
class DriftingClock:
    """
    A clock with non-monotonic behavior.
    
    The clock may drift, jump forward or backward in time, or stutter,
    making time-based operations unreliable.
    """
    anomaly_rate: float = 0.08
    max_drift_seconds: float = 5.0
    max_jump_seconds: float = 60.0
    stats: ClockStats = field(default_factory=ClockStats)
    _base_time: float = field(default_factory=time.time)
    _accumulated_drift: float = 0.0
    _last_reported_time: float = 0.0
    _random: random.Random = field(default_factory=random.Random)
    
    def __post_init__(self) -> None:
        """Initialize the clock's last reported time to the base time."""
        self._last_reported_time = self._base_time
    
    def set_seed(self, seed: int) -> None:
        """Set random seed for reproducible behavior.

        Args:
            seed: The seed value for the random number generator.
        """
        self._random.seed(seed)
    
    def _should_have_anomaly(self) -> bool:
        """Determine if an anomaly should occur.

        Returns:
            True if an anomaly should occur based on the configured rate.
        """
        return self._random.random() < self.anomaly_rate
    
    def _get_anomaly_type(self) -> ClockAnomalyType:
        """Determine what type of anomaly to produce.

        Returns:
            The type of anomaly to apply (DRIFT, JUMP_FORWARD, JUMP_BACKWARD, or STUTTER).
        """
        roll = self._random.random()
        if roll < 0.4:
            return ClockAnomalyType.DRIFT
        elif roll < 0.6:
            return ClockAnomalyType.JUMP_FORWARD
        elif roll < 0.8:
            return ClockAnomalyType.JUMP_BACKWARD
        else:
            return ClockAnomalyType.STUTTER
    
    def now(self) -> tuple[float, ClockAnomalyType]:
        """Get the current time, which may be affected by anomalies.

        Returns:
            tuple[float, ClockAnomalyType]: A tuple containing the reported
                timestamp and the type of anomaly that occurred (if any).
        """
        self.stats.time_queries += 1
        
        real_time = time.time()
        reported_time = real_time + self._accumulated_drift
        anomaly_type = ClockAnomalyType.NONE
        
        if self._should_have_anomaly():
            self.stats.anomalies += 1
            anomaly_type = self._get_anomaly_type()
            
            if anomaly_type == ClockAnomalyType.DRIFT:
                self.stats.drifts += 1
                drift = self._random.uniform(-self.max_drift_seconds, self.max_drift_seconds)
                self._accumulated_drift += drift
                reported_time += drift
                
            elif anomaly_type == ClockAnomalyType.JUMP_FORWARD:
                self.stats.forward_jumps += 1
                jump = self._random.uniform(1, self.max_jump_seconds)
                reported_time += jump
                
            elif anomaly_type == ClockAnomalyType.JUMP_BACKWARD:
                self.stats.backward_jumps += 1
                jump = self._random.uniform(1, self.max_jump_seconds)
                reported_time = max(0, reported_time - jump)
                
            elif anomaly_type == ClockAnomalyType.STUTTER:
                self.stats.stutters += 1
                reported_time = self._last_reported_time
        
        self._last_reported_time = reported_time
        return (reported_time, anomaly_type)
    
    def get_monotonic(self) -> float:
        """Get a monotonically increasing time value.

        This attempts to provide a more stable time source, but may still
        be affected by drift.

        Returns:
            float: A timestamp that should always be >= previous values.
        """
        current, _ = self.now()
        if current < self._last_reported_time:
            return self._last_reported_time
        return current
    
    def sleep(self, seconds: float) -> tuple[float, ClockAnomalyType]:
        """Sleep for approximately the specified duration.

        The actual sleep duration may be affected by clock anomalies.

        Args:
            seconds: Desired sleep duration in seconds.

        Returns:
            tuple[float, ClockAnomalyType]: A tuple containing the actual
                sleep duration and the type of anomaly that occurred (if any).
        """
        start_time = time.time()
        anomaly_type = ClockAnomalyType.NONE
        actual_duration = seconds
        
        if self._should_have_anomaly():
            self.stats.anomalies += 1
            anomaly_type = self._get_anomaly_type()
            
            if anomaly_type == ClockAnomalyType.DRIFT:
                self.stats.drifts += 1
                drift_factor = self._random.uniform(0.5, 2.0)
                actual_duration = seconds * drift_factor
                
            elif anomaly_type == ClockAnomalyType.JUMP_FORWARD:
                self.stats.forward_jumps += 1
                actual_duration = max(0.001, seconds * 0.1)
                
            elif anomaly_type == ClockAnomalyType.JUMP_BACKWARD:
                self.stats.backward_jumps += 1
                actual_duration = seconds * self._random.uniform(1.5, 3.0)
                
            elif anomaly_type == ClockAnomalyType.STUTTER:
                self.stats.stutters += 1
                actual_duration = seconds
        
        time.sleep(max(0.001, min(actual_duration, 10.0)))
        
        end_time = time.time()
        return (end_time - start_time, anomaly_type)
    
    def get_elapsed(self, start_time: float) -> float:
        """Calculate elapsed time since start_time.

        Args:
            start_time: The starting timestamp.

        Returns:
            float: Elapsed time in seconds (may be negative due to anomalies).
        """
        current, _ = self.now()
        return current - start_time
    
    def get_health_report(self) -> dict[str, Any]:
        """Generate a health report for the clock.

        Returns:
            dict[str, Any]: A dictionary containing clock health metrics including
                time queries, anomaly counts, drift information, and status.
        """
        return {
            "component": "Clock",
            "time_queries": self.stats.time_queries,
            "anomalies": self.stats.anomalies,
            "drifts": self.stats.drifts,
            "forward_jumps": self.stats.forward_jumps,
            "backward_jumps": self.stats.backward_jumps,
            "stutters": self.stats.stutters,
            "accumulated_drift": self._accumulated_drift,
            "anomaly_rate_configured": self.anomaly_rate,
            "anomaly_rate_actual": self.stats.anomaly_rate,
            "status": "unstable" if abs(self._accumulated_drift) > 30 else "nominal"
        }
    
    def reset_stats(self) -> None:
        """Reset clock statistics to initial values."""
        self.stats = ClockStats()
    
    def recalibrate(self) -> None:
        """Attempt to recalibrate the clock by resetting drift.

        Resets accumulated drift to zero and updates the base time
        to the current system time.
        """
        self._accumulated_drift = 0.0
        self._base_time = time.time()
        self._last_reported_time = self._base_time
