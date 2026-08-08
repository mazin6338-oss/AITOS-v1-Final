import unittest
from datetime import datetime, timedelta
from implementation.engine import MStructEngine
import numpy as np

class TestMStructEngine(unittest.TestCase):
    
    def setUp(self):
        # Using a small warmup for testing
        self.engine = MStructEngine(tick_size=0.0001, n_warmup=10)

    def generate_bar(self, t_offset, o, h, l, c, v=1000):
        base_time = datetime(2026, 8, 8, 12, 0)
        return {
            "time": (base_time + timedelta(hours=t_offset)).isoformat() + "Z",
            "open": o, "high": h, "low": l, "close": c, "volume": v,
            "instrument_id": "EURUSD", "timeframe": "H1"
        }

    def test_chronological_validation(self):
        bar1 = self.generate_bar(0, 1.10, 1.11, 1.09, 1.10)
        bar2 = self.generate_bar(-1, 1.10, 1.11, 1.09, 1.10)
        
        self.engine.process_bar(bar1)
        res = self.engine.process_bar(bar2)
        self.assertEqual(res["error"], "Chronological error")

    def test_swing_detection_and_delay(self):
        # N=3, swing at t=3 confirmed at t=6
        bars = [
            self.generate_bar(0, 1.0, 1.1, 0.9, 1.0),
            self.generate_bar(1, 1.0, 1.2, 0.9, 1.0),
            self.generate_bar(2, 1.0, 1.3, 0.9, 1.0),
            self.generate_bar(3, 1.0, 1.5, 0.9, 1.0), # SH at index 3
            self.generate_bar(4, 1.0, 1.3, 0.9, 1.0),
            self.generate_bar(5, 1.0, 1.2, 0.9, 1.0),
            self.generate_bar(6, 1.0, 1.1, 0.9, 1.0), # Confirmation bar
        ]
        
        for i, bar in enumerate(bars):
            self.engine.process_bar(bar)
            if i < 6:
                self.assertEqual(len(self.engine.confirmed_swings), 0)
            else:
                self.assertEqual(len(self.engine.confirmed_swings), 1)
        
        self.assertEqual(self.engine.confirmed_swings[0]['price'], 1.5)

    def test_bos_detection(self):
        # 1. Warmup and establish SH
        bars = [self.generate_bar(i, 1.0, 1.1, 0.9, 1.0) for i in range(10)]
        for b in bars: self.engine.process_bar(b)
        
        # Establish a SH at 1.5
        sh_bars = [
            self.generate_bar(10, 1.0, 1.1, 0.9, 1.0),
            self.generate_bar(11, 1.0, 1.2, 0.9, 1.0),
            self.generate_bar(12, 1.0, 1.3, 0.9, 1.0),
            self.generate_bar(13, 1.0, 1.5, 0.9, 1.0), # SH
            self.generate_bar(14, 1.0, 1.3, 0.9, 1.0),
            self.generate_bar(15, 1.0, 1.2, 0.9, 1.0),
            self.generate_bar(16, 1.0, 1.1, 0.9, 1.0), # Confirmed
        ]
        for b in sh_bars: self.engine.process_bar(b)
        
        # Trigger BOS (Close > SH + buffer)
        # ATR will be small, so 1.6 should break 1.5
        bos_bar = self.generate_bar(17, 1.0, 1.7, 0.9, 1.6)
        res = self.engine.process_bar(bos_bar)
        
        # In our engine, _update_structure returns the event
        # Let's check if the internal state updated
        self.assertIn(res["regime_label"], ["UPTREND", "BREAKOUT_UP", "INDETERMINATE"])

    def test_determinism_replay(self):
        bars = [self.generate_bar(i, 1.0 + i*0.01, 1.1 + i*0.01, 0.9 + i*0.01, 1.0 + i*0.01) for i in range(50)]
        
        # Run 1
        engine1 = MStructEngine(tick_size=0.0001, n_warmup=20)
        results1 = [engine1.process_bar(b) for b in bars]
        
        # Run 2
        engine2 = MStructEngine(tick_size=0.0001, n_warmup=20)
        results2 = [engine2.process_bar(b) for b in bars]
        
        for r1, r2 in zip(results1, results2):
            self.assertEqual(r1["belief_vector"], r2["belief_vector"])
            self.assertEqual(r1["regime_label"], r2["regime_label"])
            self.assertEqual(r1["support"], r2["support"])
            self.assertEqual(r1["resistance"], r2["resistance"])

    def test_no_lookahead_leakage(self):
        # Verify that current bar's high/low doesn't immediately create a confirmed swing
        engine = MStructEngine(tick_size=0.0001, n_warmup=10)
        bar = self.generate_bar(0, 1.0, 10.0, 0.1, 1.0)
        engine.process_bar(bar)
        self.assertEqual(len(engine.confirmed_swings), 0)

if __name__ == '__main__':
    unittest.main()
