import json

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import Count, Q
from django.http import Http404, HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_GET, require_POST

from .models import Bookmark, ContactMessage, Module, Problem, Progress, Submission, Topic

DEFAULT_SAMPLE = '''numbers = [10, 20, 30]
total = 0

for number in numbers:
    total = total + number
    print(number)

print("sum:", total)
'''

COMPLEXITY = [
    ("O(1)", "Constant time", "Cost does not depend on input size. Example: reading list[i]."),
    ("O(log n)", "Logarithmic time", "Each step halves the problem. Example: binary search."),
    ("O(n)", "Linear time", "One pass over the input. Example: linear search, prefix sums."),
    ("O(n log n)", "Linearithmic time", "Divide, then merge or partition. Example: merge sort, heap sort."),
    ("O(n²)", "Quadratic time", "Nested loops over the input. Example: bubble sort, edit distance table."),
    ("O(2ⁿ)", "Exponential time", "Every element doubles the work. Example: naive subsets, naive Fibonacci."),
    ("O(n!)", "Factorial time", "All orderings are tried. Example: generating permutations."),
]

CATEGORY_BY_MODULE = {
    "python-fundamentals": "Python concepts",
    "python-internals": "Python concepts",
    "data-structures": "Data structures",
    "algorithms": "Algorithms",
}


# ---------- public pages ----------

def home(request):
    modules = Module.objects.annotate(n=Count("topics"))
    return render(request, "home.html", {"modules": modules, "sample": DEFAULT_SAMPLE})


def about(request):
    return render(request, "about.html")


def roadmap(request):
    return render(request, "roadmap.html", {"modules": Module.objects.annotate(n=Count("topics"))})


def docs(request):
    return render(request, "docs.html")


def contact(request):
    if request.method == "POST":
        name = request.POST.get("name", "").strip()[:100]
        email = request.POST.get("email", "").strip()[:200]
        message = request.POST.get("message", "").strip()[:4000]
        if name and "@" in email and message:
            ContactMessage.objects.create(name=name, email=email, message=message)
            messages.success(request, "Message sent. Thank you.")
            return redirect("contact")
        messages.error(request, "Please fill in your name, a valid email and a message.")
    return render(request, "contact.html")


@require_GET
def healthz(request):
    return HttpResponse("ok", content_type="text/plain")


def not_found(request, exception=None):
    return render(request, "404.html", status=404)


def server_error(request):
    return render(request, "500.html", status=500)


# ---------- learning ----------

def module_detail(request, slug):
    module = get_object_or_404(Module, slug=slug)
    if slug == "coding-challenges":
        return redirect("problems")
    if slug == "complexity-analyzer":
        return redirect("complexity")
    topics = list(module.topics.all())
    groups = []
    for t in topics:
        if not groups or groups[-1]["name"] != t.group:
            groups.append({"name": t.group, "topics": []})
        groups[-1]["topics"].append(t)
    status = {}
    if request.user.is_authenticated:
        status = dict(Progress.objects.filter(user=request.user, topic__module=module).values_list("topic_id", "status"))
    for t in topics:
        t.st = status.get(t.id)
    done = sum(1 for v in status.values() if v == Progress.COMPLETED)
    return render(request, "module.html", {"module": module, "groups": groups, "status": status,
                                            "total": len(topics), "done": done})


def topic_detail(request, module_slug, slug):
    topic = get_object_or_404(Topic.objects.select_related("module"), slug=slug, module__slug=module_slug)
    siblings = list(topic.module.topics.all())
    i = siblings.index(topic)
    status, bookmarked = None, False
    if request.user.is_authenticated:
        p, _ = Progress.objects.get_or_create(user=request.user, topic=topic)
        p.save()  # touch last_accessed
        status = p.status
        bookmarked = Bookmark.objects.filter(user=request.user, resource_type="topic", resource_id=topic.id).exists()
    ws = {"mode": "topic", "code": topic.code, "stdin": topic.stdin, "title": topic.title,
          "bars": topic.group in ("Sorting", "Searching")}
    return render(request, "topic.html", {
        "topic": topic, "module": topic.module, "prev": siblings[i - 1] if i else None,
        "next": siblings[i + 1] if i + 1 < len(siblings) else None,
        "status": status, "bookmarked": bookmarked, "ws": ws,
    })


def visualizer(request):
    examples = Topic.objects.filter(slug__in=[
        "variables", "for-loops", "lists", "functions", "recursion-stack", "shallow-vs-deep-copy",
        "singly-linked-lists", "binary-search-trees", "bubble-sort", "binary-search", "bfs", "climbing-stairs",
    ]).values("slug", "title")
    ws = {"mode": "free", "code": DEFAULT_SAMPLE, "stdin": "", "title": "Scratch"}
    return render(request, "visualizer.html", {"ws": ws, "examples": examples})


@require_GET
def api_topic_code(request, slug):
    t = get_object_or_404(Topic, slug=slug)
    return JsonResponse({"code": t.code, "stdin": t.stdin, "title": t.title})


# ---------- problems ----------

def problems(request):
    qs = Problem.objects.all()
    category = request.GET.get("category", "")
    difficulty = request.GET.get("difficulty", "")
    q = request.GET.get("q", "").strip()
    if category:
        qs = qs.filter(category=category)
    if difficulty in ("easy", "medium", "hard"):
        qs = qs.filter(difficulty=difficulty)
    if q:
        qs = qs.filter(Q(title__icontains=q) | Q(description__icontains=q))
    solved = set()
    if request.user.is_authenticated:
        solved = set(Submission.objects.filter(user=request.user, status="accepted").values_list("problem_id", flat=True))
    categories = list(Problem.objects.order_by().values_list("category", flat=True).distinct())
    order = ["Arrays and Hashing", "Two Pointers", "Sliding Window", "Stack", "Binary Search", "Linked Lists", "Trees",
             "Tries", "Heap / Priority Queue", "Backtracking", "Graphs", "Dynamic Programming", "Greedy", "Intervals",
             "Bit Manipulation", "Math and Geometry"]
    categories.sort(key=lambda c: order.index(c) if c in order else 99)
    return render(request, "problems.html", {
        "problems": qs, "solved": solved, "categories": categories, "category": category,
        "difficulty": difficulty, "q": q,
    })


def problem_detail(request, slug):
    p = get_object_or_404(Problem, slug=slug)
    examples = []
    for t in p.tests[: p.example_count]:
        examples.append({"input": ", ".join(repr(a) for a in t["args"]), "output": repr(t["expected"])})
    related = list(p.related.all()[:4]) or list(Problem.objects.filter(category=p.category).exclude(pk=p.pk)[:4])
    saved, bookmarked, solved = None, False, False
    if request.user.is_authenticated:
        last = Submission.objects.filter(user=request.user, problem=p).first()
        saved = last.source_code if last else None
        solved = Submission.objects.filter(user=request.user, problem=p, status="accepted").exists()
        bookmarked = Bookmark.objects.filter(user=request.user, resource_type="problem", resource_id=p.id).exists()
    ws = {
        "mode": "problem", "code": saved or p.starter_code, "starter": p.starter_code, "stdin": "",
        "title": p.title, "slug": p.slug, "func": p.func_name, "problemMode": p.mode,
        "compare": p.compare, "tests": p.tests, "examples": p.example_count,
    }
    return render(request, "problem.html", {
        "p": p, "examples": examples, "related": related, "ws": ws, "bookmarked": bookmarked,
        "solved": solved, "hints": p.hints,
    })


@require_POST
def api_submit(request):
    if not request.user.is_authenticated:
        return JsonResponse({"error": "login required"}, status=401)
    try:
        data = json.loads(request.body)
        p = Problem.objects.get(slug=data["problem"])
        passed, total = int(data["passed"]), int(data["total"])
        source = str(data["source"])[:20000]
    except (ValueError, KeyError, TypeError, Problem.DoesNotExist):
        return JsonResponse({"error": "bad request"}, status=400)
    if data.get("error"):
        status = "runtime_error"
    else:
        status = "accepted" if total and passed == total else "wrong_answer"

    def num(key):
        try:
            return float(data[key])
        except (KeyError, TypeError, ValueError):
            return None

    Submission.objects.create(user=request.user, problem=p, source_code=source, status=status, passed=passed,
                              total=total, runtime_ms=num("runtime_ms"), memory_kb=num("memory_kb"))
    return JsonResponse({"status": status})


# ---------- complexity ----------

def complexity(request):
    return render(request, "complexity.html", {"classes": COMPLEXITY})


# ---------- dashboard / progress / bookmarks ----------

@login_required
def dashboard(request):
    u = request.user
    total_topics = Topic.objects.count()
    done = Progress.objects.filter(user=u, status="completed").count()
    started = Progress.objects.filter(user=u).count()
    solved = Submission.objects.filter(user=u, status="accepted").values("problem").distinct().count()
    return render(request, "dashboard.html", {
        "total_topics": total_topics, "done": done, "started": started,
        "solved": solved, "total_problems": Problem.objects.count(),
        "recent": Progress.objects.filter(user=u).select_related("topic__module")[:5],
        "subs": Submission.objects.filter(user=u).select_related("problem")[:6],
        "n_bookmarks": Bookmark.objects.filter(user=u).count(),
        "runs": Submission.objects.filter(user=u).count(),
    })


@login_required
def progress_page(request):
    status = dict(Progress.objects.filter(user=request.user).values_list("topic_id", "status"))
    rows = []
    for m in Module.objects.prefetch_related("topics"):
        topics = list(m.topics.all())
        if not topics:
            continue
        for t in topics:
            t.st = status.get(t.id)
        d = sum(1 for t in topics if t.st == "completed")
        rows.append({"module": m, "done": d, "total": len(topics), "topics": topics})
    solved = set(Submission.objects.filter(user=request.user, status="accepted").values_list("problem__title", flat=True))
    return render(request, "progress.html", {"rows": rows, "status": status, "solved": sorted(solved)})


@login_required
def bookmarks_page(request):
    items = []
    for b in Bookmark.objects.filter(user=request.user):
        if b.resource_type == "topic":
            t = Topic.objects.filter(pk=b.resource_id).select_related("module").first()
            if t:
                items.append({"title": t.title, "url": t.get_absolute_url(), "kind": t.module.title})
        else:
            p = Problem.objects.filter(pk=b.resource_id).first()
            if p:
                items.append({"title": p.title, "url": p.get_absolute_url(), "kind": f"Problem · {p.get_difficulty_display()}"})
    return render(request, "bookmarks.html", {"items": items})


def _json(request):
    try:
        return json.loads(request.body or b"{}")
    except ValueError:
        return {}


@require_POST
def api_progress(request):
    if not request.user.is_authenticated:
        return JsonResponse({"error": "login required"}, status=401)
    data = _json(request)
    topic = get_object_or_404(Topic, slug=data.get("topic", ""))
    status = "completed" if data.get("status") == "completed" else "in_progress"
    Progress.objects.update_or_create(user=request.user, topic=topic, defaults={"status": status})
    return JsonResponse({"status": status})


@require_POST
def api_bookmark(request):
    if not request.user.is_authenticated:
        return JsonResponse({"error": "login required"}, status=401)
    data = _json(request)
    kind, slug = data.get("type"), data.get("slug", "")
    if kind == "topic":
        obj = get_object_or_404(Topic, slug=slug)
    elif kind == "problem":
        obj = get_object_or_404(Problem, slug=slug)
    else:
        raise Http404
    existing = Bookmark.objects.filter(user=request.user, resource_type=kind, resource_id=obj.id)
    if existing.exists():
        existing.delete()
        return JsonResponse({"bookmarked": False})
    Bookmark.objects.create(user=request.user, resource_type=kind, resource_id=obj.id)
    return JsonResponse({"bookmarked": True})


# ---------- search ----------

def run_search(q, kind="", difficulty="", limit=60):
    results = []
    q = q.strip()
    if not q:
        return results
    if kind in ("", "concepts", "structures", "algorithms"):
        slugs = {
            "concepts": ["python-fundamentals", "python-internals"],
            "structures": ["data-structures"],
            "algorithms": ["algorithms"],
        }.get(kind)
        qs = Topic.objects.select_related("module").filter(
            Q(title__icontains=q) | Q(summary__icontains=q) | Q(group__icontains=q) | Q(explanation__icontains=q))
        if slugs:
            qs = qs.filter(module__slug__in=slugs)
        for t in qs[:limit]:
            results.append({"type": CATEGORY_BY_MODULE.get(t.module.slug, "Topic"), "title": t.title,
                            "summary": t.summary, "url": t.get_absolute_url(), "tag": t.group or t.module.title})
    if kind in ("", "problems"):
        qs = Problem.objects.filter(Q(title__icontains=q) | Q(category__icontains=q) | Q(description__icontains=q))
        if difficulty in ("easy", "medium", "hard"):
            qs = qs.filter(difficulty=difficulty)
        for p in qs[:limit]:
            results.append({"type": "Problem", "title": p.title, "summary": p.description.split("\n")[0][:200],
                            "url": p.get_absolute_url(), "tag": f"{p.category} · {p.get_difficulty_display()}"})
    if kind in ("", "complexity"):
        ql = q.lower()
        for notation, name, text in COMPLEXITY:
            if ql in notation.lower() or ql in name.lower() or ql in text.lower() or ql in "big o complexity":
                results.append({"type": "Complexity", "title": f"{notation} — {name}", "summary": text,
                                "url": "/complexity/", "tag": "Big O"})
    return results[:limit]


def search(request):
    q = request.GET.get("q", "")
    kind = request.GET.get("kind", "")
    difficulty = request.GET.get("difficulty", "")
    return render(request, "search.html", {"q": q, "kind": kind, "difficulty": difficulty,
                                            "results": run_search(q, kind, difficulty)})


@require_GET
def api_suggest(request):
    q = request.GET.get("q", "")
    if len(q.strip()) < 2:
        return JsonResponse({"results": []})
    return JsonResponse({"results": run_search(q, limit=8)})
