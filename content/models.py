from django.conf import settings
from django.db import models
from django.urls import reverse


class Module(models.Model):
    slug = models.SlugField(unique=True)
    title = models.CharField(max_length=120)
    order = models.PositiveIntegerField(default=0)
    tagline = models.CharField(max_length=240)
    objective = models.TextField(blank=True)

    class Meta:
        ordering = ["order"]

    def __str__(self):
        return self.title

    def get_absolute_url(self):
        return reverse("module", args=[self.slug])


class Topic(models.Model):
    """A lesson, data structure, internals topic or algorithm. All share the same workspace."""

    module = models.ForeignKey(Module, on_delete=models.CASCADE, related_name="topics")
    slug = models.SlugField(unique=True)
    title = models.CharField(max_length=160)
    order = models.PositiveIntegerField(default=0)
    group = models.CharField(max_length=80, blank=True, help_text="Sub-category inside the module")
    summary = models.CharField(max_length=300)
    explanation = models.TextField()
    syntax = models.TextField(blank=True)
    code = models.TextField()
    stdin = models.TextField(blank=True)
    expected_output = models.TextField(blank=True)
    exercise = models.TextField(blank=True)
    time_best = models.CharField(max_length=40, blank=True)
    time_avg = models.CharField(max_length=40, blank=True)
    time_worst = models.CharField(max_length=40, blank=True)
    space = models.CharField(max_length=40, blank=True)

    class Meta:
        ordering = ["module__order", "order"]

    def __str__(self):
        return self.title

    def get_absolute_url(self):
        return reverse("topic", args=[self.module.slug, self.slug])

    @property
    def has_complexity(self):
        return bool(self.time_worst or self.space)


class Problem(models.Model):
    EASY, MEDIUM, HARD = "easy", "medium", "hard"
    DIFFICULTY = [(EASY, "Easy"), (MEDIUM, "Medium"), (HARD, "Hard")]
    MODES = [("plain", "Plain values"), ("linked_list", "Linked list"), ("tree", "Binary tree")]
    COMPARE = [("exact", "Exact"), ("sorted", "Sorted outer"), ("sorted2", "Sorted inner and outer")]

    slug = models.SlugField(unique=True)
    title = models.CharField(max_length=160)
    category = models.CharField(max_length=60)
    difficulty = models.CharField(max_length=10, choices=DIFFICULTY)
    order = models.PositiveIntegerField(default=0)
    description = models.TextField()
    input_format = models.TextField(blank=True)
    output_format = models.TextField(blank=True)
    constraints = models.TextField(blank=True)
    func_name = models.CharField(max_length=60)
    starter_code = models.TextField()
    reference_solution = models.TextField()
    mode = models.CharField(max_length=20, choices=MODES, default="plain")
    compare = models.CharField(max_length=10, choices=COMPARE, default="exact")
    tests = models.JSONField(default=list, help_text='[{"args": [...], "expected": ...}]')
    example_count = models.PositiveSmallIntegerField(default=2)
    hints = models.JSONField(default=list)
    explanation = models.TextField(blank=True)
    time_complexity = models.CharField(max_length=40, blank=True)
    space_complexity = models.CharField(max_length=40, blank=True)
    external_url = models.URLField(blank=True)
    related = models.ManyToManyField("self", blank=True)

    class Meta:
        ordering = ["order", "id"]

    def __str__(self):
        return self.title

    def get_absolute_url(self):
        return reverse("problem", args=[self.slug])


class Submission(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="submissions")
    problem = models.ForeignKey(Problem, on_delete=models.CASCADE, related_name="submissions")
    source_code = models.TextField()
    status = models.CharField(max_length=20)
    passed = models.PositiveIntegerField(default=0)
    total = models.PositiveIntegerField(default=0)
    runtime_ms = models.FloatField(null=True, blank=True)
    memory_kb = models.FloatField(null=True, blank=True)
    submitted_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-submitted_at"]


class Progress(models.Model):
    IN_PROGRESS, COMPLETED = "in_progress", "completed"
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="progress")
    topic = models.ForeignKey(Topic, on_delete=models.CASCADE, related_name="progress")
    status = models.CharField(max_length=20, default=IN_PROGRESS)
    last_accessed = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ("user", "topic")
        ordering = ["-last_accessed"]


class Bookmark(models.Model):
    TOPIC, PROBLEM = "topic", "problem"
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="bookmarks")
    resource_type = models.CharField(max_length=10)
    resource_id = models.PositiveIntegerField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ("user", "resource_type", "resource_id")
        ordering = ["-created_at"]


class ContactMessage(models.Model):
    name = models.CharField(max_length=100)
    email = models.EmailField()
    message = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.name} <{self.email}>"
