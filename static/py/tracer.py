"""
PyTrace execution tracer.

Runs inside Pyodide (in a Web Worker) in the browser, and also runs unchanged in plain CPython
(that is how the test-suite checks it). It records one *state* per executed line / call / return
and returns them as JSON. The format is renderer-independent:

step = {
  "i": step index, "ev": "line"|"call"|"return"|"exception", "line": int,
  "stack": [ {"name": str, "line": int, "vars": {name: Enc}} ... ]   # bottom (global) first
  "heap":  { "<id>": HeapObj },                                       # every container / object in reach
  "out":   stdout so far, "ret": Enc (return events), "exc": str (exception events)
}
Enc      = {"k":"p","t":"int","v":"10"}  |  {"k":"r","id":3}
HeapObj  = {"t": "list", "kind": "list|tuple|set|dict|obj|func|class", "items": [Enc], "pairs": [[Enc,Enc]],
            "attrs": {name: Enc}, "n": len, "cut": bool}
"""
import builtins
import collections
import contextlib
import io
import json
import sys
import types

MAX_STEPS = 3000
MAX_ITEMS = 40
MAX_HEAP = 150
MAX_STR = 100
MAX_BYTES = 14_000_000
RECURSION_LIMIT = 300
USER_FILE = "<user>"

FRIENDLY = {
    "ZeroDivisionError": "You divided by zero. Check the divisor before dividing.",
    "NameError": "A name was used before it was defined. Check the spelling, and make sure the variable is assigned before this line.",
    "TypeError": "An operation was applied to a value of the wrong type (for example adding a string and an int, or calling something that is not a function).",
    "ValueError": "The value has the right type but an unacceptable content (for example int('abc')).",
    "IndexError": "The index is outside the sequence. Valid indexes run from 0 to len(seq) - 1.",
    "KeyError": "That key is not in the dictionary. Use `in` or dict.get() to check first.",
    "AttributeError": "The object has no attribute with that name. Check the object's type and the spelling.",
    "RecursionError": "The function called itself too many times. Make sure a base case stops the recursion.",
    "StopIteration": "An iterator ran out of items.",
    "ModuleNotFoundError": "That module is not available in the browser runtime.",
    "ImportError": "That import failed. Only the standard library and a few packages are available in the browser.",
    "FileNotFoundError": "The file does not exist. Files live in a temporary in-browser file system.",
    "IndentationError": "Python uses indentation to group statements. Make the indentation consistent (4 spaces).",
    "SyntaxError": "Python could not parse this line. Look for a missing colon, bracket, quote or a misspelled keyword.",
    "AssertionError": "An assert statement failed: the condition was False.",
    "OverflowError": "The number is too large for this operation.",
    "MemoryError": "The program used too much memory.",
}


class StepLimit(BaseException):
    pass


class Encoder:
    def __init__(self):
        self.ids = {}
        self.keep = []

    def oid(self, obj):
        key = id(obj)
        if key not in self.ids:
            self.ids[key] = len(self.ids) + 1
            self.keep.append(obj)  # keeps ids stable and unique for the whole run
        return self.ids[key]

    def prim(self, obj):
        t = type(obj).__name__
        if isinstance(obj, str):
            v = repr(obj if len(obj) <= MAX_STR else obj[:MAX_STR] + "...")
        else:
            try:
                v = repr(obj)
            except Exception:
                v = "<unprintable>"
            if len(v) > MAX_STR:
                v = v[:MAX_STR] + "..."
        return {"k": "p", "t": t, "v": v}

    def enc(self, obj, heap):
        if obj is None or isinstance(obj, (bool, int, float, complex, str, bytes, range, type(Ellipsis))):
            return self.prim(obj)
        if isinstance(obj, types.ModuleType):
            return {"k": "p", "t": "module", "v": "<module %s>" % obj.__name__}
        oid = self.oid(obj)
        key = str(oid)
        if key in heap:
            return {"k": "r", "id": oid}
        if len(heap) >= MAX_HEAP:
            return self.prim_repr(obj)
        entry = {"t": type(obj).__name__}
        heap[key] = entry  # register first: handles cycles
        try:
            if isinstance(obj, (list, tuple, collections.deque)):
                entry["kind"] = "tuple" if isinstance(obj, tuple) else "list"
                seq = list(obj)
                entry["n"] = len(seq)
                entry["cut"] = len(seq) > MAX_ITEMS
                entry["items"] = [self.enc(x, heap) for x in seq[:MAX_ITEMS]]
            elif isinstance(obj, (set, frozenset)):
                entry["kind"] = "set"
                try:
                    seq = sorted(obj)
                except Exception:
                    seq = list(obj)
                entry["n"] = len(seq)
                entry["cut"] = len(seq) > MAX_ITEMS
                entry["items"] = [self.enc(x, heap) for x in seq[:MAX_ITEMS]]
            elif isinstance(obj, dict):
                entry["kind"] = "dict"
                pairs = list(obj.items())
                entry["n"] = len(pairs)
                entry["cut"] = len(pairs) > MAX_ITEMS
                entry["pairs"] = [[self.enc(k, heap), self.enc(v, heap)] for k, v in pairs[:MAX_ITEMS]]
            elif isinstance(obj, types.FunctionType):
                entry["kind"] = "func"
                entry["name"] = obj.__name__
            elif isinstance(obj, type):
                entry["kind"] = "class"
                entry["name"] = obj.__name__
            elif hasattr(obj, "__dict__") and not isinstance(obj, types.BuiltinFunctionType):
                entry["kind"] = "obj"
                attrs = {k: v for k, v in vars(obj).items() if not k.startswith("__")}
                entry["attrs"] = {k: self.enc(v, heap) for k, v in list(attrs.items())[:MAX_ITEMS]}
            else:
                entry["kind"] = "other"
                entry["repr"] = self.safe_repr(obj)
        except RecursionError:
            entry["kind"] = "other"
            entry["repr"] = "<too deep>"
        return {"k": "r", "id": oid}

    def safe_repr(self, obj):
        try:
            r = repr(obj)
        except Exception:
            r = "<%s object>" % type(obj).__name__
        return r if len(r) <= MAX_STR else r[:MAX_STR] + "..."

    def prim_repr(self, obj):
        return {"k": "p", "t": type(obj).__name__, "v": self.safe_repr(obj)}


def _frame_vars(frame, enc, heap, is_module):
    src = frame.f_globals if is_module else frame.f_locals
    out = {}
    for name, val in list(src.items()):
        if name.startswith("__") or name.startswith("_pt_"):
            continue
        if is_module and isinstance(val, types.ModuleType):
            continue
        out[name] = enc.enc(val, heap)
    return out


def _install_builders(glb):
    """Helpers that build linked lists / trees from plain lists without running user __init__ code."""
    def make(cls, **attrs):
        node = cls.__new__(cls)
        for k, v in attrs.items():
            setattr(node, k, v)
        return node

    def build_list(values):
        cls = glb.get("ListNode")
        head = None
        for v in reversed(values):
            head = make(cls, val=v, next=head)
        return head

    def build_tree(values):
        cls = glb.get("TreeNode")
        if not values or values[0] is None:
            return None
        nodes = [None if v is None else make(cls, val=v, left=None, right=None) for v in values]
        kids = iter(nodes[1:])
        for n in nodes:
            if n is None:
                continue
            try:
                n.left = next(kids)
                n.right = next(kids)
            except StopIteration:
                break
        return nodes[0]

    glb["_pt_build_list"] = build_list
    glb["_pt_build_tree"] = build_tree


def run_trace(source, stdin_text="", max_steps=MAX_STEPS, user_lines=None):
    """Execute `source`, return a JSON string with steps/stdout/error.

    user_lines: when set, module-level lines after this line number (a hidden driver appended by the
    site, e.g. to call a problem's function) are executed but not recorded as steps."""
    steps = []
    out = io.StringIO()
    enc = Encoder()
    stdin_lines = (stdin_text or "").split("\n") if stdin_text else []
    state = {"bytes": 0, "stop": None}
    result = {"steps": steps, "error": None, "truncated": None}

    def snapshot(frame, event, arg):
        if len(steps) >= max_steps:
            state["stop"] = "step limit (%d steps)" % max_steps
            raise StepLimit()
        if state["bytes"] > MAX_BYTES:
            state["stop"] = "trace size limit"
            raise StepLimit()
        heap = {}
        chain = []
        f = frame
        while f is not None:
            if f.f_code.co_filename == USER_FILE:
                chain.append(f)
            f = f.f_back
        chain.reverse()
        stack = []
        for fr in chain:
            is_mod = fr.f_code.co_name == "<module>"
            stack.append({
                "name": "Global frame" if is_mod else fr.f_code.co_name,
                "line": fr.f_lineno,
                "vars": _frame_vars(fr, enc, heap, is_mod),
            })
        step = {"i": len(steps), "ev": event, "line": frame.f_lineno, "stack": stack, "heap": heap, "out": out.getvalue()}
        if event == "return":
            step["ret"] = enc.enc(arg, heap)
        elif event == "exception":
            step["exc"] = "%s: %s" % (arg[0].__name__, arg[1])
        state["bytes"] += len(json.dumps(step))
        steps.append(step)

    def hidden(frame):
        return user_lines is not None and frame.f_code.co_name == "<module>" and frame.f_lineno > user_lines

    def local_tracer(frame, event, arg):
        if event == "line":
            if not hidden(frame):
                snapshot(frame, "line", None)
        elif event == "return":
            if not hidden(frame):
                snapshot(frame, "return", arg)
        elif event == "exception":
            if not hidden(frame):
                snapshot(frame, "exception", arg)
        return local_tracer

    def global_tracer(frame, event, arg):
        if frame.f_code.co_filename != USER_FILE:
            return None
        if event == "call" and frame.f_code.co_name != "<module>":
            snapshot(frame, "call", None)
        return local_tracer

    def fake_input(prompt=""):
        out.write(str(prompt))
        if not stdin_lines:
            raise EOFError("input() was called but the Input box is empty. Type the input lines in the Input tab.")
        line = stdin_lines.pop(0)
        out.write(line + "\n")
        return line

    glb = {"__name__": "__main__", "__builtins__": builtins.__dict__.copy()}
    glb["__builtins__"]["input"] = fake_input
    _install_builders(glb)

    old_limit = sys.getrecursionlimit()
    try:
        code = compile(source, USER_FILE, "exec")
    except SyntaxError as e:
        name = type(e).__name__
        result["error"] = {"type": name, "msg": e.msg or str(e), "line": e.lineno or 1,
                           "help": FRIENDLY.get(name, FRIENDLY["SyntaxError"]), "tb": []}
        return json.dumps(result)

    try:
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
            sys.setrecursionlimit(RECURSION_LIMIT)
            sys.settrace(global_tracer)
            try:
                exec(code, glb)
            finally:
                sys.settrace(None)
                sys.setrecursionlimit(old_limit)
    except StepLimit:
        result["truncated"] = state["stop"]
    except SystemExit:
        pass
    except BaseException as e:  # noqa: BLE001 - we want to show every user error
        tb = e.__traceback__
        frames = []
        while tb is not None:
            if tb.tb_frame.f_code.co_filename == USER_FILE:
                frames.append({"line": tb.tb_lineno, "fn": tb.tb_frame.f_code.co_name})
            tb = tb.tb_next
        name = type(e).__name__
        result["error"] = {"type": name, "msg": str(e), "line": frames[-1]["line"] if frames else None,
                           "help": FRIENDLY.get(name, ""), "tb": frames}
    if state["stop"] and not result["truncated"] and result["error"] is None:
        result["truncated"] = state["stop"]  # user code swallowed our stop signal
    narrate(steps, source)
    result["stdout"] = out.getvalue()
    if len(result["stdout"]) > 20000:
        result["stdout"] = result["stdout"][:20000] + "\n... output truncated ..."
    return json.dumps(result)


# ---------------------------------------------------------------------------
# Plain-English narration: every step gets a short sentence saying what the
# previous line just did. Best effort: a failure here never breaks a trace.
# ---------------------------------------------------------------------------
import ast


def _clip(t, n=60):
    t = str(t)
    return t if len(t) <= n else t[: n - 1] + "…"


def _short(enc, heap, depth=0):
    if enc is None:
        return "nothing"
    if enc["k"] == "p":
        return _clip(enc["v"], 40)
    o = heap.get(str(enc["id"]))
    if not o:
        return "an object"
    k = o.get("kind")
    if k in ("list", "tuple", "set"):
        if depth >= 2:
            return {"list": "[…]", "tuple": "(…)", "set": "{…}"}[k]
        items = o["items"]
        inner = ", ".join(_short(x, heap, depth + 1) for x in items[:6])
        if o.get("cut") or len(items) > 6:
            inner += ", …"
        if k == "tuple":
            return "(%s%s)" % (inner, "," if len(items) == 1 else "")
        if k == "set":
            return "{%s}" % inner if items else "set()"
        return _clip("[%s]" % inner, 50)
    if k == "dict":
        if depth >= 2:
            return "{…}"
        inner = ", ".join("%s: %s" % (_short(a, heap, depth + 1), _short(b, heap, depth + 1)) for a, b in o["pairs"][:4])
        if o.get("cut") or len(o["pairs"]) > 4:
            inner += ", …"
        return _clip("{%s}" % inner, 50)
    if k == "obj":
        return "a %s object" % o["t"]
    if k == "func":
        return "function %s" % o.get("name", "")
    if k == "class":
        return "class %s" % o.get("name", "")
    return _clip(o.get("repr") or o["t"], 40)


def _kind(enc, heap):
    if enc["k"] == "p":
        return {"int": "number", "float": "decimal number", "str": "text", "bool": "true/false value", "NoneType": "empty value"}.get(enc["t"], enc["t"])
    o = heap.get(str(enc["id"])) or {}
    return {"list": "list", "tuple": "tuple", "set": "set", "dict": "dictionary", "obj": "%s object" % o.get("t", ""),
            "func": "function"}.get(o.get("kind"), o.get("t", "object"))


def _same(a, ha, b, hb):
    if a is None or b is None or a["k"] != b["k"]:
        return False
    if a["k"] == "p":
        return a["v"] == b["v"] and a["t"] == b["t"]
    return a["id"] == b["id"] and ha.get(str(a["id"])) == hb.get(str(b["id"]))


def _name_of(oid, step):
    for fr in reversed(step["stack"]):
        for n, e in fr["vars"].items():
            if e["k"] == "r" and e["id"] == oid:
                return "`%s`" % n
    return None


def _obj_changes(a, b):
    """Describe what changed inside lists / dicts / sets / objects between two states."""
    out = []
    for key, ob in b["heap"].items():
        oa = a["heap"].get(key)
        if oa is None or oa == ob or oa.get("kind") != ob.get("kind"):
            continue
        nm = _name_of(int(key), b) or "the %s" % ob["t"]
        k = ob["kind"]
        if k == "list" or k == "tuple":
            ia, ib = oa["items"], ob["items"]
            if len(ia) == len(ib):
                diff = [i for i in range(len(ia)) if ia[i] != ib[i]]
                if len(diff) == 2 and ia[diff[0]] == ib[diff[1]] and ia[diff[1]] == ib[diff[0]]:
                    out.append("Swaps the items at positions %d and %d of %s: %s and %s trade places." % (
                        diff[0], diff[1], nm, _short(ib[diff[1]], b["heap"]), _short(ib[diff[0]], b["heap"])))
                elif len(diff) == 1:
                    i = diff[0]
                    out.append("Changes the item at position %d of %s from %s to %s." % (i, nm, _short(ia[i], a["heap"]), _short(ib[i], b["heap"])))
                elif diff:
                    out.append("Rearranges several items of %s. It is now %s." % (nm, _short({"k": "r", "id": int(key)}, b["heap"])))
            elif len(ib) > len(ia):
                if ib[: len(ia)] == ia:
                    added = ib[len(ia):]
                    out.append("Adds %s to the end of %s." % (", ".join(_short(x, b["heap"]) for x in added[:3]), nm))
                else:
                    out.append("Inserts a new item into %s. It is now %s." % (nm, _short({"k": "r", "id": int(key)}, b["heap"])))
            else:
                k2 = next((i for i in range(len(ib)) if ia[i] != ib[i]), len(ib))
                out.append("Removes %s from %s." % (_short(ia[k2], a["heap"]), nm))
        elif k == "dict":
            ma = {(p[0].get("v") or "#%s" % p[0].get("id")): p for p in oa["pairs"]}
            mb = {(p[0].get("v") or "#%s" % p[0].get("id")): p for p in ob["pairs"]}
            for kk, p in mb.items():
                if kk not in ma:
                    out.append("Adds the key %s with value %s to %s." % (_short(p[0], b["heap"]), _short(p[1], b["heap"]), nm))
                elif ma[kk][1] != p[1]:
                    out.append("The key %s in %s now has value %s (was %s)." % (_short(p[0], b["heap"]), nm, _short(p[1], b["heap"]), _short(ma[kk][1], a["heap"])))
            for kk, p in ma.items():
                if kk not in mb:
                    out.append("Removes the key %s from %s." % (_short(p[0], a["heap"]), nm))
        elif k == "set":
            sa = [x.get("v") for x in oa["items"]]
            sb = [x.get("v") for x in ob["items"]]
            add = [v for v in sb if v not in sa]
            rem = [v for v in sa if v not in sb]
            if add:
                out.append("Adds %s to %s." % (", ".join(add[:3]), nm))
            if rem:
                out.append("Removes %s from %s." % (", ".join(rem[:3]), nm))
        elif k == "obj":
            for an, e in ob["attrs"].items():
                if an not in oa["attrs"]:
                    out.append("Gives the object a new attribute `.%s` = %s." % (an, _short(e, b["heap"])))
                elif oa["attrs"][an] != e:
                    out.append("Changes attribute `.%s` from %s to %s." % (an, _short(oa["attrs"][an], a["heap"]), _short(e, b["heap"])))
    return out


def _span(node):
    body = getattr(node, "body", None) or []
    if not body:
        return (node.lineno, node.lineno)
    return (body[0].lineno, max(getattr(n, "end_lineno", n.lineno) for n in body))


def _say(a, b, stmts, lines, visits):
    sa, sb = a["stack"], b["stack"]
    L = a["line"]
    src = lines[L - 1].strip() if 0 < L <= len(lines) else ""

    if a["ev"] == "return":
        name = sa[-1]["name"]
        if name == "Global frame":
            return "The program has finished."
        t = "`%s` is finished and hands back %s to the line that called it. Its frame is removed from the call stack." % (name, _short(a.get("ret"), a["heap"]))
        if len(sa) >= 2 and len(sb) == len(sa) - 1:
            before, after = sa[-2]["vars"], sb[-1]["vars"]
            got = [k for k in after if k not in before or not _same(before[k], a["heap"], after[k], b["heap"])]
            if got:
                t += " The result is stored: %s." % ", ".join("`%s` = %s" % (k, _short(after[k], b["heap"])) for k in got[:3])
        return t
    if a["ev"] == "call":
        nxt = lines[b["line"] - 1].strip() if 0 < b["line"] <= len(lines) else ""
        return "Now inside `%s`. Python starts at its first line: `%s`." % (sa[-1]["name"], _clip(nxt))
    if a["ev"] == "exception":
        if b["ev"] == "line" and len(sb) == len(sa):
            return "An `except` block catches the error and runs its code."
        return "Nothing here handles the error, so Python leaves this frame and keeps looking for code that can."
    if b["ev"] == "call":
        f = sb[-1]
        name = f["name"]
        args = ", ".join("%s = %s" % (k, _short(v, b["heap"])) for k, v in f["vars"].items())
        rec = any(fr["name"] == name for fr in sb[:-1])
        for key in [k for k in visits if k[0] == len(sb)]:
            del visits[key]
        if name == "__init__":
            return "Creating a new object: Python runs its `__init__` method (%s). It gets its own private workspace called a frame." % (args or "no arguments")
        t = "Line %d calls `%s`%s. Python pauses here and opens a new frame — a private workspace — for it." % (L, name, " with " + args if args else "")
        if rec:
            t += " This is a recursive call: the function is calling itself."
        return t
    if b["ev"] == "exception":
        return "Python tries to run `%s` but hits an error: %s." % (_clip(src), _clip(b.get("exc", "error"), 80))

    node = stmts.get(L)
    idx = len(sa) - 1
    fa = sa[-1]["vars"]
    fb = sb[idx]["vars"] if len(sb) > idx else {}
    finished = b["ev"] == "return" and len(sb) == 1
    tail = " The program has finished." if finished else ""

    new = [k for k in fb if k not in fa]
    chg = [k for k in fb if k in fa and not _same(fa[k], a["heap"], fb[k], b["heap"])]
    rebound = [k for k in chg if fa[k] != fb[k]]

    def alias_of(name):
        e = fb.get(name)
        if e and e["k"] == "r":
            for k2, e2 in fb.items():
                if k2 != name and e2["k"] == "r" and e2["id"] == e["id"]:
                    return k2
        return None

    if node is None:
        return "Runs line %d.%s" % (L, tail)

    if isinstance(node, (ast.Assign, ast.AnnAssign, ast.AugAssign)):
        names = new + rebound
        targets = node.targets if isinstance(node, ast.Assign) else [node.target]
        simple = all(isinstance(t, (ast.Name, ast.Tuple)) for t in targets)
        if isinstance(node, ast.AugAssign) and isinstance(node.target, ast.Name) and node.target.id in fb:
            n = node.target.id
            if n in fa:
                return "Updates `%s` using `%s`: it was %s and is now %s.%s" % (n, _clip(src), _short(fa[n], a["heap"]), _short(fb[n], b["heap"]), tail)
        if simple and names:
            if len(names) == 1:
                n = names[0]
                e = fb[n]
                al = alias_of(n)
                if al and isinstance(node, ast.Assign) and isinstance(node.value, ast.Name):
                    return "`%s` now points to the same %s as `%s`. Nothing is copied, so a change made through one name will show up through the other.%s" % (n, _kind(e, b["heap"]), al, tail)
                if n in new:
                    if e["k"] == "r":
                        return "Creates a new %s %s and gives it the name `%s`.%s" % (_kind(e, b["heap"]), _short(e, b["heap"]), n, tail)
                    return "Creates a variable `%s` and puts %s in it.%s" % (n, _short(e, b["heap"]), tail)
                if e["k"] == "r":
                    return "`%s` now points to a different %s: %s.%s" % (n, _kind(e, b["heap"]), _short(e, b["heap"]), tail)
                return "Changes `%s` from %s to %s.%s" % (n, _short(fa[n], a["heap"]), _short(e, b["heap"]), tail)
            return "Sets several variables at once: %s.%s" % (", ".join("`%s` = %s" % (n, _short(fb[n], b["heap"])) for n in names[:4]), tail)
        ch = _obj_changes(a, b)
        if ch:
            return " ".join(ch[:2]) + tail
        return "Runs `%s`.%s" % (_clip(src), tail)

    if isinstance(node, ast.Expr):
        call = node.value
        if isinstance(call, ast.Call) and isinstance(call.func, ast.Name) and call.func.id == "print":
            text = b["out"][len(a["out"]):]
            if not text:
                return "Prints nothing.%s" % tail
            t = text.rstrip("\n")
            if "\n" in t:
                return "Prints %d lines to the Output box.%s" % (t.count("\n") + 1, tail)
            return "Prints `%s` to the Output box.%s" % (_clip(t, 50), tail)
        ch = _obj_changes(a, b)
        if ch:
            return " ".join(ch[:2]) + tail
        names = new + rebound
        if names:
            return "Changes %s.%s" % (", ".join("`%s`" % n for n in names[:3]), tail)
        return "Runs `%s`.%s" % (_clip(src), tail)

    if isinstance(node, ast.For):
        key = (len(sa), L)
        first = visits.get(key, 0) == 0
        visits[key] = visits.get(key, 0) + 1
        for n2 in ast.walk(node):
            if n2 is not node and isinstance(n2, (ast.For, ast.While)):
                visits.pop((len(sa), n2.lineno), None)
        lo, hi = _span(node)
        inside = b["ev"] == "line" and len(sb) == len(sa) and lo <= b["line"] <= hi
        tgt, it = ast.unparse(node.target), ast.unparse(node.iter)
        if inside:
            vals = ", ".join("`%s` = %s" % (n, _short(fb[n], b["heap"])) for n in (new + chg) if n in fb and n in tgt.replace(",", " ").replace("(", " ").replace(")", " ").split())
            if first:
                return "Starts the loop over `%s`. The first item goes into `%s`: %s." % (_clip(it, 30), tgt, vals or "…")
            return "Next round of the loop: %s." % (vals or "`%s` gets the next item" % tgt)
        visits.pop(key, None)
        if first:
            return "`%s` has no items, so the loop body is skipped.%s" % (_clip(it, 30), tail)
        return "There are no items left in `%s`, so the loop ends and the program moves on.%s" % (_clip(it, 30), tail)

    if isinstance(node, (ast.If, ast.While)):
        lo, hi = _span(node)
        inside = b["ev"] == "line" and len(sb) == len(sa) and lo <= b["line"] <= hi
        cond = _clip(ast.unparse(node.test), 45)
        if isinstance(node, ast.While):
            if inside:
                return "Checks `%s` → it is True, so the loop body runs again." % cond
            return "Checks `%s` → it is False, so the loop is over.%s" % (cond, tail)
        if inside:
            return "Checks `%s` → it is True, so the indented block below runs." % cond
        nxt = lines[b["line"] - 1].strip() if 0 < b["line"] <= len(lines) else ""
        if nxt.startswith("elif"):
            return "Checks `%s` → it is False, so Python moves on to the next check." % cond
        if node.orelse and b["ev"] == "line":
            return "Checks `%s` → it is False, so Python takes the `else` part." % cond
        return "Checks `%s` → it is False, so the block is skipped.%s" % (cond, tail)

    if isinstance(node, ast.Return):
        if b["ev"] == "return":
            return "Works out the value to give back: %s. The function call is about to end." % _short(b.get("ret"), b["heap"])
        return "Runs `%s`." % _clip(src)
    if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
        params = ", ".join(x.arg for x in node.args.args)
        return "Defines a function named `%s(%s)`. Defining only saves it — nothing inside runs until it is called.%s" % (node.name, params, tail)
    if isinstance(node, ast.ClassDef):
        return "Defines a class named `%s`, a blueprint for making objects.%s" % (node.name, tail)
    if isinstance(node, (ast.Import, ast.ImportFrom)):
        mod = node.names[0].name if isinstance(node, ast.Import) else node.module
        return "Imports `%s` so its ready-made tools can be used.%s" % (mod, tail)
    if isinstance(node, ast.Pass):
        return "`pass` does nothing. It is a placeholder.%s" % tail
    if isinstance(node, ast.Break):
        return "`break` leaves the loop right away.%s" % tail
    if isinstance(node, ast.Continue):
        return "`continue` skips the rest of this round and jumps back to the top of the loop."
    if isinstance(node, ast.Try):
        return "Starts a `try` block: if an error happens inside, the `except` block below can handle it."
    if isinstance(node, ast.With):
        return "Opens `%s` and makes sure it is closed properly afterwards." % _clip(ast.unparse(node.items[0].context_expr), 40)
    if isinstance(node, ast.Raise):
        return "Raises an error on purpose."
    if isinstance(node, ast.Assert):
        return "Checks that `%s` is true. If it were false the program would stop with an error.%s" % (_clip(ast.unparse(node.test), 40), tail)
    if isinstance(node, (ast.Global, ast.Nonlocal)):
        return "Says that `%s` refers to the variable outside this function.%s" % (", ".join(node.names), tail)
    if isinstance(node, ast.Delete):
        return "Deletes %s.%s" % (_clip(ast.unparse(node.targets[0]), 30), tail)
    return "Runs `%s`.%s" % (_clip(src), tail)


def narrate(steps, source):
    try:
        tree = ast.parse(source)
    except SyntaxError:
        return
    lines = source.split("\n")
    stmts = {}
    simple = []
    for node in ast.walk(tree):
        if isinstance(node, ast.stmt):
            stmts.setdefault(node.lineno, node)
            if not hasattr(node, "body"):
                simple.append(node)
    for node in simple:  # lines inside multi-line statements belong to that statement
        for ln in range(node.lineno, getattr(node, "end_lineno", node.lineno) + 1):
            stmts.setdefault(ln, node)
    visits = {}
    if steps:
        first = steps[0]["line"]
        src = lines[first - 1].strip() if 0 < first <= len(lines) else ""
        steps[0]["say"] = "Ready! Nothing has run yet. Press **Next** and the first line will run: `%s`." % _clip(src)
    for i in range(1, len(steps)):
        try:
            steps[i]["say"] = _say(steps[i - 1], steps[i], stmts, lines, visits)
        except Exception:  # noqa: BLE001 - narration must never break a trace
            steps[i]["say"] = "Runs line %d." % steps[i - 1]["line"]
