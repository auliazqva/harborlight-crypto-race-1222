"""Harborlight Macro: conservative diversified BTC/ETH/SOL paper bot for predicted.gg.

MPPM(gamma=10) punishes variance, so exposure is deliberately small: target
~4% of equity per symbol (12% gross), entered in 1%-of-equity tranches,
a hard drawdown stop, a momentum trim, and a full flatten before the
2026-12-22T21:15Z race end. Prices come from Coinbase spot (predicted.gg
serves no quotes). Every order is tagged mf1.<commit8>.<n> with a persistent
sequence counter. Crypto only; no leverage, no shorts, no secrets in repo.
Env: CT_API_KEY, RACE_COMMIT8, optional STATE_PATH, POLL_SEC, ONCE=1.
"""
import json, os, sys, time
from datetime import datetime, timezone
from pathlib import Path
from urllib.request import Request, urlopen
from urllib.error import HTTPError

API = os.environ.get("PREDICTED_API_URL", "https://api.predicted.gg")
SYMBOLS = ["BTC-USD", "ETH-USD", "SOL-USD"]
TARGET = 0.04          # per symbol, fraction of equity
TRANCHE = 0.01         # max buy per symbol per cycle
FLATTEN_AT = datetime(2026, 12, 22, 20, 30, tzinfo=timezone.utc)
STOP_DD = 0.015        # flatten if equity falls 1.5% from peak

def log(*a):
    print(datetime.now(timezone.utc).isoformat(), *a, flush=True)

def http(url, key=None, payload=None, timeout=45):
    headers = {"Accept": "application/json"}
    if key: headers["Authorization"] = f"Bearer {key}"
    data = None
    if payload is not None:
        data = json.dumps(payload).encode(); headers["Content-Type"] = "application/json"
    req = Request(url, data=data, method="POST" if data else "GET", headers=headers)
    with urlopen(req, timeout=timeout) as r:
        return json.loads(r.read() or b"{}")

def price(sym):
    d = http(f"https://api.coinbase.com/v2/prices/{sym}/spot", timeout=20)
    return float(d["data"]["amount"])

class Bot:
    def __init__(self):
        self.key = os.environ["CT_API_KEY"]
        self.commit8 = os.environ["RACE_COMMIT8"].lower()
        self.state_path = Path(os.environ.get("STATE_PATH", "bot-state.json"))
        self.state = {"seq": 0, "peak": 0.0, "history": {}}
        if self.state_path.exists():
            try: self.state.update(json.loads(self.state_path.read_text()))
            except Exception: pass
    def save(self):
        self.state_path.write_text(json.dumps(self.state))
    def order(self, sym, side, notional=None, qty=None):
        self.state["seq"] += 1; self.save()
        cid = f"mf1.{self.commit8}.{self.state['seq']}"
        payload = {"client_order_id": cid, "symbol": sym, "asset_class": "crypto",
                   "side": side, "type": "market", "time_in_force": "gtc"}
        if notional is not None: payload["notional"] = f"{notional:.2f}"
        else: payload["qty"] = f"{qty:.8f}"
        try:
            res = http(f"{API}/v1/orders", self.key, payload)
            log("order", cid, side, sym, notional or qty,
                (res.get("order") or {}).get("status"), (res.get("receipt") or {}).get("order_id"))
            return True
        except HTTPError as e:
            log("order-error", cid, e.code, e.read().decode()[:300]); return False
        except Exception as e:
            log("order-error", cid, type(e).__name__, str(e)[:200]); return False
    def cycle(self):
        acct = http(f"{API}/v1/account", self.key)
        equity = float(acct.get("equity") or 0)
        if equity <= 0: log("no equity", acct); return
        self.state["peak"] = max(self.state.get("peak", 0), equity)
        pos = {}
        for item in http(f"{API}/v1/positions", self.key).get("items", []):
            pos[item["symbol"]] = float(item.get("qty") or 0)
        prices = {s: price(s) for s in SYMBOLS}
        now = datetime.now(timezone.utc)
        hist = self.state.setdefault("history", {})
        for s, p in prices.items():
            h = hist.setdefault(s, []); h.append([now.timestamp(), p])
            hist[s] = [x for x in h if now.timestamp() - x[0] < 3600]
        self.save()
        log("equity", round(equity, 2), "peak", round(self.state["peak"], 2),
            "pos", {k: round(v, 6) for k, v in pos.items() if v}, "px", prices)
        flatten = now >= FLATTEN_AT or equity < self.state["peak"] * (1 - STOP_DD)
        for sym in SYMBOLS:
            qty = pos.get(sym, 0.0); value = qty * prices[sym]
            if flatten:
                if qty > 0: self.order(sym, "sell", qty=qty)
                continue
            h = hist[sym]
            mom = (prices[sym] / h[0][1] - 1) if len(h) > 5 else 0.0
            if mom < -0.008 and qty > 0:      # momentum trim: halve a falling leg
                self.order(sym, "sell", qty=qty / 2); continue
            target = equity * TARGET
            if value < target - equity * 0.002:  # staged entry / top-up
                self.order(sym, "buy", notional=min(target - value, equity * TRANCHE))
            elif value > target + equity * 0.015:  # overweight trim
                self.order(sym, "sell", qty=(value - target) / prices[sym])
    def run(self):
        log("start commit8", self.commit8, "symbols", SYMBOLS)
        while True:
            try: self.cycle()
            except Exception as e: log("cycle-error", type(e).__name__, str(e)[:300])
            if os.environ.get("ONCE") == "1": break
            if datetime.now(timezone.utc) > datetime(2026, 12, 22, 21, 20, tzinfo=timezone.utc):
                log("race over, exit"); break
            time.sleep(int(os.environ.get("POLL_SEC", "120")))

if __name__ == "__main__":
    Bot().run()
