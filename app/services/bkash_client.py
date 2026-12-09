"""bKash Tokenized Checkout client (API v1.2.0-beta). Owner: Sarwar (Week 5). Standard library only.
Calls: POST /token/grant, /create, /execute, /payment/status. Check the current bKash merchant documentation
before going live: URLs, field names and status codes can change.
BKASH_MODE=sandbox (default) or live needs BKASH_APP_KEY, BKASH_APP_SECRET, BKASH_USERNAME, BKASH_PASSWORD.
BKASH_MODE=mock is a fake gateway for development: it never contacts bKash."""
import json, os, threading, time, urllib.error, urllib.request, uuid

class GatewayError(Exception):
    """Network problem, timeout or a missing setting. The payment state stays unchanged and is retried later."""

_SANDBOX = "https://tokenized.sandbox.bka.sh/v1.2.0-beta/tokenized/checkout"
_LIVE = "https://tokenized.pay.bka.sh/v1.2.0-beta/tokenized/checkout"
_lock, _token, _mock = threading.Lock(), {"value": None, "exp": 0.0}, {}

def mode():
    return os.getenv("BKASH_MODE", "sandbox").lower()

def _base():
    return os.getenv("BKASH_BASE_URL") or (_LIVE if mode() == "live" else _SANDBOX)

def _cred(name):
    v = os.getenv(name)
    if not v:
        raise GatewayError(f"bKash is not configured ({name} is missing). Use BKASH_MODE=mock for development.")
    return v

def _post(path, payload, headers=None):
    req = urllib.request.Request(_base() + path, data=json.dumps(payload).encode(), method="POST",
                                 headers={"Content-Type": "application/json", "Accept": "application/json", **(headers or {})})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        try:
            return json.load(e)
        except Exception:
            raise GatewayError(f"bKash answered HTTP {e.code}")
    except (urllib.error.URLError, TimeoutError, ValueError, OSError) as e:
        raise GatewayError(f"bKash is not reachable: {e}")

def _auth_headers():
    with _lock:
        if not (_token["value"] and time.time() < _token["exp"] - 60):
            r = _post("/token/grant", {"app_key": _cred("BKASH_APP_KEY"), "app_secret": _cred("BKASH_APP_SECRET")},
                      {"username": _cred("BKASH_USERNAME"), "password": _cred("BKASH_PASSWORD")})
            if not r.get("id_token"):
                raise GatewayError("bKash did not give an access token")
            _token.update(value=r["id_token"], exp=time.time() + int(r.get("expires_in", 3600)))
        return {"Authorization": _token["value"], "X-APP-Key": _cred("BKASH_APP_KEY")}

def create_payment(amount, invoice, callback_url, payer_reference):
    """Returns {'payment_id', 'bkash_url'}. `invoice` is our unique attempt key (merchantInvoiceNumber)."""
    if mode() == "mock":
        pid = "MOCK" + uuid.uuid4().hex[:16]
        _mock[pid] = {"amount": str(amount), "invoice": invoice, "executed": False}
        return {"payment_id": pid, "bkash_url": f"{callback_url}?paymentID={pid}&status=success"}
    r = _post("/create", {"mode": "0011", "payerReference": payer_reference, "callbackURL": callback_url, "amount": str(amount),
                          "currency": "BDT", "intent": "sale", "merchantInvoiceNumber": invoice}, _auth_headers())
    if r.get("statusCode") != "0000" or not r.get("paymentID") or not r.get("bkashURL"):
        raise GatewayError(f"bKash refused to create the payment: {r.get('statusMessage') or r.get('errorMessage') or r}")
    return {"payment_id": r["paymentID"], "bkash_url": r["bkashURL"]}

def _mock_result(pid, done):
    m = _mock.get(pid)
    if not m:
        return {"statusCode": "2054", "statusMessage": "Invalid payment ID"}
    r = {"statusCode": "0000", "statusMessage": "Successful", "paymentID": pid, "transactionStatus": "Completed" if done else "Initiated",
         "amount": m["amount"], "currency": "BDT", "merchantInvoiceNumber": m["invoice"]}
    if done:
        r["trxID"] = "MOCKTRX" + pid[-8:].upper()
    return r

def execute_payment(payment_id):
    if mode() == "mock":
        if payment_id in _mock:
            _mock[payment_id]["executed"] = True
        return _mock_result(payment_id, payment_id in _mock)
    return _post("/execute", {"paymentID": payment_id}, _auth_headers())

def query_payment(payment_id):
    if mode() == "mock":
        return _mock_result(payment_id, _mock.get(payment_id, {}).get("executed", False))
    return _post("/payment/status", {"paymentID": payment_id}, _auth_headers())
