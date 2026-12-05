# Rabie Evidence Appendix

Capture the evidence below after Marawan's controller and app-factory dependencies and Nezar's shared layout are integrated. This checkout has no runnable Rabie pages yet, so no screenshots or viewport results are claimed.

| Requirement | Evidence to capture | Expected result | Status |
|---|---|---|---|
| FR-04 Resume Management | Resume page with 0, 1, and 5 files; invalid type and size errors | One default resume; max five; PDF/DOCX validation; snapshots unaffected by deletion | Pending browser run |
| FR-05 Search and Filtering | Search with keyword and combined filters, each sort, multiple pages, no matches | Eligible listings only; ten results per page; clear empty state | Pending browser run |
| FR-07 Application Submission | Apply page and successful submission | Complete profile required; all screening answers; initial Submitted history; recruiter notification; saved snapshot | Pending browser run |
| FR-08 Withdrawal | Confirmation and resulting history | Confirmation before withdrawal; Withdrawn recorded once; recruiter notified | Pending browser run |
| FR-09 Application Tracking | Applications list and history | Current status, chronological history, comments, Cairo-local times | Pending browser run |
| FR-10 Interview Responses | Invitation and each response action | Date/time, duration, mode, location/link; response persisted; recruiter notified | Pending browser run |
| FR-16 Status Updates / NFR-04 | Recruiter dossier status form and automated test output | Rejection needs a comment; status and one immutable history event commit atomically | Pending integration |
| NFR-05 Responsive Layout | Screenshots at 360, 768, 1024, and 1920 CSS px | Main screens usable without horizontal page scroll | Pending browser run |

After capture, store original screenshots in `Docs/evidence/` and add the filenames, browser/version, viewport, and date. Use test accounts only and exclude real personal data.
