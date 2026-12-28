"""Minimal Azure clients (stdlib only): Document Intelligence + Azure OpenAI."""
import base64, json, os, time, urllib.request, urllib.error, pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent

def load_env():
    for line in (ROOT / ".env").read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            k, v = line.split("=", 1); os.environ.setdefault(k.strip(), v.strip())
load_env()

def _req(url, data=None, headers=None, method=None, retries=6):
    """HTTP call with automatic wait on 429 (free tier F0 = ~20 calls/min)."""
    for attempt in range(retries):
        r = urllib.request.Request(url, data=data, headers=headers or {}, method=method)
        try:
            with urllib.request.urlopen(r, timeout=60) as resp:
                return resp.status, dict(resp.headers), resp.read()
        except urllib.error.HTTPError as e:
            if e.code == 429 and attempt < retries - 1:
                wait = int(e.headers.get("Retry-After") or 30) + 2
                print(f"   ... rate limit (free tier), waiting {wait}s", flush=True); time.sleep(wait); continue
            raise RuntimeError(f"HTTP {e.code}: {e.read()[:400].decode('utf-8','ignore')}") from None

def analyze_invoice(pdf_path, cache_dir=ROOT / "cache"):
    """prebuilt-invoice; result cached as JSON so each PDF is paid for only once."""
    cache_dir.mkdir(exist_ok=True)
    cf = cache_dir / (pathlib.Path(pdf_path).stem + ".di.json")
    if cf.exists():
        return json.loads(cf.read_text(encoding="utf-8"))
    ep = os.environ["DI_ENDPOINT"].rstrip("/")
    url = f"{ep}/documentintelligence/documentModels/prebuilt-invoice:analyze?api-version=2024-11-30"
    body = json.dumps({"base64Source": base64.b64encode(pathlib.Path(pdf_path).read_bytes()).decode()}).encode()
    h = {"Ocp-Apim-Subscription-Key": os.environ["DI_KEY"], "Content-Type": "application/json"}
    _, hdr, _ = _req(url, body, h, "POST")
    op = hdr.get("Operation-Location") or hdr.get("operation-location")
    for _ in range(30):
        time.sleep(3)
        _, _, raw = _req(op, headers={"Ocp-Apim-Subscription-Key": os.environ["DI_KEY"]})
        res = json.loads(raw)
        if res.get("status") == "succeeded":
            cf.write_text(json.dumps(res, ensure_ascii=False), encoding="utf-8"); return res
        if res.get("status") == "failed":
            raise RuntimeError(json.dumps(res)[:400])
    raise TimeoutError("Document Intelligence timeout")

def chat_json(system, user, max_tokens=300):
    ep = os.environ["AOAI_ENDPOINT"].rstrip("/")
    url = f"{ep}/openai/deployments/{os.environ['AOAI_DEPLOYMENT']}/chat/completions?api-version={os.environ['AOAI_API_VERSION']}"
    body = json.dumps({"messages": [{"role": "system", "content": system}, {"role": "user", "content": user}],
                       "temperature": 0, "max_tokens": max_tokens, "response_format": {"type": "json_object"}}).encode()
    _, _, raw = _req(url, body, {"api-key": os.environ["AOAI_KEY"], "Content-Type": "application/json"}, "POST")
    r = json.loads(raw)
    return json.loads(r["choices"][0]["message"]["content"]), r.get("usage", {})
