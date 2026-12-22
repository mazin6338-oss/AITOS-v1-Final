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

    # --- A1 correction regression tests (ALGORITHM_DECISIONS.md Sec. 6) ---

    def _range_bars(self, n=130):
        """Oscillating range around 1.10 that confirms swing highs and lows."""
        bars = []
        for i in range(n):
            x = 1.10 + 0.002 * np.sin(i / 2.0)
            bars.append(self.generate_bar(i, x, x + 0.001, x - 0.001, x))
        return bars

    def _alerts(self, outputs):
        return [(i, o["alert"]["type"], o["alert"]["direction"])
                for i, o in enumerate(outputs) if o and "alert" in o]

    def test_bos_from_range_initiates_trend(self):
        outputs = [self.engine.process_bar(b) for b in self._range_bars(100)]
        self.assertEqual(self.engine.active_trend, 0)
        # Break decisively above the range.
        for i in range(100, 110):
            p = 1.115 + 0.001 * (i - 100)
            outputs.append(self.engine.process_bar(self.generate_bar(i, p, p + 0.0005, p - 0.0005, p + 0.0003)))
        first = next(a for a in self._alerts(outputs) if a[0] >= 100)
        self.assertEqual(first[1:], ("BOS", "BULLISH"))
        self.assertEqual(self.engine.active_trend, 1)
        last = outputs[-1]
        self.assertTrue(last["allow_long"])
        self.assertFalse(last["allow_short"])
        self.assertFalse(last["prefer_mean_reversion"])

    def test_bos_fires_once_per_swing(self):
        outputs = [self.engine.process_bar(b) for b in self._range_bars(130)]
        # Monotonic rally: no new swing high is confirmed, so only one BOS is allowed.
        for i in range(130, 160):
            p = 1.115 + 0.001 * (i - 130)
            outputs.append(self.engine.process_bar(self.generate_bar(i, p, p + 0.0005, p - 0.0005, p + 0.0003)))
        rally_alerts = [a for a in self._alerts(outputs) if a[0] >= 130]
        self.assertEqual(len(rally_alerts), 1)
        self.assertEqual(rally_alerts[0][1:], ("BOS", "BULLISH"))

    @staticmethod
    def _up_down_up(i):
        """Swinging path: uptrend to bar 300, downtrend to 450, uptrend after."""
        return (1.10 + 0.01 * np.sin(i / 15.0)
                + 0.0001 * min(i, 300)
                - 0.0002 * min(max(0, i - 300), 150)
                + 0.0003 * max(0, i - 450))

    def test_choch_is_reachable_and_reverses_trend(self):
        outputs = []
        trends = set()
        for i in range(600):
            c = self._up_down_up(i)
            outputs.append(self.engine.process_bar(self.generate_bar(i, c, c + 0.001, c - 0.001, c)))
            trends.add(self.engine.active_trend)
        kinds = {(a[1], a[2]) for a in self._alerts(outputs)}
        self.assertIn(("CHoCH", "BEARISH"), kinds)
        self.assertIn(("CHoCH", "BULLISH"), kinds)
        self.assertTrue({1, -1}.issubset(trends))

    def test_choch_alert_matches_trend_transition(self):
        previous = self.engine.active_trend
        choch_count = 0
        for i in range(600):
            c = self._up_down_up(i)
            out = self.engine.process_bar(self.generate_bar(i, c, c + 0.001, c - 0.001, c))
            current = self.engine.active_trend
            if out and out.get("alert", {}).get("type") == "CHoCH":
                choch_count += 1
                expected = 1 if out["alert"]["direction"] == "BULLISH" else -1
                self.assertEqual(previous, -expected)
                self.assertEqual(current, expected)
            elif current != previous:
                # The only non-CHoCH trend change allowed is initiation from RANGE via BOS.
                self.assertEqual(previous, 0)
                self.assertEqual(out["alert"]["type"], "BOS")
            previous = current
        self.assertGreaterEqual(choch_count, 2)

    def test_hmm_no_underflow_when_features_far_from_means(self):
        A = (np.eye(6) * 0.9 + 0.1 / 6).tolist()
        means = (np.ones((6, 6)) * 50.0)
        means[0] = np.ones(6) * 60.0 # Regime 0 is much further from the features
        params = {'A': A, 'means': means.tolist(), 'covs': [(np.eye(6) * 0.01).tolist() for _ in range(6)]}
        engine = MStructEngine(tick_size=0.0001, hmm_params=params)
        result = None
        for i in range(110):
            x = 1.10 + 0.0005 * i
            result = engine.process_bar(self.generate_bar(i, x, x + 0.001, x - 0.001, x))
        belief = np.array(result["belief_vector"])
        self.assertTrue(np.all(np.isfinite(belief)))
        self.assertAlmostEqual(belief.sum(), 1.0)
        # Previously all likelihoods underflowed to 0 and the belief collapsed to uniform.
        self.assertFalse(np.allclose(belief, 1.0 / 6.0))
        self.assertLess(belief[0], 1e-6)
        self.assertNotEqual(result["regime_label"], "UPTREND")

    def test_hmm_log_space_matches_direct_formula(self):
        rng = np.random.default_rng(7)
        A = (np.eye(6) * 0.7 + 0.3 / 6)
        means = rng.normal(0.0, 0.5, (6, 6))
        covs = [np.eye(6) * (0.5 + 0.1 * k) for k in range(6)]
        engine = MStructEngine(tick_size=0.0001, hmm_params={'A': A.tolist(), 'means': means.tolist(), 'covs': [c.tolist() for c in covs]})
        engine.pi = np.full(6, 1.0 / 6.0)
        f = rng.normal(0.0, 0.5, 6)

        pred = engine.pi @ A
        direct = np.array([
            np.exp(-0.5 * (f - means[k]) @ np.linalg.inv(covs[k]) @ (f - means[k]))
            / np.sqrt((2 * np.pi) ** 6 * np.linalg.det(covs[k]))
            for k in range(6)
        ]) * pred
        direct = np.clip(direct / direct.sum(), 1e-10, 1.0)
        direct = direct / direct.sum()

        engine._hmm_step(f)
        np.testing.assert_allclose(engine.pi, direct, rtol=1e-9, atol=1e-12)

if __name__ == '__main__':
    unittest.main()
