"""One bounded HTTP request per connection. Routing always follows authorization."""
import json
from radio import stations

HEADER_LIMIT = 3072
BODY_LIMIT = 256
REASONS = {200:"OK", 400:"Bad Request", 403:"Forbidden", 404:"Not Found"}
# MicroPython JSON parsers can be permissive. Check the flat two-string
# object grammar before decoding escapes and validating the requested state.
def led_state(body):
    text = bytes(body).decode().strip(" \r\n\t")
    # Validate exactly {"string":"string"} including escapes and JSON whitespace.
    # This avoids relying on port-specific strictness of json.loads().
    pos = 0
    for token in ('{', '"', ':', '"', '}'):
        while pos < len(text) and text[pos] in " \t\n\r":
            pos += 1
        if pos >= len(text) or text[pos] != token:
            raise ValueError("JSON structure")
        pos += 1
        if token != '"':
            continue
        while pos < len(text) and text[pos] != '"':
            char = text[pos]
            pos += 1
            if ord(char) < 32:
                raise ValueError("control character")
            if char == chr(92):
                if pos >= len(text):
                    raise ValueError("unfinished escape")
                escape = text[pos]
                pos += 1
                if escape == "u":
                    digits = text[pos:pos+4]
                    if len(digits) != 4 or any(c not in "0123456789abcdefABCDEF" for c in digits):
                        raise ValueError("unicode escape")
                    pos += 4
                elif escape not in '"\\/bfnrt':
                    raise ValueError("unknown escape")
        if pos >= len(text):
            raise ValueError("unfinished string")
        pos += 1
    if pos != len(text):
        raise ValueError("trailing data")
    state = json.loads(text).get("state")
    if state not in ("on", "off"):
        raise ValueError("invalid state")
    return state


def headers(data):
    lines = bytes(data).split(b"\r\n")
    method, path, version = lines[0].decode().split(" ")
    if version not in ("HTTP/1.0", "HTTP/1.1") or not path.startswith("/"):
        raise ValueError("request line")
    length = None
    for line in lines[1:]:
        name, value = line.split(b":", 1)
        name = name.lower()
        if not name or name.strip() != name or name == b"transfer-encoding":
            raise ValueError("unsupported header")
        if name == b"content-length":
            value = value.strip()
            if length is not None or not value or any(b < 48 or b > 57 for b in value) or len(value) > 4:
                raise ValueError("invalid length")
            length = int(value)
    if (length or 0) > BODY_LIMIT:
        raise ValueError("body too large")
    return method, path, length or 0


def response(code, body, mime="application/json"):
    if mime == "application/json":
        body = json.dumps(body).encode()
    header = ("HTTP/1.1 %d %s\r\nContent-Type: %s\r\nContent-Length: %d\r\n"
              "Cache-Control: no-store\r\nConnection: close\r\n\r\n") % (code, REASONS[code], mime, len(body))
    return header.encode() + body


def route(peer, method, path, body, ap, allowed, device, page):
    try:
        clients = stations(ap, allowed)
    except OSError:
        clients = []
    matches = [item for item in clients if item["ip"] == peer and peer != "0.0.0.0"]
    mac = matches[0]["mac"] if len(matches) == 1 else "UNKNOWN"
    permitted = len(matches) == 1 and matches[0]["allowed"]
    if not permitted:
        code = 403
        if path.startswith("/api/"):
            reply = response(code, {"error":"Forbidden", "mac":mac})
        else:
            reply = response(code, ("<h1>403 Forbidden</h1><p>Your MAC: %s</p>" % mac).encode(), "text/html")
    elif method is None:
        code, reply = 400, response(400, {"error":"Malformed request"})
    elif (method, path) == ("GET", "/"):
        code, reply = 200, response(200, page, "text/html; charset=utf-8")
    elif (method, path) == ("GET", "/api/status"):
        code, reply = 200, response(200, dict(led=device.led(), touches=device.touches))
    elif (method, path) == ("GET", "/api/clients"):
        code, reply = 200, response(200, clients)
    elif (method, path) == ("POST", "/api/led"):
        try:
            state = led_state(body)
        except ValueError:
            code, reply = 400, response(400, {"error":"Expected state on or off"})
        else:
            device.set_led(state)
            code, reply = 200, response(200, {"led":device.led()})
    else:
        code, reply = 404, response(404, {"error":"Not found"})
    return ("ALLOW" if permitted else "DENY", peer, mac, path, code), reply
