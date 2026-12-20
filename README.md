# Kontaktwerk Pilot

A macOS panel for reviewing CRM email drafts with local checks and Claude Code. The interface is English. The optional draft writer handles English follow-ups for previously reviewed contacts. There is no send command or scheduled worker.

## Run the offline demo

Use macOS 14 or newer with Apple Command Line Tools, Swift and /usr/bin/python3 (3.9+). From the repository directory, choose a **new private folder outside Git**. The build is local and ad hoc signed.

```sh
python3 -B test_pilot.py
mkdir -m 700 ../pilot-private
python3 -B build.py ../pilot-private
open "../pilot-private/Kontaktwerk Pilot.app"
```

Choose **Load example**. The synthetic example has owner Demo, case 90001 and draft 901. Expect a contact match, follow-up 2027-01-12 and zero model tokens. The signature warning is intentional. No CRM account is needed. A missing follow-up is displayed as off and remains unchanged.

## How the modes work

| Mode | Operation | External access |
| --- | --- | --- |
| Local | Check copied draft text against the expected identifiers | None |
| Compact | Extract fields locally, then ask Sonnet to compare them | Claude Code |
| Live in CPX | Read the selected draft through Claude in Chrome | Private configuration required |
| Draft | Compose an English follow-up, check the case and open drafts, save once and read back | Private configuration and reviewed profile required |

For a compact test, sign into Claude Code and ensure the `claude` executable is on PATH **when building**. Copy example.txt to the clipboard, select Compact and click Check now. The configured model is `claude-sonnet-5-5`. Claude usage and billing depend on the local account. There is no Codex runtime or OpenAI API client. Switching modes does not start a batch.

## Private deployment

Browser mode is off in the public build. An authorized operator can pass a private JSON file instead of the directory to build.py. Keep the file, compiled app, screenshots, logs and CRM data outside version control. The local bundle stores these deployment settings in plain text. Never put passwords, cookies or API keys there.

- Set `workspace` to an existing absolute private directory, `claude` to the absolute path of your trusted Claude Code launcher and `base` to the approved HTTPS CRM prefix ending in /index.php?page=. Use the browser extension with the correct company profile. Enable `browser` explicitly for live checks.
- For draft creation enable `drafts` separately. Set `owner`, `sender`, `company`, `signature` (name only) and `contact`. Confirm the actual future Gmail sender matches the body. This pilot expects a manual signature and status 51 or 10.
- Place reviewed profiles in the workspace under work/auto18/profiles.json. Each key is a numeric CRM ID as a string. Each value needs owner, email, first, company, brief, topic, status (exact CRM label), date (ISO follow-up or the literal off), at (Unix seconds), hash and optional aliases. The hash comes from auto.fingerprint on the exact reviewed CRM detail text with history. Check permission, ownership, prior correspondence, opt-outs, partner address and open drafts before preparing the profile. The 24-hour check is additional protection. Profile creation and case selection remain operator tasks.
- An existing once-ID file blocks another save attempt. If interrupted, inspect the CRM before taking any action. Esc stops further work and cannot undo a saved draft. Automatic sending, applying status changes and retrying saves are outside the workflow.

## Limits

The adapter depends on the CRM layout. It uses accessibility references for controls and a screenshot-guided coordinate for the rich text editor. Test on a staging account before enabling writes. Browser hooks are application safeguards, not server permissions. Inspect the saved body, signature, recipient, status and date manually before any later action. Local audit streams may contain customer data. Follow your organization's retention rules.

Only source and fictional demo data are included. The team must supply its own authorized deployment settings.

## Browser context

Read-only checks request four Chrome MCP tools for tab selection, tab creation, navigation and page text. The local hook returns selected fields to Sonnet. Draft editing adds interactive page reading, form input and computer controls. The launcher explicitly excludes other known Chrome tools to reduce repeated context. Keep the action hooks enabled and review the catalog when upgrading the extension.

The editor checks the settings using named controls and keeps visual checks of the editor, typed text and saved draft. Measure read-only checks separately from draft creation. Include cache reads and writes in context totals and record elapsed time separately.
