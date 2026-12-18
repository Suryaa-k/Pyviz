"""Test runner and micro-benchmark helper. Runs in Pyodide (browser) or CPython (tests)."""
import contextlib
import copy
import io
import json
import time

try:
    import tracemalloc
    tracemalloc.start()
    tracemalloc.stop()
except Exception:  # pragma: no cover - not every runtime supports tracemalloc
    tracemalloc = None


class _Node:
    def __init__(self, val=0, next=None, left=None, right=None):
        self.val, self.next, self.left, self.right = val, next, left, right


def _build_list(values):
    head = None
    for v in reversed(values):
        head = _Node(v, head)
    return head


def _list_out(node):
    out, seen = [], 0
    while node is not None and seen < 10000:
        out.append(node.val)
        node = node.next
        seen += 1
    return out


def _build_tree(values):
    if not values or values[0] is None:
        return None
    nodes = [None if v is None else _Node(v) for v in values]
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


def _tree_out(root):
    out, queue = [], [root]
    while queue:
        n = queue.pop(0)
        if n is None:
            out.append(None)
            continue
        out.append(n.val)
        queue.append(n.left)
        queue.append(n.right)
    while out and out[-1] is None:
        out.pop()
    return out


def _convert(mode, value):
    """Turn returned nodes back into plain lists; plain values (ints, bools...) pass through."""
    if mode == "linked_list" and (value is None or isinstance(value, _Node)):
        return _list_out(value)
    if mode == "tree" and (value is None or isinstance(value, _Node)):
        return _tree_out(value)
    return value


def _norm(value, compare):
    if compare == "sorted" and isinstance(value, list):
        return sorted(value, key=repr)
    if compare == "sorted2" and isinstance(value, list):
        return sorted((sorted(v, key=repr) if isinstance(v, list) else v for v in value), key=repr)
    return value


def run_tests(source, func_name, tests_json, mode="plain", compare="exact", measure_memory=True):
    tests = json.loads(tests_json)
    results = []
    out = io.StringIO()
    ns = {"__name__": "__solution__", "ListNode": _Node, "TreeNode": _Node}
    try:
        with contextlib.redirect_stdout(out):
            exec(compile(source, "<solution>", "exec"), ns)
        fn = ns[func_name]
    except KeyError:
        return json.dumps({"fatal": "Function `%s` is not defined. Keep the function name from the starter code." % func_name})
    except BaseException as e:  # noqa: BLE001
        return json.dumps({"fatal": "%s: %s" % (type(e).__name__, e), "line": getattr(e, "lineno", None)})

    total_ms, peak_kb = 0.0, 0.0
    for t in tests:
        args = copy.deepcopy(t["args"])
        expected = t["expected"]
        if mode == "linked_list":
            args = [_build_list(args[0])]
        elif mode == "tree":
            args = [_build_tree(args[0])]
        rec = {"ok": False}
        try:
            if measure_memory and tracemalloc is not None:
                tracemalloc.start()
            t0 = time.perf_counter()
            with contextlib.redirect_stdout(out):
                got = fn(*args)
            dt = (time.perf_counter() - t0) * 1000
            if measure_memory and tracemalloc is not None:
                peak_kb = max(peak_kb, tracemalloc.get_traced_memory()[1] / 1024)
                tracemalloc.stop()
            total_ms += dt
            got = _convert(mode, got)
            rec["ok"] = _norm(got, compare) == _norm(expected, compare)
            rec["got"] = repr(got)[:300]
            rec["ms"] = round(dt, 3)
        except BaseException as e:  # noqa: BLE001
            if measure_memory and tracemalloc is not None and tracemalloc.is_tracing():
                tracemalloc.stop()
            rec["err"] = "%s: %s" % (type(e).__name__, e)
        rec["args"] = ", ".join(repr(a) for a in t["args"])[:300]
        rec["expected"] = repr(expected)[:300]
        results.append(rec)
    return json.dumps({"results": results, "ms": round(total_ms, 3), "kb": round(peak_kb, 1), "stdout": out.getvalue()[:4000]})


def bench(source, sizes_json, budget_ms=4000):
    """Time solve(n) for growing n. Stops early when the time budget is spent."""
    sizes = json.loads(sizes_json)
    ns = {"__name__": "__bench__"}
    try:
        exec(compile(source, "<bench>", "exec"), ns)
        fn = ns["solve"]
    except KeyError:
        return json.dumps({"fatal": "Define a function named solve(n)."})
    except BaseException as e:  # noqa: BLE001
        return json.dumps({"fatal": "%s: %s" % (type(e).__name__, e)})
    points, spent = [], 0.0
    sink = io.StringIO()
    for n in sizes:
        best = None
        try:
            for _ in range(3):
                t0 = time.perf_counter()
                with contextlib.redirect_stdout(sink):
                    fn(n)
                dt = (time.perf_counter() - t0) * 1000
                best = dt if best is None else min(best, dt)
                spent += dt
                if spent > budget_ms:
                    break
        except BaseException as e:  # noqa: BLE001
            return json.dumps({"points": points, "fatal": "%s: %s" % (type(e).__name__, e)})
        points.append([n, best])
        if spent > budget_ms:
            return json.dumps({"points": points, "stopped": True})
    return json.dumps({"points": points, "stopped": False})
