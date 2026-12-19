from flask import Blueprint, abort, current_app, flash, redirect, request, send_file, url_for
from flask.views import MethodView

from src.controllers.base_controller import BaseController
from src.models import applicant_note, applicant_review
from src.models.application import STATUSES
from src.services.file_store import FileStore, FileStoreError

bp = Blueprint("applicants", __name__, url_prefix="/recruiter")


class ApplicantListController(BaseController, MethodView):
    def get(self, listing_id: int):
        user = self.requireApprovedRecruiter()
        filters = applicant_review.clean_filters(request.args)
        found = applicant_review.list_applicants(current_app.extensions["database"], user["id"], listing_id, filters)
        if found is None:
            self.deny()
        listing, applicants = found
        return self.render(
            "review/applicants.html", listing=listing, applicants=applicants, filters=filters, statuses=STATUSES,
        )


class DossierController(BaseController, MethodView):
    def page(self, user, application_id, note_text=None, note_errors=None):
        database = current_app.extensions["database"]
        dossier = applicant_review.get_dossier(database, user["id"], application_id)
        if dossier is None:
            self.deny()
        note = applicant_note.get(database, user["id"], application_id)
        if note_text is not None:
            note = note | {"draft": note_text}
        return self.render(
            "review/dossier.html", dossier=dossier, statuses=applicant_review.RECRUITER_STATUSES,
            note=note, note_errors=note_errors or {},
        )

    def get(self, application_id: int):
        return self.page(self.requireApprovedRecruiter(), application_id)


class ApplicantNoteController(DossierController):
    def get(self, application_id: int):
        self.requireApprovedRecruiter()
        return redirect(url_for("applicants.dossier", application_id=application_id), code=303)

    def post(self, application_id: int):
        user = self.requireApprovedRecruiter()
        self.requireCsrf()
        body = request.form.get("note", "")
        errors = applicant_note.save(current_app.extensions["database"], user["id"], application_id, body)
        if errors is None:
            abort(404)
        if errors:
            return self.page(user, application_id, body, errors), 422
        flash("Private note saved. Only you can see it.")
        return redirect(url_for("applicants.dossier", application_id=application_id) + "#note-title", code=303)


class SnapshotController(BaseController, MethodView):
    def get(self, application_id: int):
        user = self.requireApprovedRecruiter()
        snapshot = applicant_review.get_snapshot(current_app.extensions["database"], user["id"], application_id)
        if snapshot is None:
            self.deny()
        try:
            stream = FileStore.open(snapshot["snapshot_key"])
        except FileStoreError:
            abort(404)
        return send_file(
            stream, mimetype=snapshot["snapshot_mime"], as_attachment=True, download_name=snapshot["snapshot_name"],
        )


bp.add_url_rule("/listings/<int:listing_id>/applicants", view_func=ApplicantListController.as_view("list"))
bp.add_url_rule("/applications/<int:application_id>", view_func=DossierController.as_view("dossier"))
bp.add_url_rule("/applications/<int:application_id>/note", view_func=ApplicantNoteController.as_view("note"))
bp.add_url_rule("/applications/<int:application_id>/resume", view_func=SnapshotController.as_view("resume"))