# BasketIQ — Final Outstanding Issues

| ID | Severity | Issue Description | Status / Owner Action Required |
| :--- | :---: | :--- | :--- |
| **AUD-01** | **P0** | Original university project report (`.docx`/`.pdf`), original approved abstract, KL University logo, and verified team member names/IDs are missing from the workspace, blocking Phase 15.1 (`BasketIQ_Final_Project_Report.docx/.pdf`). | Owner to place reference report & abstract in `docs/reference/` and confirm team member details. |
| **AUD-02** | **P0** | Phase 15.2 (`academic/final_defence/` `.pptx`/`.pdf` & viva materials) and Phase 15.3 (`BasketIQ_Final_*_Submission.zip` + clean-room verification) are blocked on `AUD-01` and local install approval for `python-pptx`, `python-docx`, and `reportlab`. | Owner to approve package installation and provide `AUD-01` documents. |
| **AUD-03** | **P1** | Live MySQL `basketiq_dev` persistence has not been runtime-verified because private owner MySQL credentials were not configured; local demonstration currently uses ephemeral H2. | Optional owner MySQL configuration per Phase 14.1 guide. |
| **AUD-04** | **P2** | On `/catalogue` at `768×1024` tablet viewport, the 3-column product grid container expands to `848px` (`80px` wider than `768px`, visually scaled by webview without visible clipping). | Minor CSS responsive grid tweak if desired after audit approval. |
| **AUD-05** | **P2** | In `BvsLaboratoryTab.jsx` Stability Highlights, empty parentheses `()` appear after each rule's `S` score when `stability_tier` is absent in summary objects. | Minor UI polish if desired after audit approval. |
