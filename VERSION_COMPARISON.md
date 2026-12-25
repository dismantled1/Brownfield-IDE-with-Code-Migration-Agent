# Version comparison

Compared the current source with `Brownfield-IDE-with-Code-Migration-Agent-main (1).zip`.
The archive was inspected without replacing the working project.

## Restored

- Migration downloads for a selected file, its folder, and the complete generated project.
- ZIP size and file count, staging location, and source/target language indicator.
- Python output fence cleanup when the cleaned result parses successfully.
- A project-aware search index that switches with the workspace.

Downloads contain generated files from the active session. Folder selection is limited
to the selected path and cannot traverse outside the generated output.

## Retained

- Current chat and agent context handling, local frontend libraries and terminal controls.
- Separate editable inventory demo, workspace safeguards, validation and rollback protections.
- Existing migration workflow, review, approval and application screens.

## Verification

The Python regression suite and sample tests passed, along with JavaScript syntax
checks and Python compilation. Live AI migration generation was not exercised.
