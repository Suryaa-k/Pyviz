"""Idempotent content seeding:  python manage.py seed

Expected outputs for lessons and expected results for problem tests are *computed* by running the
code, so the displayed output can never drift from what the code really prints.
"""
import contextlib
import copy
import importlib.util
import io
import os
import tempfile
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand

from content.models import Module, Problem, Topic
from content.seed_data.algos import A
from content.seed_data.ds import D
from content.seed_data.internals import I
from content.seed_data.lessons import L
from content.seed_data.problems import P

MODULES = [
    ("python-fundamentals", "Python Fundamentals", "Learn Python from absolute zero, one visual step at a time.",
     "Teach Python from absolute zero with editable code and step-by-step execution."),
    ("python-internals", "Python Internals", "See references, frames, the call stack and the heap.",
     "Help users understand how Python executes programs internally."),
    ("data-structures", "Data Structures", "Arrays, linked lists, trees, graphs, heaps and more, drawn as they change.",
     "Teach fundamental and advanced data structures with interactive visualization."),
    ("algorithms", "Algorithms", "Searching, sorting, recursion, graphs and dynamic programming in motion.",
     "Demonstrate algorithmic thinking through real execution states."),
    ("coding-challenges", "Coding Challenges", "Original practice problems with tests and a visualizer for your own solution.",
     "An integrated coding practice environment."),
    ("complexity-analyzer", "Complexity Analyzer", "Compare growth rates and time your own implementations.",
     "Help users understand algorithm efficiency."),
]


def load_runner():
    path = Path(settings.BASE_DIR) / "static" / "py" / "runner.py"
    spec = importlib.util.spec_from_file_location("pt_runner", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def run_for_output(code, stdin=""):
    lines = stdin.split("\n") if stdin else []

    def fake_input(prompt=""):
        buf.write(str(prompt))
        line = lines.pop(0)
        buf.write(line + "\n")
        return line

    buf = io.StringIO()
    ns = {"__name__": "__main__", "input": fake_input}
    cwd = os.getcwd()
    with tempfile.TemporaryDirectory() as tmp:
        os.chdir(tmp)
        try:
            with contextlib.redirect_stdout(buf):
                exec(compile(code, "<seed>", "exec"), ns)
        finally:
            os.chdir(cwd)
    return buf.getvalue()


class Command(BaseCommand):
    help = "Create or update modules, topics and problems."

    def handle(self, *args, **opts):
        modules = {}
        for i, (slug, title, tagline, objective) in enumerate(MODULES, start=1):
            m, _ = Module.objects.update_or_create(
                slug=slug, defaults={"title": title, "order": i, "tagline": tagline, "objective": objective})
            modules[slug] = m

        n_topics = 0
        for mod_slug, items in [("python-fundamentals", L), ("python-internals", I),
                                ("data-structures", D), ("algorithms", A)]:
            for order, item in enumerate(items, start=1):
                data = dict(item)
                slug = data.pop("slug")
                data["expected_output"] = run_for_output(data["code"], data.get("stdin", ""))
                Topic.objects.update_or_create(slug=slug, defaults={**data, "module": modules[mod_slug], "order": order})
                n_topics += 1

        runner = load_runner()
        n_problems = 0
        for order, item in enumerate(P, start=1):
            data = dict(item)
            slug = data.pop("slug")
            related = data.pop("related")
            tests_args = data.pop("tests")
            mode = data["mode"]
            ns = {"ListNode": runner._Node, "TreeNode": runner._Node}
            exec(compile(data["reference_solution"], f"<ref:{slug}>", "exec"), ns)
            fn = ns[data["func_name"]]
            tests = []
            for args in tests_args:
                call_args = copy.deepcopy(args)
                if mode == "linked_list":
                    call_args = [runner._build_list(call_args[0])]
                elif mode == "tree":
                    call_args = [runner._build_tree(call_args[0])]
                result = fn(*call_args)
                result = runner._convert(mode, result)
                tests.append({"args": args, "expected": result})
            data["tests"] = tests
            Problem.objects.update_or_create(slug=slug, defaults={**data, "order": order})
            n_problems += 1
        for item in P:
            prob = Problem.objects.get(slug=item["slug"])
            prob.related.set(Problem.objects.filter(slug__in=item["related"]))

        self.stdout.write(self.style.SUCCESS(f"Seeded {len(MODULES)} modules, {n_topics} topics, {n_problems} problems."))
