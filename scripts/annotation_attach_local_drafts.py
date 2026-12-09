"""Attach a validated reference run to existing SV2 projects in local Label Studio."""

import argparse
import json
import logging
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PROJECTS = {
    "aspect": (10, "VietTrust — A05 — Aspect Test — SV2", 302),
    "type": (11, "VietTrust — A05 — Product Type Test — SV2", 30),
    "match": (12, "VietTrust — A05 — Product Match Test — SV2", 604),
    "spam": (13, "VietTrust — A06 — Live and Anchor — SV2", 382),
}


def attach(task, run, *, partial=False):
    """Create prediction records for unsubmitted tasks using the existing task identity."""
    from django.db import transaction
    from label_studio_sdk.label_interface import LabelInterface
    from projects.models import Project
    from tasks.models import Annotation, Prediction, Task

    project_id, title, expected = PROJECTS[task]
    project = Project.objects.get(id=project_id)
    # Some Windows consoles replace the em-dash separators during project setup.
    if "".join(filter(str.isalnum, project.title)) != "".join(filter(str.isalnum, title)):
        raise ValueError("Unexpected SV2 project title.")
    path = "ready_predictions.json" if partial else "predictions.json"
    rows = json.loads((run / path).read_bytes())
    provenance = json.loads((run / "run.json").read_bytes())
    model = provenance["label_studio_model_version"]
    if provenance["synthetic"] or provenance["task"] != task:
        raise ValueError("Prediction run does not belong to this project.")
    if not partial:
        completed = json.loads((run / "completed.json").read_bytes())
        if len(rows) != expected or completed["task"] != task or completed["validated"] != expected:
            raise ValueError("Project and draft counts differ.")
    interface = LabelInterface(project.label_config)
    with transaction.atomic():
        tasks = list(Task.objects.filter(project=project))
        index = {row.data["item_id"]: row for row in tasks}
        predictions = {row["data"]["item_id"]: row for row in rows}
        if len(tasks) != expected or len(index) != expected or len(predictions) != len(rows):
            raise ValueError("Duplicate tasks or unexpected project size.")
        if not predictions.keys() <= index.keys():
            raise ValueError("Drafts include an unknown task for this project.")
        confirmed = set(Annotation.objects.filter(task__project=project).values_list("task_id", flat=True))
        saved = {}
        for row in Prediction.objects.filter(project=project, model_version=model):
            if row.task_id in saved:
                raise ValueError("Duplicate model predictions in the project.")
            saved[row.task_id] = row.result
        fresh = []
        for item_id, source in predictions.items():
            target = index[item_id]
            if source["data"] != target.data or set(source) != {"data", "predictions"}:
                raise ValueError("Drafts differ from the project's blind tasks.")
            (prediction,) = source["predictions"]
            if prediction["model_version"] != model or interface.validate_prediction(prediction, return_errors=True):
                raise ValueError("Invalid prediction for project configuration.")
            if target.id in saved:
                if saved[target.id] != prediction["result"]:
                    raise ValueError("Existing prediction differs from the local artifact.")
            elif target.id not in confirmed:
                fresh.append(Prediction(
                    project=project, task=target, model_version=model, result=prediction["result"],
                ))
        Prediction.objects.bulk_create(fresh, batch_size=100)
        if rows and (project.model_version != model or not project.show_collab_predictions):
            project.model_version = model
            project.show_collab_predictions = True
            project.save(update_fields=["model_version", "show_collab_predictions"])
    print(f"Local project {project_id}: added={len(fresh)} existing={len(saved)} submitted={len(confirmed)}")


def main():
    """Use the existing local SV2 database and never create a human submission."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--task", choices=PROJECTS, required=True)
    parser.add_argument("--run", required=True)
    parser.add_argument("--partial", action="store_true", help="Attach only already checked batches.")
    args = parser.parse_args()
    data = ROOT / "data/annotations"
    base = (data / "llm_drafts").resolve()
    run = (base / args.run / args.task).resolve()
    if not run.is_relative_to(base):
        parser.error("Run must be inside the private draft directory.")
    profile = data / "labelstudio/minh"
    if not (profile / "label_studio.sqlite3").is_file():
        parser.error("The existing local SV2 database is required.")
    os.environ.update({
        "LABEL_STUDIO_BASE_DATA_DIR": str(profile), "LABEL_STUDIO_HOST": "http://127.0.0.1:8080",
        "COLLECT_ANALYTICS": "false", "DEBUG": "false",
    })
    logging.disable(logging.CRITICAL)
    from label_studio.server import _setup_env

    try:
        _setup_env()
        attach(args.task, run, partial=args.partial)
    except Exception as error:  # noqa: BLE001 -- database and validation errors can include review text.
        print(f"Attach failed ({type(error).__name__}); no private values are logged.")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
