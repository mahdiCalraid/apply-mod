# Opportunity Pipeline

One row per submitted application, newest at the bottom. The assistant writes a row only when an application is submitted on visible proof (`apply_mod/scripts/record_submit.py`), with the confirmation URL in Link and a follow-up date `workflow.follow_up_days` later (from `apply_mod/config.json`); a job that is being prepared or waiting on you has no row yet (its state is in `_applications/<job>/state.json`). You can add or edit rows by hand: the assistant keeps your changes.

Status values: submitted (written by the assistant); interviewing, offer, rejected, withdrawn, closed (yours to set).

| Date | Company — Role | Location | Status | Next action | Follow-up | Link | Notes |
|---|---|---|---|---|---|---|---|
