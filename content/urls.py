from django.urls import path

from . import views

urlpatterns = [
    path("", views.home, name="home"),
    path("about/", views.about, name="about"),
    path("roadmap/", views.roadmap, name="roadmap"),
    path("docs/", views.docs, name="docs"),
    path("contact/", views.contact, name="contact"),
    path("healthz", views.healthz, name="healthz"),

    path("dashboard/", views.dashboard, name="dashboard"),
    path("progress/", views.progress_page, name="progress"),
    path("bookmarks/", views.bookmarks_page, name="bookmarks"),
    path("search/", views.search, name="search"),

    path("visualizer/", views.visualizer, name="visualizer"),
    path("problems/", views.problems, name="problems"),
    path("problems/<slug:slug>/", views.problem_detail, name="problem"),
    path("complexity/", views.complexity, name="complexity"),

    path("api/suggest/", views.api_suggest, name="api_suggest"),
    path("api/topic-code/<slug:slug>/", views.api_topic_code, name="api_topic_code"),
    path("api/progress/", views.api_progress, name="api_progress"),
    path("api/bookmark/", views.api_bookmark, name="api_bookmark"),
    path("api/submit/", views.api_submit, name="api_submit"),

    path("learn/<slug:slug>/", views.module_detail, name="module"),
    path("learn/<slug:module_slug>/<slug:slug>/", views.topic_detail, name="topic"),
]
