"""Versioned canonical JSON with preserved Unicode and signed zero."""
import hashlib
import json
import math
MAX_JSON = 2 * 1024 * 1024

def digest(data):
    return hashlib.sha256(data).hexdigest()

def validate(v, depth=0):
    if depth > 32:
        raise ValueError("JSON depth exceeds limit")
    if v is None or type(v) in (str, bool, int):
        if type(v) is int and v.bit_length() > 4096:
            raise ValueError("integer too large")
        return
    if type(v) is float:
        if not math.isfinite(v):
            raise ValueError("nonfinite number")
        return
    if type(v) is list:
        for x in v: validate(x, depth+1)
        return
    if type(v) is dict:
        for k,x in v.items():
            if type(k) is not str: raise ValueError("non-string key")
            validate(x, depth+1)
        return
    raise ValueError("unsupported JSON value")

def canonical(v,max_bytes=MAX_JSON):
    validate(v)
    data=json.dumps(v,ensure_ascii=False,sort_keys=True,separators=(",",":"),allow_nan=False).encode("utf-8")
    if len(data)>max_bytes: raise ValueError("metadata limit")
    return data

def _pairs(pairs):
    out={}
    for k,v in pairs:
        if k in out: raise ValueError("duplicate key: "+k)
        out[k]=v
    return out

def loads(data,max_bytes=MAX_JSON):
    if isinstance(data,str): data=data.encode("utf-8")
    if len(data)>MAX_JSON: raise ValueError("metadata limit")
    try:
        v=json.loads(data.decode("utf-8"),object_pairs_hook=_pairs)
    except RecursionError as exc:
        raise ValueError("JSON depth exceeded") from exc
    validate(v)
    return v
