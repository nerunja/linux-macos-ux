"""Answers a sum or a unit conversion: answer.py "18% of 2450". Also knows a timer, "10 min tea", if LMUX_TIMER is set. Prints the bare value, then the line to show; nothing if it is
neither. bin/spotlight's rofi add-on (answers/) runs it on every key, so it imports little and never works for long."""
import math
import os
import re
import sys
import time

NUMBER = r"(?:0x[0-9a-f]+|0b[01]+|0o[0-7]+|(?:\d+\.?\d*|\.\d+)(?:e[+-]?\d+)?)"
TOKEN = re.compile(rf"\s*(?:({NUMBER})|(\*\*|//|[-+*/^()%!])|([a-z]+))")
SCALE = {"thousand": 10**3, "lakh": 10**5, "lakhs": 10**5, "crore": 10**7, "crores": 10**7, "million": 10**6, "billion": 10**9,
         "trillion": 10**12}
CONSTANTS = {"pi": math.pi, "e": math.e}
FUNCTIONS = {"sqrt": math.sqrt, "sin": math.sin, "cos": math.cos, "tan": math.tan, "log": math.log10, "ln": math.log, "abs": abs,
             "round": round, "floor": math.floor, "ceil": math.ceil}
BASES = {"hex": hex, "hexadecimal": hex, "binary": bin, "bin": bin, "octal": oct, "decimal": int}

UNITS = {}
for kind, text in {
    "length": "mm millimetre millimeter=.001 cm centimetre centimeter=.01 m metre meter=1 km kilometre kilometer=1000 in inch inches=.0254 "
              "ft foot feet=.3048 yd yard=.9144 mi mile=1609.344 nmi=1852",
    "mass": "mg milligram=1e-6 g gram=.001 kg kilo kilogram=1 t tonne=1000 oz ounce=.028349523125 lb lbs pound=.45359237 st stone=6.35029318 "
            "ton=907.18474",
    "volume": "ml millilitre milliliter=.001 l litre liter=1 tsp teaspoon=.00492892159375 tbsp tablespoon=.01478676478125 cup=.2365882365 "
              "floz=.0295735295625 pt pint=.473176473 qt quart=.946352946 gal gallon=3.785411784 ukgal=4.54609 m3=1000",
    "time": "ms millisecond=.001 s sec second=1 min minute=60 h hr hour=3600 day=86400 week=604800 month=2629746 year=31556952",
    "speed": "m/s=1 km/h kmh kmph kph=.2777777777777778 mph=.44704 knot kn=.5144444444444445 ft/s=.3048",
    "data": "bit=.125 b byte=1 kb=1e3 mb=1e6 gb=1e9 tb=1e12 pb=1e15 kib=1024 mib=1048576 gib=1073741824 tib=1099511627776",
    "area": "sqm m2=1 sqkm km2=1e6 sqcm cm2=1e-4 sqft ft2=.09290304 sqyd=.83612736 sqmi=2589988.110336 acre=4046.8564224 ha hectare=1e4",
    "energy": "j joule=1 kj=1000 cal calorie=4.184 kcal=4184 wh=3600 kwh=3.6e6",
    "power": "w watt=1 kw=1000 mw=1e6 hp=745.6998715822702",
    "pressure": "pa=1 kpa=1000 bar=1e5 psi=6894.757293168 atm=101325 mmhg=133.322387415",
    "angle": "deg degree=.017453292519943295 rad radian=1 turn=6.283185307179586",
}.items():
    waiting = []
    for word in text.split():
        word, _, size = word.partition("=")
        waiting.append(word)
        if size:
            for w in waiting:
                UNITS[w] = kind, float(size)
            waiting = []
HEAT = {"c": "°C", "celsius": "°C", "f": "°F", "fahrenheit": "°F", "k": "K", "kelvin": "K"}


class Parser:
    def __init__(self, text):
        self.tokens, at = [], 0
        while at < len(text):
            m = TOKEN.match(text, at)
            if not m:
                raise ValueError(text[at:])
            number, sign, word = m.groups()
            self.tokens.append((("n", int(number, 0) if re.fullmatch(r"0[xbo].*|[1-9]\d*|0+", number) else float(number)) if number
                                else ("s", sign or word)))
            at = m.end()
        self.at = 0

    def peek(self):
        return self.tokens[self.at][1] if self.at < len(self.tokens) and self.tokens[self.at][0] == "s" else None

    def take(self, *signs):
        if self.peek() in signs:
            self.at += 1
            return self.tokens[self.at - 1][1]
        return None

    def whole(self):
        v = self.sum()
        if self.at != len(self.tokens):
            raise ValueError("left over")
        return v

    def sum(self):
        v, _ = self.product()
        while sign := self.take("+", "-"):
            w, percent = self.product()
            if percent:  # 200 + 10%
                w = v * w
            v = v + w if sign == "+" else v - w
        return v

    def product(self):
        v, percent = self.power()
        while sign := self.take("*", "/", "//", "%", "x", "of", "off", "mod"):
            w, _ = self.power()
            percent = False
            v = {"*": lambda: v * w, "x": lambda: v * w, "of": lambda: v * w, "off": lambda: w - v * w, "/": lambda: v / w,
                 "//": lambda: v // w}.get(sign, lambda: v % w)()
        return v, percent

    def power(self):
        if sign := self.take("-", "+"):
            v, percent = self.power()
            return (-v if sign == "-" else v), percent
        v, percent = self.postfix()
        if self.take("^", "**"):
            w, _ = self.power()
            if abs(w) * math.log2(abs(v) + 1) > 2000:
                raise OverflowError
            v = v ** w
        return v, percent

    def postfix(self):
        v, percent = self.atom(), False
        while True:
            if self.peek() == "%" and not self.starts_value(self.at + 1):
                self.at += 1
                v, percent = v / 100, True
            elif self.take("!"):
                if not isinstance(v, int) or not 0 <= v <= 170:
                    raise ValueError("factorial")
                v = math.factorial(v)
            elif word := self.take(*SCALE):
                v = v * SCALE[word]
            else:
                return v, percent

    def starts_value(self, at):  # then % is a remainder: 10 % 3
        if at >= len(self.tokens):
            return False
        kind, t = self.tokens[at]
        return kind == "n" or t == "(" or t in CONSTANTS or t in FUNCTIONS

    def atom(self):
        if self.at >= len(self.tokens):
            raise ValueError("ends early")
        kind, t = self.tokens[self.at]
        self.at += 1
        if kind == "n":
            return t
        if t in CONSTANTS:
            return CONSTANTS[t]
        if t in FUNCTIONS:
            if self.peek() != "(":
                raise ValueError("bracket")
            return FUNCTIONS[t](self.atom())
        if t == "(":
            v = self.sum()
            self.take(")")  # may still be missing while typing
            return v
        raise ValueError(t)


def tidy(v):
    if isinstance(v, complex) or v != v or v in (math.inf, -math.inf):
        raise ValueError("not a number")
    if isinstance(v, float):
        v = float(f"{v:.10g}")
        if v.is_integer() and abs(v) < 1e15:
            v = int(v)
    return v


def words(v):
    return f"{v:,}" if isinstance(v, int) else (f"{v:,.10g}" if 1e-4 < abs(v) < 1e15 else f"{v:.6g}")


def unit(name):
    name = name.strip().replace("²", "2").replace("³", "3").replace("°", "").replace("square ", "sq")
    name = {"sqmetre": "sqm", "sqmeter": "sqm", "sqmetres": "sqm", "sqmeters": "sqm", "sqfoot": "sqft", "sqfeet": "sqft"}.get(name, name)
    return next((n for n in (name, name.removesuffix("s"), name.removesuffix("es")) if n in UNITS or n in HEAT), None)


def convert(text):
    """5 miles in km; 255 in hex. None if it is no conversion."""
    for m in reversed(list(re.finditer(r"\s(?:in|to|as)(?=\s)", text))):
        left, right = text[:m.start()].strip(), text[m.end():].strip()
        if right in BASES:
            v = tidy(Parser(left).whole())
            return (str(BASES[right](v)),) * 2 if isinstance(v, int) else None
        to = unit(right)
        parts = re.fullmatch(r"(.*[\d.)]|.*(?:thousand|lakhs?|crores?|million|billion))\s*([a-z°²³/ ]+[23]?)", left)
        if not to or not parts:
            continue
        of = unit(parts[2])
        if not of:
            continue
        v = Parser(parts[1]).whole()
        if of in HEAT and to in HEAT:
            a, b = HEAT[of], HEAT[to]
            v = {"°C": v, "°F": (v - 32) * 5 / 9, "K": v - 273.15}[a]
            v = tidy(round({"°C": v, "°F": v * 9 / 5 + 32, "K": v + 273.15}[b], 6))
            return str(v), f"{words(v)} {b}"
        if of in UNITS and to in UNITS and UNITS[of][0] == UNITS[to][0]:
            v = tidy(v * UNITS[of][1] / UNITS[to][1])
            return str(v), f"{words(v)} {right}"
    return None


def answer(text):
    """(value to copy, text to show), or None."""
    q = re.sub(r"(?<=\d),(?=\d{2,3}(\D|$))", "", " ".join(text.lower().split())).removeprefix("what is ").rstrip("=? ")
    q = q.replace("×", "*").replace("÷", "/").replace("−", "-").replace("π", "pi")
    if not q or len(q) > 200 or re.fullmatch(rf"[-+]?{NUMBER}|e", q):
        return None
    try:
        found = convert(q)
        if found:
            return found
        v = tidy(Parser(q).whole())
        return str(v), words(v)
    except (ValueError, ArithmeticError, TypeError, RecursionError):
        return None


SPAN = r"\d+(?:\.\d+)?\s*(?:h|hrs?|hours?|m|mins?|minutes?|s|secs?|seconds?)(?![a-z/])"


def timer(text, now=None):
    """(when: +seconds or @time, name, what to show) for "10 min tea" or "at 15:30 call", or None."""
    q = re.sub(r"^(set )?(a )?timer( for)? |^remind me ", "", " ".join(text.split()), flags=re.I)
    m = re.fullmatch(rf"(?:in )?((?:{SPAN}\s*)+)(.*)", q, re.I)
    if m:
        seconds = round(sum(float(n) * {"h": 3600, "m": 60, "s": 1}[u.lower()] for n, u in re.findall(r"([\d.]+)\s*([hms])", m[1], re.I)))
        when, shown, name = f"+{seconds}", "in " + m[1].strip(), m[2]
        if not 1 <= seconds <= 7 * 86400:
            return None
    else:
        m = re.fullmatch(r"at (\d\d?)(?:[:.](\d\d))?\s*(am|pm)?(?: (.*))?", q, re.I)
        if not m or not (m[2] or m[3]):
            return None
        hour, minute, half, name = int(m[1]), int(m[2] or 0), (m[3] or "").lower(), m[4] or ""
        if minute > 59 or hour > 23 or half and not 1 <= hour <= 12:
            return None
        hour = hour % 12 + 12 * (half == "pm") if half else hour
        now = time.time() if now is None else now
        t = time.localtime(now)
        at = time.mktime((t.tm_year, t.tm_mon, t.tm_mday, hour, minute, 0, 0, 0, -1))
        if at <= now:
            at = time.mktime((t.tm_year, t.tm_mon, t.tm_mday + 1, hour, minute, 0, 0, 0, -1))
        when, shown = f"@{int(at)}", f"at {hour:02}:{minute:02}"
    name = re.sub(r"^(for|to) ", "", name.strip(), flags=re.I) if text.lower().startswith("remind") else name.strip()
    if len(name) > 80 or re.match(r"(in|to|as|of|per)\b|[-+*/^%=)(\d]", name, re.I):  # half a sum or a conversion
        return None
    return when, name, f"Timer: {name}, {shown}" if name else f"Timer {shown}"


if __name__ == "__main__":
    asked = " ".join(sys.argv[1:])
    found = answer(asked)
    if found:
        print(f"{found[0]}\n{asked.strip().rstrip('= ')} = {found[1]}")
    elif os.environ.get("LMUX_TIMER"):
        found = timer(asked)
        if found:  # answers.c starts bin/timer with these
            print(f"timer:{found[0]}:{found[1]}\n{found[2]}")
