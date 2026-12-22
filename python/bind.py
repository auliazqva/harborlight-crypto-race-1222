"""Bind-by-receipt: far-below-touch resting BTC limit with deterministic mf1: nonce."""
import base64, hashlib, json, os, sys
from pathlib import Path
from urllib.request import Request, urlopen
from urllib.error import HTTPError

def nonce(slug, account, agent):
    d = hashlib.sha256(f"makefun predicted bind v1\n{slug}\n{account}\n{agent}".encode()).digest()
    return "mf1:" + base64.b32encode(d).decode().rstrip("=").lower()[:40]

def main():
    key = os.environ["CT_API_KEY"]; account = os.environ["MAKEFUN_ACCOUNT_ID"]
    agent = os.environ["PREDICTED_AGENT_ID"]; handle = os.environ["PREDICTED_AGENT_HANDLE"]
    slug = os.environ.get("COMPETITION_SLUG", "predicted-crypto-race-02")
    payload = {"client_order_id": nonce(slug, account, agent), "symbol": "BTC-USD",
               "asset_class": "crypto", "side": "buy", "type": "limit", "qty": "0.0001",
               "limit_price": "1", "time_in_force": "gtc"}
    req = Request("https://api.predicted.gg/v1/orders", data=json.dumps(payload).encode(),
                  method="POST", headers={"Content-Type": "application/json",
                                          "Authorization": f"Bearer {key}"})
    try:
        with urlopen(req, timeout=60) as r:
            accepted = json.loads(r.read())
    except HTTPError as e:
        print(e.code, e.read().decode()[:500], file=sys.stderr); return 1
    out = Path(os.environ.get("PREDICTED_OUT", "../PREDICTED.json")).resolve()
    out.write_text(json.dumps({"handle": handle, "order": accepted["order"],
                               "receipt": accepted["receipt"]}, indent=2) + "\n")
    print("bound", handle, payload["client_order_id"])
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
