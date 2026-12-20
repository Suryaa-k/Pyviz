import json
import sys
from pathlib import Path

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse

from .models import Bookmark, Module, Problem, Progress, Submission, Topic

sys.path.insert(0, str(Path(settings.BASE_DIR) / "static" / "py"))
import runner  # noqa: E402
import tracer  # noqa: E402

User = get_user_model()


class SeededTestCase(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("seed", verbosity=0)
        cls.user = User.objects.create_user("ada", "ada@example.com", "S3cure-pass-123")


class PublicPages(SeededTestCase):
    def test_public_pages_render(self):
        for name in ["home", "about", "roadmap", "docs", "contact", "visualizer", "problems", "complexity",
                     "accounts:login", "accounts:register"]:
            r = self.client.get(reverse(name))
            self.assertEqual(r.status_code, 200, name)

    def test_healthz_and_404(self):
        self.assertEqual(self.client.get("/healthz").content, b"ok")
        self.assertEqual(self.client.get("/nope/").status_code, 404)

    def test_every_module_topic_and_problem_page(self):
        for m in Module.objects.all():
            r = self.client.get(m.get_absolute_url())
            self.assertIn(r.status_code, (200, 302))
        for t in Topic.objects.select_related("module"):
            r = self.client.get(t.get_absolute_url())
            self.assertEqual(r.status_code, 200, t.slug)
        for p in Problem.objects.all():
            self.assertEqual(self.client.get(p.get_absolute_url()).status_code, 200, p.slug)

    def test_counts_match_prd(self):
        self.assertEqual(Topic.objects.filter(module__slug="python-fundamentals").count(), 25)
        self.assertEqual(Topic.objects.filter(module__slug="python-internals").count(), 18)
        self.assertEqual(Topic.objects.filter(module__slug="data-structures").count(), 25)
        self.assertGreaterEqual(Problem.objects.count(), 20)

    def test_seed_is_idempotent(self):
        n = Topic.objects.count()
        call_command("seed", verbosity=0)
        self.assertEqual(Topic.objects.count(), n)

    def test_expected_output_computed(self):
        self.assertEqual(Topic.objects.get(slug="variables").expected_output, "6 5 Ada\n")

    def test_contact_form(self):
        r = self.client.post(reverse("contact"), {"name": "A", "email": "a@b.co", "message": "hi"})
        self.assertEqual(r.status_code, 302)


class Search(SeededTestCase):
    def test_search_and_suggest(self):
        r = self.client.get(reverse("search"), {"q": "binary"})
        self.assertContains(r, "Binary Search")
        data = self.client.get(reverse("api_suggest"), {"q": "sort"}).json()
        self.assertTrue(data["results"])
        self.assertContains(self.client.get(reverse("search"), {"q": "O(n"}), "Linear time")

    def test_problem_filters(self):
        r = self.client.get(reverse("problems"), {"difficulty": "hard"})
        self.assertContains(r, "Edit Distance")
        self.assertNotContains(r, "Has Duplicate")


class Accounts(SeededTestCase):
    def test_register_login_flow(self):
        r = self.client.post(reverse("accounts:register"), {
            "username": "grace", "email": "grace@example.com", "password1": "Another-Pass-987", "password2": "Another-Pass-987"})
        self.assertRedirects(r, reverse("dashboard"))
        self.assertEqual(self.client.get(reverse("dashboard")).status_code, 200)
        self.client.post(reverse("accounts:logout"))
        self.assertEqual(self.client.get(reverse("dashboard")).status_code, 302)

    def test_duplicate_email_rejected(self):
        r = self.client.post(reverse("accounts:register"), {
            "username": "x", "email": "ADA@example.com", "password1": "Another-Pass-987", "password2": "Another-Pass-987"})
        self.assertEqual(r.status_code, 200)
        self.assertFalse(User.objects.filter(username="x").exists())

    def test_protected_pages(self):
        self.client.login(username="ada", password="S3cure-pass-123")
        for name in ["dashboard", "progress", "bookmarks", "accounts:settings", "accounts:password"]:
            self.assertEqual(self.client.get(reverse(name)).status_code, 200, name)


class Apis(SeededTestCase):
    def post(self, name, data):
        return self.client.post(reverse(name), json.dumps(data), content_type="application/json")

    def test_requires_login(self):
        self.assertEqual(self.post("api_progress", {"topic": "variables"}).status_code, 401)
        self.assertEqual(self.post("api_bookmark", {"type": "topic", "slug": "variables"}).status_code, 401)
        self.assertEqual(self.post("api_submit", {}).status_code, 401)

    def test_progress_bookmark_submit(self):
        self.client.login(username="ada", password="S3cure-pass-123")
        self.post("api_progress", {"topic": "variables", "status": "completed"})
        self.assertEqual(Progress.objects.get(user=self.user).status, "completed")
        self.assertTrue(self.post("api_bookmark", {"type": "problem", "slug": "has-duplicate"}).json()["bookmarked"])
        self.assertFalse(self.post("api_bookmark", {"type": "problem", "slug": "has-duplicate"}).json()["bookmarked"])
        self.assertEqual(Bookmark.objects.count(), 0)
        r = self.post("api_submit", {"problem": "has-duplicate", "source": "x", "passed": 5, "total": 5, "runtime_ms": 1.2})
        self.assertEqual(r.json()["status"], "accepted")
        self.assertEqual(self.post("api_submit", {"problem": "has-duplicate", "source": "x", "passed": 3, "total": 5}).json()["status"], "wrong_answer")
        self.assertEqual(Submission.objects.count(), 2)
        self.assertEqual(self.post("api_submit", {"problem": "nope"}).status_code, 400)
        self.assertEqual(self.client.get(reverse("problem", args=["has-duplicate"])).status_code, 200)


class Engine(SeededTestCase):
    def test_every_topic_traces_without_error(self):
        import os, tempfile
        cwd = os.getcwd()
        os.chdir(tempfile.mkdtemp())
        try:
            for t in Topic.objects.all():
                r = json.loads(tracer.run_trace(t.code, t.stdin))
                self.assertIsNone(r["error"], t.slug)
                self.assertIsNone(r["truncated"], t.slug)
                self.assertEqual(r["stdout"], t.expected_output, t.slug)
        finally:
            os.chdir(cwd)

    def test_trace_states_match_prd_example(self):
        r = json.loads(tracer.run_trace("a = 10\nb = 20\nc = a + b\nprint(c)\n"))
        last = r["steps"][-1]
        self.assertEqual(last["stack"][-1]["vars"]["c"]["v"], "30")
        self.assertEqual(r["stdout"], "30\n")

    def test_reference_aliasing_and_stack(self):
        r = json.loads(tracer.run_trace("x = [1]\ny = x\ndef f(n):\n    return n\nf(1)\n"))
        g = r["steps"][-1]["stack"][0]["vars"]
        self.assertEqual(g["x"], g["y"])
        self.assertTrue(any(len(s["stack"]) == 2 for s in r["steps"]))

    def test_errors_loops_and_syntax(self):
        e = json.loads(tracer.run_trace("x = 1\n1 / 0\n"))["error"]
        self.assertEqual((e["type"], e["line"]), ("ZeroDivisionError", 2))
        self.assertIn("zero", e["help"])
        self.assertIn("step limit", json.loads(tracer.run_trace("while True:\n    pass\n", max_steps=200))["truncated"])
        self.assertEqual(json.loads(tracer.run_trace("def f(:\n"))["error"]["type"], "SyntaxError")
        self.assertIn("RecursionError", json.dumps(json.loads(tracer.run_trace("def f():\n    f()\nf()\n"))["error"]))

    def test_user_cannot_swallow_step_limit(self):
        src = "try:\n    while True:\n        pass\nexcept BaseException:\n    pass\n"
        self.assertTrue(json.loads(tracer.run_trace(src, max_steps=100))["truncated"])

    def test_hidden_driver_and_builders(self):
        src = "class ListNode:\n    def __init__(self, val=0, next=None):\n        self.val = val\n        self.next = next\n\n\ndef f(head):\n    return head.val\n"
        user_lines = len(src.split("\n"))
        src += "_pt_h = _pt_build_list([4, 5])\n_pt_r = f(_pt_h)\n"
        r = json.loads(tracer.run_trace(src, "", 3000, user_lines))
        self.assertIsNone(r["error"])
        self.assertTrue(all(s["line"] <= user_lines for s in r["steps"]))

    def test_references_survive_cycles(self):
        r = json.loads(tracer.run_trace("a = []\na.append(a)\nprint(len(a))\n"))
        self.assertIsNone(r["error"])

    def test_problem_references_pass_and_starters_fail(self):
        for p in Problem.objects.all():
            ok = json.loads(runner.run_tests(p.reference_solution, p.func_name, json.dumps(p.tests), p.mode, p.compare))
            self.assertTrue(all(x["ok"] for x in ok["results"]), p.slug)
            st = json.loads(runner.run_tests(p.starter_code, p.func_name, json.dumps(p.tests), p.mode, p.compare))
            self.assertFalse(all(x["ok"] for x in st.get("results", [])), p.slug)

    def test_runner_reports_wrong_answers_and_errors(self):
        tests = json.dumps([{"args": [[1, 2]], "expected": True}, {"args": [[1]], "expected": False}])
        r = json.loads(runner.run_tests("def has_duplicate(n):\n    return True\n", "has_duplicate", tests))
        self.assertEqual([x["ok"] for x in r["results"]], [True, False])
        r = json.loads(runner.run_tests("def has_duplicate(n):\n    return 1/0\n", "has_duplicate", tests))
        self.assertIn("ZeroDivisionError", r["results"][0]["err"])
        self.assertIn("fatal", json.loads(runner.run_tests("x = 1\n", "has_duplicate", tests)))

    def test_bench(self):
        r = json.loads(runner.bench("def solve(n):\n    return sum(range(n))\n", json.dumps([100, 200, 400])))
        self.assertEqual(len(r["points"]), 3)
        self.assertIn("fatal", json.loads(runner.bench("x = 1\n", "[1]")))


class Narration(SeededTestCase):
    def test_every_step_is_explained(self):
        import os, tempfile
        cwd = os.getcwd()
        os.chdir(tempfile.mkdtemp())
        try:
            for t in Topic.objects.all():
                r = json.loads(tracer.run_trace(t.code, t.stdin))
                for s in r["steps"]:
                    self.assertTrue(s.get("say"), (t.slug, s["i"]))
        finally:
            os.chdir(cwd)

    def say(self, code):
        return [s["say"] for s in json.loads(tracer.run_trace(code))["steps"]]

    def test_beginner_sentences(self):
        said = self.say("a = [1]\nb = a\nb.append(2)\nx = 5\nx = x + 1\nprint(x)\n")
        self.assertIn("Creates a new list", said[1])
        self.assertIn("same list as `a`", said[2])
        self.assertIn("Adds 2 to the end", said[3])
        self.assertIn("Creates a variable `x`", said[4])
        self.assertIn("Changes `x` from 5 to 6", said[5])
        self.assertIn("Prints `6`", said[6])

    def test_loops_conditions_and_calls(self):
        said = " | ".join(self.say("def f(n):\n    return n\nfor i in range(2):\n    if i == 1:\n        f(i)\n"))
        for part in ["Defines a function", "Starts the loop", "Next round of the loop", "it is False", "it is True", "calls `f`", "hands back 1", "no items left"]:
            self.assertIn(part, said)

    def test_home_is_beginner_friendly(self):
        self.assertContains(self.client.get(reverse("home")), "See your code come alive")
        self.assertContains(self.client.get(reverse("visualizer")), "Playground")
