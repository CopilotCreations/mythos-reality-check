"""Tests for DriftingClock."""

import pytest
import time
from src.hardware.clock import DriftingClock, ClockAnomalyType, ClockStats


class TestDriftingClock:
    """Test cases for DriftingClock class."""
    
    def test_clock_creation_default_values(self):
        """Test clock is created with correct default values."""
        clock = DriftingClock()
        assert clock.anomaly_rate == 0.08
        assert clock.max_drift_seconds == 5.0
        assert clock.max_jump_seconds == 60.0
        assert clock.stats.time_queries == 0
    
    def test_clock_creation_custom_values(self):
        """Test clock can be created with custom values."""
        clock = DriftingClock(anomaly_rate=0.2, max_drift_seconds=10.0)
        assert clock.anomaly_rate == 0.2
        assert clock.max_drift_seconds == 10.0
    
    def test_now_returns_timestamp(self):
        """Test now() returns a timestamp."""
        clock = DriftingClock(anomaly_rate=0.0)
        timestamp, anomaly = clock.now()
        
        assert isinstance(timestamp, float)
        assert timestamp > 0
        assert anomaly == ClockAnomalyType.NONE
    
    def test_now_tracks_queries(self):
        """Test that time queries are tracked."""
        clock = DriftingClock(anomaly_rate=0.0)
        
        for _ in range(5):
            clock.now()
        
        assert clock.stats.time_queries == 5
    
    def test_now_with_anomaly(self):
        """Test now() with forced anomaly."""
        clock = DriftingClock(anomaly_rate=1.0)  # Always have anomaly
        timestamp, anomaly = clock.now()
        
        assert anomaly != ClockAnomalyType.NONE
        assert clock.stats.anomalies == 1
    
    def test_get_monotonic(self):
        """Test monotonic time always increases or stays same."""
        clock = DriftingClock(anomaly_rate=0.0)
        
        times = [clock.get_monotonic() for _ in range(10)]
        
        for i in range(1, len(times)):
            assert times[i] >= times[i-1]
    
    def test_sleep_normal(self):
        """Test sleep with no anomalies."""
        clock = DriftingClock(anomaly_rate=0.0)
        
        start = time.time()
        actual, anomaly = clock.sleep(0.05)
        elapsed = time.time() - start
        
        assert anomaly == ClockAnomalyType.NONE
        assert actual >= 0.04  # Allow some tolerance
    
    def test_sleep_with_anomaly(self):
        """Test sleep tracking anomalies."""
        clock = DriftingClock(anomaly_rate=1.0)
        clock.set_seed(42)
        
        actual, anomaly = clock.sleep(0.01)
        
        assert anomaly != ClockAnomalyType.NONE
    
    def test_get_elapsed(self):
        """Test elapsed time calculation."""
        clock = DriftingClock(anomaly_rate=0.0)
        
        start, _ = clock.now()
        time.sleep(0.01)
        elapsed = clock.get_elapsed(start)
        
        assert elapsed >= 0.01
    
    def test_get_health_report(self):
        """Test health report generation."""
        clock = DriftingClock()
        clock.stats.time_queries = 100
        clock.stats.anomalies = 10
        clock.stats.drifts = 4
        clock.stats.forward_jumps = 3
        clock.stats.backward_jumps = 2
        clock.stats.stutters = 1
        
        report = clock.get_health_report()
        
        assert report["component"] == "Clock"
        assert report["time_queries"] == 100
        assert report["anomalies"] == 10
        assert report["drifts"] == 4
    
    def test_health_report_unstable_status(self):
        """Test health report shows unstable when drift is high."""
        clock = DriftingClock()
        clock._accumulated_drift = 50.0  # Large drift
        
        report = clock.get_health_report()
        assert report["status"] == "unstable"
    
    def test_health_report_nominal_status(self):
        """Test health report shows nominal with low drift."""
        clock = DriftingClock()
        clock._accumulated_drift = 1.0
        
        report = clock.get_health_report()
        assert report["status"] == "nominal"
    
    def test_reset_stats(self):
        """Test statistics reset."""
        clock = DriftingClock()
        clock.stats.time_queries = 100
        clock.stats.anomalies = 10
        
        clock.reset_stats()
        
        assert clock.stats.time_queries == 0
        assert clock.stats.anomalies == 0
    
    def test_recalibrate(self):
        """Test clock recalibration."""
        clock = DriftingClock()
        clock._accumulated_drift = 100.0
        
        clock.recalibrate()
        
        assert clock._accumulated_drift == 0.0
    
    def test_anomaly_rate_calculation(self):
        """Test anomaly rate calculation in stats."""
        stats = ClockStats(time_queries=100, anomalies=10)
        assert stats.anomaly_rate == 0.1
    
    def test_anomaly_rate_zero_division(self):
        """Test anomaly rate with zero queries."""
        stats = ClockStats()
        assert stats.anomaly_rate == 0.0
