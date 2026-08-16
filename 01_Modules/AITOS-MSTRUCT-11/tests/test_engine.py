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
            self.assertEqual(r1, r2)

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

    def test_invalid_ohlcv_is_skipped_without_state_mutation(self):
        self.engine.process_bar(self.generate_bar(0, 1.0, 1.1, 0.9, 1.0))
        state_before = self.engine.serialize()

        invalid_range = self.generate_bar(1, 1.0, 0.9, 1.1, 1.0)
        result = self.engine.process_bar(invalid_range)

        self.assertEqual(result["error"], "Invalid OHLCV")
        self.assertEqual(result["regime_label"], "INDETERMINATE")
        self.assertEqual(self.engine.serialize(), state_before)

        invalid_nan = self.generate_bar(1, 1.0, 1.1, 0.9, float('nan'))
        result = self.engine.process_bar(invalid_nan)

        self.assertEqual(result["error"], "Invalid OHLCV")
        self.assertEqual(self.engine.serialize(), state_before)

    def test_duplicate_timestamp_replaces_latest_bar_deterministically(self):
        engine = MStructEngine(tick_size=0.0001, hmm_params=self.valid_params)
        original_bars = [self.generate_bar(i, 1.0, 1.1, 0.9, 1.0) for i in range(101)]
        for bar in original_bars:
            engine.process_bar(bar)

        replacement = self.generate_bar(100, 1.0, 1.3, 0.8, 1.2)
        replacement_result = engine.process_bar(replacement)

        replay_engine = MStructEngine(tick_size=0.0001, hmm_params=self.valid_params)
        replay_bars = original_bars[:-1] + [replacement]
        for bar in replay_bars:
            replay_result = replay_engine.process_bar(bar)

        self.assertIsInstance(replacement_result, dict)
        self.assertEqual(replacement_result, replay_result)
        self.assertEqual(engine.serialize(), replay_engine.serialize())
        self.assertEqual(engine.bars[-1], replacement)

    def test_out_of_order_bar_is_rejected_without_state_mutation(self):
        for i in range(101):
            self.engine.process_bar(self.generate_bar(i, 1.0, 1.1, 0.9, 1.0))
        state_before = self.engine.serialize()

        out_of_order = self.generate_bar(99, 1.0, 1.2, 0.8, 1.1)
        out_of_order_result = self.engine.process_bar(out_of_order)

        self.assertEqual(out_of_order_result["error"], "Chronological error")
        self.assertEqual(self.engine.serialize(), state_before)

    def test_volume_sma_uses_the_latest_twenty_closed_bars(self):
        for i, volume in enumerate(range(1, 21)):
            self.engine.process_bar(self.generate_bar(i, 1.0, 1.1, 0.9, 1.0, v=volume))
        self.assertAlmostEqual(self.engine.volume_sma, sum(range(1, 21)) / 20.0)

        self.engine.process_bar(self.generate_bar(20, 1.0, 1.1, 0.9, 1.0, v=40))
        expected = sum(list(range(2, 21)) + [40]) / 20.0
        self.assertAlmostEqual(self.engine.volume_sma, expected)

    def test_warmup_requires_one_hundred_consumed_bars_before_hmm_inference(self):
        engine = MStructEngine(tick_size=0.0001, hmm_params=self.valid_params)
        for i in range(100):
            result = engine.process_bar(self.generate_bar(i, 1.0, 1.1, 0.9, 1.0))
        self.assertIsNone(result)
        self.assertEqual(engine.pi.tolist(), [0.0, 0.0, 0.0, 0.0, 0.0, 1.0])

        result = engine.process_bar(self.generate_bar(100, 1.0, 1.1, 0.9, 1.0))
        self.assertIsInstance(result, dict)
        self.assertNotEqual(result["belief_vector"], [0.0, 0.0, 0.0, 0.0, 0.0, 1.0])

    def test_f4_uses_z_scored_log_price_slope_and_zero_variance_guard(self):
        prices = np.array([1.0, 1.1, 1.3, 1.6, 2.0], dtype=np.float64)
        self.engine.confirmed_swings = [
            {'type': 'SH', 'index': i, 'price': float(price)}
            for i, price in enumerate(prices)
        ]
        features = self.engine._extract_features(self.generate_bar(0, 1.0, 1.1, 0.9, 1.0), 0, 0.0, 0.0)
        log_prices = np.log(prices)
        expected = np.polyfit(range(5), log_prices, 1)[0] / np.std(log_prices)
        self.assertAlmostEqual(features[3], expected)

        self.engine.confirmed_swings = [
            {'type': 'SH', 'index': i, 'price': 1.0}
            for i in range(5)
        ]
        features = self.engine._extract_features(self.generate_bar(0, 1.0, 1.1, 0.9, 1.0), 0, 0.0, 0.0)
        self.assertEqual(features[3], 0.0)

if __name__ == '__main__':
    unittest.main()
