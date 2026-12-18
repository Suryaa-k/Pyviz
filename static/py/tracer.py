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
    result["stdout"] = out.getvalue()
    if len(result["stdout"]) > 20000:
        result["stdout"] = result["stdout"][:20000] + "\n... output truncated ..."
    return json.dumps(result)
