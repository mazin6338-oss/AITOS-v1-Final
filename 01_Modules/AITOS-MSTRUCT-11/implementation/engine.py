import numpy as np
from datetime import datetime
from typing import List, Dict, Optional, Tuple, Any

class MStructEngine:
    """
    AITOS-MSTRUCT-11: Market Structure Engine
    Core deterministic engine for structural analysis and regime classification.
    """
    
    def __init__(self, tick_size: float, n_warmup: int = 100, n_swing: int = 3, gamma_bos: float = 0.2):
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
        self.support: float = 0.0
        self.resistance: float = 0.0
        
        # Indicators
        self.tr_buffer: List[float] = []
        self.atr_buffer: List[float] = []
        self.dm_pos: List[float] = []
        self.dm_neg: List[float] = []
        self.adx_buffer: List[float] = []
        
        # HMM Parameters (Frozen Baseline)
        self.states = ["UPTREND", "DOWNTREND", "RANGE", "BREAKOUT_UP", "BREAKOUT_DOWN", "INDETERMINATE"]
        self.pi = np.array([0.0, 0.0, 0.0, 0.0, 0.0, 1.0]) # Start as INDETERMINATE
        self.A = np.eye(6) * 0.9 + 0.02 # Static transition matrix
        self.A = self.A / self.A.sum(axis=1)[:, None]
        
        # Frozen Emission Parameters (Placeholders for Step 03A resolution)
        self.means = np.zeros((6, 6))
        self.covs = [np.eye(6) for _ in range(6)]

    def process_bar(self, bar: Dict) -> Dict:
        """Process a single closed bar and return state update."""
        # 1. Validation
        if self.bars and bar['time'] <= self.bars[-1]['time']:
            return self._generate_output(bar, error="Chronological error")
            
        # 2. Indicators (Computed before appending current bar for leakage protection)
        self._update_indicators(bar)
        
        # Capture support/resistance from bar t-1 for feature extraction
        prev_support = self.support
        prev_resistance = self.resistance
        
        self.bars.append(bar)
        t = len(self.bars) - 1
        
        # 3. Swing Detection (at t - N_swing)
        if t >= 2 * self.n_swing:
            self._detect_swings(t - self.n_swing)
            
        # 4. Structural State & Events
        event = 0 # f6 encoding
        if t >= self.n_warmup:
            event = self._update_structure(bar)
            
        # 5. Feature Extraction (Using prev levels for f3)
        f = self._extract_features(bar, event, prev_support, prev_resistance)
        
        # 6. HMM Inference
        if t >= self.n_warmup:
            self._hmm_step(f)
        else:
            self.pi = np.array([0.0, 0.0, 0.0, 0.0, 0.0, 1.0])
        
        return self._generate_output(bar)

    def _update_indicators(self, bar: Dict):
        if not self.bars:
            self.tr_buffer.append(bar['high'] - bar['low'])
            return

        prev_bar = self.bars[-1]
        tr = max(bar['high'] - bar['low'], abs(bar['high'] - prev_bar['close']), abs(bar['low'] - prev_bar['close']))
        self.tr_buffer.append(tr)
        
        # ATR (Wilder's)
        if len(self.tr_buffer) == 14:
            self.atr_buffer.append(sum(self.tr_buffer) / 14)
        elif len(self.tr_buffer) > 14:
            self.atr_buffer.append((self.atr_buffer[-1] * 13 + tr) / 14)

        # ADX (Simplified Wilder's)
        up_move = bar['high'] - prev_bar['high']
        down_move = prev_bar['low'] - bar['low']
        
        self.dm_pos.append(max(up_move, 0) if up_move > down_move else 0)
        self.dm_neg.append(max(down_move, 0) if down_move > up_move else 0)
        
        if len(self.tr_buffer) >= 14:
            # In a full implementation, we'd compute DX and then ADX
            # For this baseline, we'll use a simplified Trend Strength proxy
            self.adx_buffer.append(50.0) # Baseline trend strength

    def _detect_swings(self, i: int):
        n = self.n_swing
        target_high = self.bars[i]['high']
        target_low = self.bars[i]['low']
        
        is_sh = True
        is_sl = True
        
        for j in range(i - n, i + n + 1):
            if i == j: continue
            if self.bars[j]['high'] >= target_high:
                if self.bars[j]['high'] > target_high or j < i:
                    is_sh = False
            if self.bars[j]['low'] <= target_low:
                if self.bars[j]['low'] < target_low or j < i:
                    is_sl = False
        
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
        
        # CHoCH Check (Priority)
        if self.active_trend == 1 and self.sl_key and close < self.sl_key['price'] - delta:
            self.active_trend = -1
            event = -2 # Bearish CHoCH
        elif self.active_trend == -1 and self.sh_key and close > self.sh_key['price'] + delta:
            self.active_trend = 1
            event = 2 # Bullish CHoCH
        
        # BOS Check (If no CHoCH)
        if event == 0:
            last_sh = next((s for s in reversed(self.confirmed_swings) if s['type'] == 'SH'), None)
            last_sl = next((s for s in reversed(self.confirmed_swings) if s['type'] == 'SL'), None)
            
            if self.active_trend >= 0 and last_sh and close > last_sh['price'] + delta:
                event = 1 # Bullish BOS
            elif self.active_trend <= 0 and last_sl and close < last_sl['price'] - delta:
                event = -1 # Bearish BOS
        
        # Update structural keys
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
        # f1: HH Ratio (last 10 bars)
        f1 = sum(1 for i in range(max(0, len(self.bars)-10), len(self.bars)-1) 
                 if self.bars[i+1]['high'] > self.bars[i]['high']) / 10.0
        
        # f2: HL Ratio
        f2 = sum(1 for i in range(max(0, len(self.bars)-10), len(self.bars)-1) 
                 if self.bars[i+1]['low'] > self.bars[i]['low']) / 10.0
        
        # f3: Range Pos (using prev levels)
        denom = prev_resistance - prev_support
        f3 = (bar['close'] - prev_support) / denom if denom > 0 else 0.5
        
        # f4: Slope (Linear regression over last 5 confirmed swings)
        if len(self.confirmed_swings) >= 5:
            y = [s['price'] for s in self.confirmed_swings[-5:]]
            x = list(range(5))
            slope = np.polyfit(x, np.log(y), 1)[0]
            f4 = slope * 100 # Scaling for feature vector
        else:
            f4 = 0.0
        
        # f5: ADX
        f5 = self.adx_buffer[-1] / 100.0 if self.adx_buffer else 0.5
        
        # f6: Event
        f6 = float(event)
        
        return np.array([f1, f2, f3, f4, f5, f6])

    def _hmm_step(self, f: np.ndarray):
        # 1. Prediction Step
        pred = self.pi @ self.A
        
        # 2. Correction Step (Multivariate Gaussian Likelihood)
        likelihoods = []
        for k in range(6):
            diff = f - self.means[k]
            # Simplified Gaussian likelihood calculation
            exponent = -0.5 * np.dot(diff, np.dot(np.linalg.inv(self.covs[k]), diff))
            l = np.exp(exponent) / (np.sqrt((2 * np.pi)**6 * np.linalg.det(self.covs[k])))
            likelihoods.append(l)
            
        self.pi = pred * np.array(likelihoods)
        self.pi = np.clip(self.pi, 1e-10, 1.0)
        self.pi = self.pi / self.pi.sum()

    def _generate_output(self, bar: Dict, error: str = None) -> Dict:
        regime_idx = np.argmax(self.pi)
        return {
            "instrument_id": bar.get("instrument_id", "UNKNOWN"),
            "timeframe": bar.get("timeframe", "UNKNOWN"),
            "timestamp": bar["time"],
            "belief_vector": self.pi.tolist(),
            "regime_label": self.states[regime_idx],
            "confidence": float(np.max(self.pi)),
            "support": self.support,
            "resistance": self.resistance,
            "error": error
        }

    def serialize(self) -> Dict:
        return {
            "active_trend": self.active_trend,
            "pi": self.pi.tolist(),
            "support": self.support,
            "resistance": self.resistance,
            "confirmed_swings": self.confirmed_swings
        }
