from django.shortcuts import render, redirect
from django.http import HttpResponseRedirect
import random
from django.urls import reverse
from markdown2 import Markdown
from django.http import Http404, HttpResponseRedirect
from django.contrib import messages
from django import forms
from . import util


class NewEntryForm(forms.Form):
    title = forms.CharField(
        required=True,
        label="Title",
        widget=forms.TextInput(
            attrs={"placeholder": "Title", "class": "mb-4"}
        ),
    )
    content = forms.CharField(
        required=True,
        label="Content",
        widget=forms.Textarea(
            attrs={
                "class": "form-control mb-4",
                "placeholder": "Content (use markdown)",
                "id": "new_content",
            }
        ),
    )


def index(request):
    return render(request, "encyclopedia/index.html", {
        "entries": util.list_entries()
    })


def entries(request, entry):
    if entry not in util.list_entries():
        raise Http404
    content = util.get_entry(entry)
    return render(request, "encyclopedia/entry.html",
                  {"title": entry, "content": Markdown().convert(content)},)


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
    if request.method == "GET":
        title = entry
        content = util.get_entry(title)
        form = NewEntryForm({"title": title, "content": content})
        return render(
            request,
            "encyclopedia/edit.html",
            {"form": form, "title": title},
        )

    form = NewEntryForm(request.POST)
    if form.is_valid():
        title = form.cleaned_data.get("title")
        content = form.cleaned_data.get("content")
        util.save_entry(title=title, content=content)
        return redirect("entry", title)


def new(request):
    if request.method == "GET":
        return render(
            request, "encyclopedia/new.html", {"form": NewEntryForm()})

    form = NewEntryForm(request.POST)
    if form.is_valid():
        title = form.cleaned_data.get("title")
        content = form.cleaned_data.get("content")

        if title.lower() in [entry.lower() for entry in util.list_entries()]:
            messages.add_message(
                request, messages.WARNING, message=f'Entry "{title}" already exists',
                extra_tags="danger")
        else:
            with open(f"entries/{title}.md", "w") as file:
                file.write(content)
            return redirect("entry", title)

    else:
        messages.add_message(
            request, messages.WARNING, message="Invalid request form", extra_tags="danger")

    return render(
        request, "encyclopedia/new.html", {"form": form},
    )


def error_404_view(request, exception):
    return render('request, 404.html')
