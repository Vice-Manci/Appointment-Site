from django.shortcuts import render, redirect
from markdown2 import Markdown
from django.http import Http404
from django.contrib import messages
from django import forms

from . import util

import random


def index(request):
    return render(request, "encyclopedia/index.html", {
        "entries": util.list_entries()
    })


def entries(request, entry):
    if entry not in util.list_entries():
        raise Http404

    content = util.get_entry(entry)
    return render(request, "encyclopedia/entry.html", {"title": entry, "content": Markdown().convert(content)},)


def search(request):
    query = request.GET.get("q", "")
    if query is None or query == "":
        return render(
            request,
            "encyclopedia/search.html",
            {"found_entries": "", "query": query},
        )

    entries = util.list_entries()

    found_entries = [
        valid_entry
        for valid_entry in entries
        if query.lower() in valid_entry.lower()
    ]
    if len(found_entries) == 1:
        return redirect("entry", found_entries[0])

    return render(
        request,
        "encyclopedia/search.html",
        {"found_entries": found_entries, "query": query},
    )


def random_page(request):
    entries = util.list_entries()
    selectedPage = random.choice(entries)
    return redirect("entry", selectedPage)


def edit(request, entry):
    title = entry
    content = util.get_entry(title)

    if request.method == "POST":
        print(request.POST)
        title = request.POST["title"].strip()
        content = request.POST["content"].strip()

        if not title or not content:
            messages.add_message(
                request, messages.WARNING, message="Title and/or content is blank.",
                extra_tags="danger")
            return redirect("edit", entry)
        util.edit_entry(entry, title, content)
        return redirect("entry", title)
    return render(
        request,
        "encyclopedia/edit.html",
        {"title": title, "content": content},
    )


def new(request):
    if request.method == "POST":
        title = request.POST["title"].strip()
        content = request.POST["content"].strip()

        if not title or not content:
            messages.add_message(
                request, messages.WARNING, message="Title and/or content is blank.",
                extra_tags="danger")
            return redirect("new")

        if title.lower() in [entry.lower() for entry in util.list_entries()]:
            messages.add_message(
                request, messages.WARNING, message=f'Entry "{title}" already exists',
                extra_tags="danger")
        else:
            with open(f"entries/{title}.md", "w") as file:
                file.write(content)
            return redirect("entry", title)

    return render(request, "encyclopedia/new.html")


def error_404_view(request, exception):
    return render('request, 404.html')
