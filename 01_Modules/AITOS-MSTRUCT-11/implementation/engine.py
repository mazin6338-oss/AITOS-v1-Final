import numpy as np
from typing import List, Dict, Optional

class MStructEngine:
    """
    AITOS-MSTRUCT-11: Market Structure Engine
    Core deterministic engine for structural analysis and regime classification.
    Strictly conforms to Step 03 Algorithm Specification.
    """
    
    def __init__(self, tick_size: float, n_warmup: int = 100, n_swing: int = 3, gamma_bos: float = 0.2, hmm_params: Optional[Dict] = None):
        if tick_size <= 0:
            raise ValueError("TickSize metadata is required and must be positive.")
        
        self.tick_size = tick_size
        self.n_warmup = n_warmup
        self.n_swing = n_swing
        self.gamma_bos = gamma_bos
        
        # State tracking
        self.bars: List[Dict] = []
        self.confirmed_swings: List[Dict] = [] # List of {type: 'SH'|'SL', index: int, price: float}
        self.active_trend = 0 # +1: Uptrend, -1: Downtrend, 0: Range
        self.sh_max: Optional[Dict] = None
        self.sl_min: Optional[Dict] = None
        self.sl_key: Optional[Dict] = None
        self.sh_key: Optional[Dict] = None
        self.broken_sh_index: Optional[int] = None # Index of the last swing high already broken (BOS/CHoCH)
        self.broken_sl_index: Optional[int] = None # Index of the last swing low already broken (BOS/CHoCH)
        self.support: float = 0.0
        self.resistance: float = 0.0

        # Indicators
        self.tr_buffer: List[float] = []
        self.atr_buffer: List[float] = []
        self.dm_pos_buffer: List[float] = []
        self.dm_neg_buffer: List[float] = []
        self.adx_buffer: List[float] = []
        self.volume_buffer: List[float] = []
        self.volume_sma: Optional[float] = None
        
        # HMM State
        self.states = ["UPTREND", "DOWNTREND", "RANGE", "BREAKOUT_UP", "BREAKOUT_DOWN", "INDETERMINATE"]
        self.pi = np.array([0.0, 0.0, 0.0, 0.0, 0.0, 1.0]) # Start as INDETERMINATE
        
        # HMM Parameters (Externally Configured - No Fabrication)
        self.A = None
        self.means = None
        self.covs = None
        self.hmm_ready = False
        
        if hmm_params:
            self.hmm_ready = self._validate_hmm_params(hmm_params)

    def _validate_hmm_params(self, params: Dict) -> bool:
        """
        Strictly validate HMM parameters according to the engineering contract.
        Returns True if all parameters are valid, False otherwise.
        """
        try:
            # 1. Transition Matrix A (6x6)
            A = np.array(params['A'], dtype=np.float64)
            if A.shape != (6, 6): return False
            if not np.all(np.isfinite(A)): return False
            if np.any(A < 0): return False
            if not np.allclose(A.sum(axis=1), 1.0, atol=1e-6): return False
            
            # 2. Gaussian Means (6 regimes x 6 features)
            means = np.array(params['means'], dtype=np.float64)
            if means.shape != (6, 6): return False
            if not np.all(np.isfinite(means)): return False
            
            # 3. Gaussian Covariances (6 regimes x 6x6 matrices)
            covs = [np.array(c, dtype=np.float64) for c in params['covs']]
            if len(covs) != 6: return False
            for c in covs:
                if c.shape != (6, 6): return False
                if not np.all(np.isfinite(c)): return False
                # Must be positive definite for likelihood calculation (determinant > 0)
                if np.linalg.det(c) <= 0: return False
            
            self.A = A
            self.means = means
            self.covs = covs
            return True
        except (KeyError, ValueError, np.linalg.LinAlgError, TypeError):
            return False

    def process_bar(self, bar: Dict) -> Dict:
        """Process a single closed bar and return state update."""
        # 1. Validation
        if not self._is_valid_ohlcv(bar):
            return self._generate_output(bar, error="Invalid OHLCV")
        if self.bars and bar['time'] < self.bars[-1]['time']:
            return self._generate_output(bar, error="Chronological error")

        if self.bars and bar['time'] == self.bars[-1]['time']:
            history = self.bars[:-1] + [bar]
            self._reset_runtime_state()
            output = None
            for replay_bar in history:
                output = self._process_accepted_bar(replay_bar)
            return output

        return self._process_accepted_bar(bar)

    def _reset_runtime_state(self):
        self.bars = []
        self.confirmed_swings = []
        self.active_trend = 0
        self.sh_max = None
        self.sl_min = None
        self.sl_key = None
        self.sh_key = None
        self.broken_sh_index = None
        self.broken_sl_index = None
        self.support = 0.0
        self.resistance = 0.0
        self.tr_buffer = []
        self.atr_buffer = []
        self.dm_pos_buffer = []
        self.dm_neg_buffer = []
        self.adx_buffer = []
        self.volume_buffer = []
        self.volume_sma = None
        self.pi = np.array([0.0, 0.0, 0.0, 0.0, 0.0, 1.0])

    def _process_accepted_bar(self, bar: Dict) -> Optional[Dict]:
        # 2. Indicators
        self._update_indicators(bar)
        
        # Capture support/resistance from bar t-1 for feature extraction (Leakage Protection)
        prev_support = self.support
        prev_resistance = self.resistance
        
        self.bars.append(bar)
        t = len(self.bars) - 1
        
        # 3. Swing Detection
        if t >= 2 * self.n_swing:
            self._detect_swings(t - self.n_swing)
            
        # 4. Structural State & Events
        event = 0 # f6 encoding
        if t >= self.n_warmup:
            event = self._update_structure(bar)
            
        # 5. Feature Extraction
        f = self._extract_features(bar, event, prev_support, prev_resistance)
        
        # 6. HMM Inference (Only if parameters are valid and warm-up is complete)
        if t >= self.n_warmup and self.hmm_ready:
            self._hmm_step(f)
        else:
            self.pi = np.array([0.0, 0.0, 0.0, 0.0, 0.0, 1.0])

        if t < self.n_warmup:
            return None

        return self._generate_output(bar, event=event)

    def _is_valid_ohlcv(self, bar: Dict) -> bool:
        try:
            values = [bar['open'], bar['high'], bar['low'], bar['close'], bar['volume']]
            if not all(np.isfinite(value) for value in values):
                return False
            return bar['high'] >= bar['low']
        except (KeyError, TypeError):
            return False

    def _update_indicators(self, bar: Dict):
        h, l = bar['high'], bar['low']
        self.volume_buffer.append(float(bar['volume']))
        if len(self.volume_buffer) >= 20:
            self.volume_sma = sum(self.volume_buffer[-20:]) / 20.0
        if h == l:
            h += self.tick_size / 2
            l -= self.tick_size / 2

        if not self.bars:
            self.tr_buffer.append(h - l)
            self.dm_pos_buffer.append(0.0)
            self.dm_neg_buffer.append(0.0)
            return

        prev_bar = self.bars[-1]
        tr = max(h - l, abs(h - prev_bar['close']), abs(l - prev_bar['close']))
        self.tr_buffer.append(tr)
        
        up_move = h - prev_bar['high']
        down_move = prev_bar['low'] - l
        
        dm_pos = up_move if up_move > down_move and up_move > 0 else 0.0
        dm_neg = down_move if down_move > up_move and down_move > 0 else 0.0
        self.dm_pos_buffer.append(dm_pos)
        self.dm_neg_buffer.append(dm_neg)
        
        if len(self.tr_buffer) == 14:
            self.atr = sum(self.tr_buffer) / 14
            self.smooth_dm_pos = sum(self.dm_pos_buffer) / 14
            self.smooth_dm_neg = sum(self.dm_neg_buffer) / 14
            self.atr_buffer.append(self.atr)
        elif len(self.tr_buffer) > 14:
            self.atr = (self.atr * 13 + tr) / 14
            self.smooth_dm_pos = (self.smooth_dm_pos * 13 + dm_pos) / 14
            self.smooth_dm_neg = (self.smooth_dm_neg * 13 + dm_neg) / 14
            self.atr_buffer.append(self.atr)
            
            if self.atr > 0:
                di_pos = 100 * (self.smooth_dm_pos / self.atr)
                di_neg = 100 * (self.smooth_dm_neg / self.atr)
                dx = 100 * abs(di_pos - di_neg) / (di_pos + di_neg) if (di_pos + di_neg) > 0 else 0.0
                
                if not self.adx_buffer:
                    self.adx = dx
                    self.adx_buffer.append(self.adx)
                else:
                    self.adx = (self.adx * 13 + dx) / 14
                    self.adx_buffer.append(self.adx)

    def _detect_swings(self, i: int):
        n = self.n_swing
        target_high = self.bars[i]['high']
        target_low = self.bars[i]['low']
        is_sh = True
        is_sl = True
        for j in range(i - n, i + n + 1):
            if i == j: continue
            if self.bars[j]['high'] >= target_high:
                if self.bars[j]['high'] > target_high or j < i: is_sh = False
            if self.bars[j]['low'] <= target_low:
                if self.bars[j]['low'] < target_low or j < i: is_sl = False
        if is_sh:
            self.confirmed_swings.append({'type': 'SH', 'index': i, 'price': target_high})
            self.resistance = target_high
        if is_sl:
            self.confirmed_swings.append({'type': 'SL', 'index': i, 'price': target_low})
            self.support = target_low

    def _update_structure(self, bar: Dict) -> int:
        if not self.atr_buffer: return 0
        delta = self.gamma_bos * self.atr_buffer[-1]
        close = bar['close']
        event = 0
        last_sh = next((s for s in reversed(self.confirmed_swings) if s['type'] == 'SH'), None)
        last_sl = next((s for s in reversed(self.confirmed_swings) if s['type'] == 'SL'), None)
        # A confirmed swing can be broken at most once (Step 03 Sec. 9, A1 correction).
        sh_breakable = last_sh is not None and last_sh['index'] != self.broken_sh_index
        sl_breakable = last_sl is not None and last_sl['index'] != self.broken_sl_index
        choch_bull = self.active_trend == -1 and self.sh_key is not None and close > self.sh_key['price'] + delta
        choch_bear = self.active_trend == 1 and self.sl_key is not None and close < self.sl_key['price'] - delta
        bos_bull = self.active_trend >= 0 and sh_breakable and close > last_sh['price'] + delta
        bos_bear = self.active_trend <= 0 and sl_breakable and close < last_sl['price'] - delta
        new_trend = self.active_trend
        if choch_bull:
            new_trend = 1
            event = 2
        elif choch_bear:
            new_trend = -1
            event = -2
        elif bos_bull:
            event = 1
            if self.active_trend == 0:
                new_trend = 1 # Trend initiation: RANGE -> UPTREND (Step 03 Sec. 8)
        elif bos_bear:
            event = -1
            if self.active_trend == 0:
                new_trend = -1 # Trend initiation: RANGE -> DOWNTREND (Step 03 Sec. 8)
        # Mark the swings this close has broken so they cannot emit again.
        if event > 0 and last_sh is not None and close > last_sh['price'] + delta:
            self.broken_sh_index = last_sh['index']
        if event < 0 and last_sl is not None and close < last_sl['price'] - delta:
            self.broken_sl_index = last_sl['index']
        if new_trend != self.active_trend:
            # Trend change: restart extreme and key-swing tracking from this bar.
            self.active_trend = new_trend
            self.sh_max = None
            self.sl_min = None
            self.sh_key = None
            self.sl_key = None
        if self.active_trend == 1:
            if not self.sh_max or bar['high'] > self.sh_max['price']:
                self.sh_max = {'price': bar['high'], 'index': len(self.bars)-1}
                self.sl_key = next((s for s in reversed(self.confirmed_swings) if s['type'] == 'SL' and s['index'] < self.sh_max['index']), None)
        elif self.active_trend == -1:
            if not self.sl_min or bar['low'] < self.sl_min['price']:
                self.sl_min = {'price': bar['low'], 'index': len(self.bars)-1}
                self.sh_key = next((s for s in reversed(self.confirmed_swings) if s['type'] == 'SH' and s['index'] < self.sl_min['index']), None)
        return event

    def _extract_features(self, bar: Dict, event: int, prev_support: float, prev_resistance: float) -> np.ndarray:
        f1 = sum(1 for i in range(max(0, len(self.bars)-11), len(self.bars)-1) if self.bars[i+1]['high'] > self.bars[i]['high']) / 10.0
        f2 = sum(1 for i in range(max(0, len(self.bars)-11), len(self.bars)-1) if self.bars[i+1]['low'] > self.bars[i]['low']) / 10.0
        denom = prev_resistance - prev_support
        f3 = (bar['close'] - prev_support) / denom if denom > 0 else 0.5
        if len(self.confirmed_swings) >= 5:
            y = np.array([s['price'] for s in self.confirmed_swings[-5:]], dtype=np.float64)
            x = list(range(5))
            log_prices = np.log(y)
            slope = np.polyfit(x, log_prices, 1)[0]
            std_log_prices = float(np.std(log_prices))
            f4 = slope / std_log_prices if std_log_prices > 0.0 else 0.0
        else:
            f4 = 0.0
        f5 = self.adx_buffer[-1] / 100.0 if self.adx_buffer else 0.5
        f6 = float(event)
        return np.array([f1, f2, f3, f4, f5, f6])

    def _hmm_step(self, f: np.ndarray):
        pred = self.pi @ self.A
        # Log-space correction (Step 03 Sec. 13): avoids underflow when every
        # Gaussian likelihood is far below the smallest positive float64.
        log_lik = np.empty(6)
        for k in range(6):
            diff = f - self.means[k]
            _, logdet = np.linalg.slogdet(self.covs[k])
            mahalanobis = float(diff @ np.linalg.solve(self.covs[k], diff))
            log_lik[k] = -0.5 * (mahalanobis + logdet + 6 * np.log(2 * np.pi))
        with np.errstate(divide='ignore'):
            log_post = np.log(pred) + log_lik
        log_post -= np.max(log_post)
        self.pi = np.exp(log_post)
        self.pi = self.pi / self.pi.sum()
        self.pi = np.clip(self.pi, 1e-10, 1.0)
        self.pi = self.pi / self.pi.sum()

    def _generate_output(self, bar: Dict, event: int = 0, error: str = None) -> Dict:
        regime_idx = np.argmax(self.pi)
        entropy = max(0.0, -float(np.sum(self.pi * np.log2(self.pi + 1e-12))))
        last_sh = next((s for s in reversed(self.confirmed_swings) if s['type'] == 'SH'), None)
        last_sl = next((s for s in reversed(self.confirmed_swings) if s['type'] == 'SL'), None)
        allow_long = self.active_trend >= 0
        allow_short = self.active_trend <= 0
        prefer_mean_reversion = self.active_trend == 0
        output = {
            "instrument_id": bar.get("instrument_id", "UNKNOWN"),
            "timeframe": bar.get("timeframe", "H1"),
            "timestamp": bar["time"],
            "belief_vector": self.pi.tolist(),
            "entropy": entropy,
            "regime_label": self.states[regime_idx],
            "confidence": float(np.max(self.pi)),
            "support": self.support,
            "resistance": self.resistance,
            "bos_up": last_sh['price'] if last_sh else None,
            "bos_down": last_sl['price'] if last_sl else None,
            "allow_long": allow_long,
            "allow_short": allow_short,
            "prefer_mean_reversion": prefer_mean_reversion
        }
        if event != 0:
            output["alert"] = {
                "type": "BOS" if abs(event) == 1 else "CHoCH",
                "direction": "BULLISH" if event > 0 else "BEARISH",
                "price": bar['close']
            }
        if error:
            output["error"] = error
        return output

    def serialize(self) -> Dict:
        return {
            "active_trend": self.active_trend,
            "pi": self.pi.tolist(),
            "support": self.support,
            "resistance": self.resistance,
            "confirmed_swings": self.confirmed_swings,
            "broken_sh_index": self.broken_sh_index,
            "broken_sl_index": self.broken_sl_index,
            "hmm_ready": self.hmm_ready
        }
