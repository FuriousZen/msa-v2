import hashlib

from django.contrib.auth.decorators import login_required, user_passes_test
from django.db import transaction
from solar.repository import lock_edits
from django.core.paginator import Paginator
from django.http import HttpResponse, HttpResponseBadRequest
from django.shortcuts import redirect, render
from django.views.decorators.http import require_POST

from solar.forms import ProjectForm, RecordForm
from solar.models import Installation, Prediction, Release, Snapshot
from solar.intake import FIELDS, read_sheet, store_frame
from solar.ml import folds, split
from django.core.management import call_command
from django.core.management.base import CommandError
from solar.releases import refit
from solar.service import estimate, source


@login_required
def home(request):
    release = Release.objects.defer("artifact").filter(active=True).first()
    form = ProjectForm(request.POST if request.method == "POST" else None)
    if request.method == "POST" and form.is_valid() and release:
        inputs = form.cleaned_data
        result = estimate(inputs, details=True)
        inputs["issued"] = inputs["issued"].isoformat()
        prediction = Prediction.objects.create(owner=request.user, inputs=inputs,
                                               release_id=result["release"], days=result["days"])
        request.session["estimate"] = {**result, "completion": result["completion"].isoformat(), "id": prediction.pk}
        return redirect("result")
    return render(request, "home.html", {"form": form, "release": release})


@login_required
def result(request):
    item = request.session.get("estimate")
    if not item:
        return redirect("home")
    prediction = Prediction.objects.get(pk=item["id"], owner=request.user)
    return render(request, "home.html", {"result": item, "form": ProjectForm(initial={
        **prediction.inputs, **{key: {True:"yes", False:"no", None:""}[prediction.inputs.get(key)]
                                for key in ("residential", "battery")}
    }), "release": prediction.release})


@login_required
def history(request):
    items = Prediction.objects.filter(owner=request.user).order_by("-pk")
    return render(request, "history.html", {"page": Paginator(items, 15).get_page(request.GET.get("page"))})


@user_passes_test(lambda user: user.is_staff)
def records(request):
    if source() == "empty":
        return redirect("intake")
    form = RecordForm(request.POST if request.method == "POST" else None)
    if request.method == "POST":
        with transaction.atomic():
            lock_edits()
            if form.is_valid():
                Installation.objects.create(**form.cleaned_data)
                return redirect("records")
    rows = Installation.objects.order_by("-pk")
    return render(request, "records.html", {"page": Paginator(rows, 15).get_page(request.GET.get("page")),
                  "form": form, "count": rows.filter(active=True).count(),
                  "release": Release.objects.filter(active=True).only("id").first()})


@user_passes_test(lambda user: user.is_staff)
@require_POST
def change(request):
    action = request.POST.get("action")
    if action == "fit":
        try:
            refit()
        except (Release.DoesNotExist, ValueError) as exc:
            return HttpResponseBadRequest(str(exc))
    elif action in ("remove", "restore") and request.POST.get("id", "").isdecimal() and len(request.POST["id"]) <= 9:
        with transaction.atomic():
            lock_edits()
            if action == "remove" and Installation.objects.filter(active=True).count() <= 1:
                return HttpResponseBadRequest("Keep at least one project.")
            Installation.objects.filter(pk=request.POST["id"]).update(active=action == "restore")
    else:
        return HttpResponseBadRequest("Unknown action")
    return redirect("records")

def workspace(request):
    context = {"kind": source()}
    if request.user.is_authenticated and request.path in ("/", "/result/", "/records/"):
        context["suggestions"] = {
            field: list(Installation.objects.filter(active=True).order_by(field).values_list(field, flat=True).distinct()[:100])
            for field in ("city", "installer", "mount", "permit_type", "work_type")
        }
    return context


@user_passes_test(lambda u: u.is_staff)
def intake(request):
    if request.GET.get("template"):
        return HttpResponse(",".join(FIELDS) + "\n", content_type="text/csv",
                            headers={"Content-Disposition": "attachment; filename=projects.csv"})
    snapshot = Snapshot.objects.defer("records").first()
    trained = Release.objects.filter(active=True).exists()
    error = None
    preview = None
    if request.method == "POST":
        try:
            if request.POST.get("action") == "train" and snapshot and not trained:
                call_command("train_models")
                return redirect("home")
            if snapshot:
                raise ValueError("A dataset is already present. Use a separate workspace.")
            upload = request.FILES.get("sheet")
            if not upload or upload.size > 5000000:
                raise ValueError("Select a CSV or XLSX file up to 5 MB.")
            contents = upload.read()
            digest = hashlib.sha256(contents).hexdigest()
            frame, initial = read_sheet(upload.name, contents)
            dev, test = split(frame)
            list(folds(dev))
            preview = {"initial": initial, "kept": len(frame), "test": len(test), "dev": len(dev)}
            if request.POST.get("confirm"):
                if request.session.pop("checked", None) != digest:
                    raise ValueError("Choose the file you checked or preview the new file first.")
                store_frame(frame, "private", initial)
                return redirect("intake")
            request.session["checked"] = digest
        except (CommandError, ValueError) as exc:
            error = str(exc)
    return render(request, "intake.html", {"snapshot":snapshot, "trained":trained, "error":error, "preview":preview})
