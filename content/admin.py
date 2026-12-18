from django.contrib import admin

from .models import Bookmark, ContactMessage, Module, Problem, Progress, Submission, Topic


@admin.register(Module)
class ModuleAdmin(admin.ModelAdmin):
    list_display = ("order", "title", "slug")


@admin.register(Topic)
class TopicAdmin(admin.ModelAdmin):
    list_display = ("title", "module", "group", "order")
    list_filter = ("module", "group")
    search_fields = ("title", "summary")


@admin.register(Problem)
class ProblemAdmin(admin.ModelAdmin):
    list_display = ("title", "category", "difficulty")
    list_filter = ("category", "difficulty")
    search_fields = ("title", "description")


admin.site.register([Submission, Progress, Bookmark, ContactMessage])
