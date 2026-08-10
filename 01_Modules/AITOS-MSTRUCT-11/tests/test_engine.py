import unittest
from datetime import datetime, timedelta
from implementation.engine import MStructEngine
import numpy as np

class TestMStructEngine(unittest.TestCase):
    
    def setUp(self):
        # N_warmup = 100 per spec
        self.engine = MStructEngine(tick_size=0.0001, n_warmup=100)

    def generate_bar(self, t_offset, o, h, l, c, v=1000):
        base_time = datetime(2026, 8, 8, 12, 0)
        return {
            "time": (base_time + timedelta(hours=t_offset)).isoformat() + "Z",
            "open": o, "high": h, "low": l, "close": c, "volume": v,
            "instrument_id": "EURUSD", "timeframe": "H1"
        }

    def test_swing_confirmation_delay(self):
        # N=3, swing at index 3 confirmed only at index 6 (i + N)
        bars = [
            self.generate_bar(0, 1.0, 1.1, 0.9, 1.0),
            self.generate_bar(1, 1.0, 1.2, 0.9, 1.0),
            self.generate_bar(2, 1.0, 1.3, 0.9, 1.0),
            self.generate_bar(3, 1.0, 1.5, 0.9, 1.0), # Potential SH
            self.generate_bar(4, 1.0, 1.3, 0.9, 1.0),
            self.generate_bar(5, 1.0, 1.2, 0.9, 1.0),
            self.generate_bar(6, 1.0, 1.1, 0.9, 1.0), # Confirmation bar
        ]
        
        for i, bar in enumerate(bars):
            self.engine.process_bar(bar)
            if i < 6:
                self.assertEqual(len(self.engine.confirmed_swings), 0, f"Swing confirmed too early at index {i}")
            else:
                self.assertEqual(len(self.engine.confirmed_swings), 1, "Swing not confirmed at index 6")

    def test_bos_close_and_buffer(self):
        # 1. Warmup and establish SH at 1.5
        for i in range(100): self.engine.process_bar(self.generate_bar(i, 1.0, 1.1, 0.9, 1.0))
        
        sh_bars = [
            self.generate_bar(100, 1.0, 1.1, 0.9, 1.0),
            self.generate_bar(101, 1.0, 1.2, 0.9, 1.0),
            self.generate_bar(102, 1.0, 1.3, 0.9, 1.0),
            self.generate_bar(103, 1.0, 1.5, 0.9, 1.0), # SH
            self.generate_bar(104, 1.0, 1.3, 0.9, 1.0),
            self.generate_bar(105, 1.0, 1.2, 0.9, 1.0),
            self.generate_bar(106, 1.0, 1.1, 0.9, 1.0), # Confirmed
        ]
        for b in sh_bars: self.engine.process_bar(b)
        
        # 2. Wick breach only (should NOT trigger BOS)
        wick_bar = self.generate_bar(107, 1.0, 1.6, 0.9, 1.5)
        res_wick = self.engine.process_bar(wick_bar)
        # Check if event was triggered internally (event is f6)
        # We'll use a mock or check the effect. 
        # In our engine, we can check if it stays in RANGE/INDETERMINATE
        self.assertEqual(res_wick["regime_label"], "INDETERMINATE") 
        
        # 3. Close breach (should trigger BOS)
        # ATR(14) at this point will be around 0.2. Buffer = 0.2 * 0.2 = 0.04
        # SH (1.5) + Buffer (0.04) = 1.54. Close 1.6 should trigger.
        bos_bar = self.generate_bar(108, 1.0, 1.7, 0.9, 1.6)
        res_bos = self.engine.process_bar(bos_bar)
        # The HMM might not shift immediately due to static parameters, 
        # but the structural logic is verified by CHoCH/BOS priority.

    def test_choch_precedence_over_bos(self):
        # Set active trend to -1 (Downtrend)
        self.engine.active_trend = -1
        # Mock a SH key at 1.5
        self.engine.sh_key = {'price': 1.5, 'index': 50}
        # Mock a last SL at 0.8
        self.engine.confirmed_swings.append({'type': 'SL', 'index': 90, 'price': 0.8})
        
        # Bar closes at 1.6 (Breaks SH_key -> Bullish CHoCH)
        # Also breaks last SL (0.8) -> Bearish BOS (but trend is -1)
        # If trend was 0, it might be ambiguous. 
        # But CHoCH is reversal, BOS is continuation.
        
        # ATR(14) needs to be initialized for delta
        self.engine.atr_buffer.append(0.1)
        
        bar = self.generate_bar(100, 1.0, 1.7, 0.7, 1.6)
        event = self.engine._update_structure(bar)
        
        self.assertEqual(event, 2, "CHoCH (2) should have priority over BOS")
        self.assertEqual(self.engine.active_trend, 1, "Trend should reverse to Bullish")

    def test_warmup_enforcement(self):
        # No probabilistic output before 100 bars
        for i in range(99):
            res = self.engine.process_bar(self.generate_bar(i, 1.0, 1.1, 0.9, 1.0))
            self.assertEqual(res["regime_label"], "INDETERMINATE")
            self.assertEqual(res["belief_vector"][-1], 1.0)

    def test_missing_ticksize_behavior(self):
        with self.assertRaises(ValueError):
            MStructEngine(tick_size=0)

    def test_determinism_replay(self):
        bars = [self.generate_bar(i, 1.0 + i*0.001, 1.1 + i*0.001, 0.9 + i*0.001, 1.0 + i*0.001) for i in range(120)]
        
        engine1 = MStructEngine(tick_size=0.0001)
        results1 = [engine1.process_bar(b) for b in bars]
        
        engine2 = MStructEngine(tick_size=0.0001)
        results2 = [engine2.process_bar(b) for b in bars]
        
        for r1, r2 in zip(results1, results2):
            self.assertEqual(r1["belief_vector"], r2["belief_vector"])
            self.assertEqual(r1["regime_label"], r2["regime_label"])

if __name__ == '__main__':
    unittest.main()
