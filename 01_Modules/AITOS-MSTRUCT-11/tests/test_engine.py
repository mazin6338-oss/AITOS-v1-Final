import unittest
from datetime import datetime, timedelta
from implementation.engine import MStructEngine
import numpy as np

class TestMStructEngine(unittest.TestCase):
    
    def setUp(self):
        self.engine = MStructEngine(tick_size=0.0001, n_warmup=100)
        A = np.eye(6) * 0.9 + 0.1 / 6
        self.valid_params = {
            'A': A.tolist(),
            'means': np.zeros((6, 6)).tolist(),
            'covs': [np.eye(6).tolist() for _ in range(6)]
        }

    def generate_bar(self, t_offset, o, h, l, c, v=1000):
        base_time = datetime(2026, 8, 8, 12, 0)
        return {
            "time": (base_time + timedelta(hours=t_offset)).isoformat() + "Z",
            "open": o, "high": h, "low": l, "close": c, "volume": v,
            "instrument_id": "EURUSD", "timeframe": "H1"
        }

    def test_hmm_validation_valid(self):
        engine = MStructEngine(tick_size=0.0001, hmm_params=self.valid_params)
        self.assertTrue(engine.hmm_ready)

    def test_hmm_validation_invalid_dimensions(self):
        params = self.valid_params.copy()
        params['A'] = np.eye(5).tolist() # Wrong size
        engine = MStructEngine(tick_size=0.0001, hmm_params=params)
        self.assertFalse(engine.hmm_ready)

    def test_hmm_validation_negative_probs(self):
        params = self.valid_params.copy()
        A = np.eye(6)
        A[0, 0] = 1.1
        A[0, 1] = -0.1
        params['A'] = A.tolist()
        engine = MStructEngine(tick_size=0.0001, hmm_params=params)
        self.assertFalse(engine.hmm_ready)

    def test_hmm_validation_row_sum(self):
        params = self.valid_params.copy()
        A = np.eye(6)
        A[0, 0] = 0.5 # Sum is not 1
        params['A'] = A.tolist()
        engine = MStructEngine(tick_size=0.0001, hmm_params=params)
        self.assertFalse(engine.hmm_ready)

    def test_hmm_validation_nan_inf(self):
        params = self.valid_params.copy()
        params['means'][0][0] = float('nan')
        engine = MStructEngine(tick_size=0.0001, hmm_params=params)
        self.assertFalse(engine.hmm_ready)

    def test_hmm_validation_invalid_covariance(self):
        params = self.valid_params.copy()
        params['covs'][0] = np.zeros((6, 6)).tolist() # Det = 0
        engine = MStructEngine(tick_size=0.0001, hmm_params=params)
        self.assertFalse(engine.hmm_ready)

    def test_safe_indeterminate_behavior(self):
        # No params -> Indeterminate
        for i in range(120):
            res = self.engine.process_bar(self.generate_bar(i, 1.0, 1.1, 0.9, 1.0))
        self.assertEqual(res["regime_label"], "INDETERMINATE")
        self.assertEqual(res["belief_vector"][-1], 1.0)

    def test_deterministic_replay_with_params(self):
        bars = [self.generate_bar(i, 1.0 + i*0.001, 1.1 + i*0.001, 0.9 + i*0.001, 1.0 + i*0.001) for i in range(120)]
        
        engine1 = MStructEngine(tick_size=0.0001, hmm_params=self.valid_params)
        results1 = [engine1.process_bar(b) for b in bars]
        
        engine2 = MStructEngine(tick_size=0.0001, hmm_params=self.valid_params)
        results2 = [engine2.process_bar(b) for b in bars]
        
        for r1, r2 in zip(results1, results2):
            self.assertEqual(r1["belief_vector"], r2["belief_vector"])
            self.assertEqual(r1["regime_label"], r2["regime_label"])

    def test_adx_non_constant(self):
        # Trending bars
        for i in range(50):
            self.engine.process_bar(self.generate_bar(i, 1.0 + i*0.01, 1.1 + i*0.01, 0.9 + i*0.01, 1.0 + i*0.01))
        adx1 = self.engine.adx_buffer[-1] if self.engine.adx_buffer else None
        
        # Reversal
        for i in range(50, 100):
            self.engine.process_bar(self.generate_bar(i, 2.0 - i*0.01, 2.1 - i*0.01, 1.9 - i*0.01, 2.0 - i*0.01))
        adx2 = self.engine.adx_buffer[-1]
        
        self.assertNotEqual(adx1, adx2)

    def test_swing_delay_and_no_lookahead(self):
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
