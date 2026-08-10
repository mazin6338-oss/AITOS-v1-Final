import unittest
from datetime import datetime, timedelta
from implementation.engine import MStructEngine
import numpy as np

class TestMStructEngine(unittest.TestCase):
    
    def setUp(self):
        self.engine = MStructEngine(tick_size=0.0001, n_warmup=100)

    def generate_bar(self, t_offset, o, h, l, c, v=1000):
        base_time = datetime(2026, 8, 8, 12, 0)
        return {
            "time": (base_time + timedelta(hours=t_offset)).isoformat() + "Z",
            "open": o, "high": h, "low": l, "close": c, "volume": v,
            "instrument_id": "EURUSD", "timeframe": "H1"
        }

    def test_adx_calculation(self):
        # Generate trending data to see ADX change
        for i in range(50):
            self.engine.process_bar(self.generate_bar(i, 1.0 + i*0.01, 1.1 + i*0.01, 0.9 + i*0.01, 1.0 + i*0.01))
        
        initial_adx = self.engine.adx_buffer[-1] if self.engine.adx_buffer else None
        
        for i in range(50, 100):
            self.engine.process_bar(self.generate_bar(i, 2.0 - i*0.01, 2.1 - i*0.01, 1.9 - i*0.01, 2.0 - i*0.01))
            
        final_adx = self.engine.adx_buffer[-1]
        self.assertNotEqual(initial_adx, final_adx, "ADX should not be constant")
        self.assertTrue(len(self.engine.adx_buffer) > 0)

    def test_hmm_parameter_configuration(self):
        # Missing parameters
        engine_no_params = MStructEngine(tick_size=0.0001)
        self.assertFalse(engine_no_params.hmm_ready)
        res = engine_no_params.process_bar(self.generate_bar(0, 1.0, 1.1, 0.9, 1.0))
        self.assertEqual(res["regime_label"], "INDETERMINATE")

        # Valid parameters
        params = {
            'means': np.zeros((6, 6)).tolist(),
            'covs': [np.eye(6).tolist() for _ in range(6)]
        }
        engine_with_params = MStructEngine(tick_size=0.0001, hmm_params=params)
        self.assertTrue(engine_with_params.hmm_ready)

    def test_output_mapping_contracts(self):
        # Establish a SH and run enough bars for warmup
        for i in range(100):
            self.engine.process_bar(self.generate_bar(i, 1.0, 1.1, 0.9, 1.0))
            
        # Add a SH
        sh_bars = [
            self.generate_bar(100, 1.0, 1.5, 0.9, 1.0),
            self.generate_bar(101, 1.0, 1.1, 0.9, 1.0),
            self.generate_bar(102, 1.0, 1.1, 0.9, 1.0),
            self.generate_bar(103, 1.0, 1.1, 0.9, 1.0), # Confirmed
        ]
        for b in sh_bars: res = self.engine.process_bar(b)
        
        # Verify KeyLevels mapping
        self.assertEqual(res["resistance"], 1.5)
        self.assertEqual(res["bos_up"], 1.5)
        
        # Verify StrategyBias fields
        self.assertIn("allow_long", res)
        self.assertIn("allow_short", res)
        self.assertIn("prefer_mean_reversion", res)
        self.assertIn("entropy", res)

    def test_chronological_error_persistence(self):
        self.engine.process_bar(self.generate_bar(10, 1.0, 1.1, 0.9, 1.0))
        res = self.engine.process_bar(self.generate_bar(5, 1.0, 1.1, 0.9, 1.0))
        self.assertIn("error", res)
        self.assertEqual(res["error"], "Chronological error")

    def test_determinism_replay(self):
        bars = [self.generate_bar(i, 1.0 + i*0.001, 1.1 + i*0.001, 0.9 + i*0.001, 1.0 + i*0.001) for i in range(120)]
        engine1 = MStructEngine(tick_size=0.0001)
        results1 = [engine1.process_bar(b) for b in bars]
        engine2 = MStructEngine(tick_size=0.0001)
        results2 = [engine2.process_bar(b) for b in bars]
        for r1, r2 in zip(results1, results2):
            self.assertEqual(r1["belief_vector"], r2["belief_vector"])
            self.assertEqual(r1["regime_label"], r2["regime_label"])

    def test_swing_confirmation_delay(self):
        # N=3
        bars = [
            self.generate_bar(0, 1.0, 1.1, 0.9, 1.0),
            self.generate_bar(1, 1.0, 1.2, 0.9, 1.0),
            self.generate_bar(2, 1.0, 1.3, 0.9, 1.0),
            self.generate_bar(3, 1.0, 1.5, 0.9, 1.0), # Potential SH
            self.generate_bar(4, 1.0, 1.3, 0.9, 1.0),
            self.generate_bar(5, 1.0, 1.2, 0.9, 1.0),
            self.generate_bar(6, 1.0, 1.1, 0.9, 1.0), # Confirmed
        ]
        for i, bar in enumerate(bars):
            self.engine.process_bar(bar)
            if i < 6:
                self.assertEqual(len(self.engine.confirmed_swings), 0)
            else:
                self.assertEqual(len(self.engine.confirmed_swings), 1)

if __name__ == '__main__':
    unittest.main()
