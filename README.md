# Kontaktwerk Pilot 2.1

A macOS panel for reviewing CRM email drafts with local checks and Claude Code. The interface is English. The optional draft writer handles English follow-ups for previously reviewed contacts. There is no send command or scheduled worker.

## Install Freefall for Claude Code Desktop

Use Apple Silicon, macOS 14+, Xcode Command Line Tools, Git and native Python 3.12 with pip. For live checks, connect Claude Code and Claude in Chrome to the correct company browser profile. This is a scoped integration of [Freefall](https://github.com/walidboulanouar/freefall) 0.3.0 via stdio. It uses Freefall's MCP server and frame queue for status cards. The installer does not enable a global control agent, microphone, raw desktop feed or auto-send.

Clone the public code into a trusted location. Install to a **new private directory outside the clone**. The first install fetches pinned upstream source and hash-checked dependencies. Keep the installation in its original location.

```sh
git clone https://github.com/akiotaota-star/kontaktwerk-pilot.git
cd kontaktwerk-pilot
python3.12 -B install.py "../Pilot Demo"
open "../Pilot Demo/Kontaktwerk Pilot.app"
```

Open **Kontaktwerk Guide** inside the installation in Claude Desktop → Code → Local. Use the Sonnet ID in project settings. Review the project-scoped MCP launcher when prompted. Ask Claude to use `freefall_observe`. A new demo correctly reports no fresh live check. To see the offline fixture choose Manual check → Local → Load example.

### Private team setup

For a separate live install create a private JSON file outside Git. Replace the illustrative values with your approved HTTPS CRM prefix, local executable and the exact manager profile. Use the numeric manager ID from the selected follow-up dropdown and the owner email from the CRM contact header. Do not include passwords, API keys, session cookies or login codes.

```json
{
  "base": "https://crm.example.invalid/index.php?page=",
  "claude": "/absolute/path/to/claude",
  "browser": true,
  "drafts": false,
  "owner": "Example Manager",
  "manager_id": "123",
  "manager_email": "manager@example.invalid",
  "record_review": false
}
```

```sh
python3.12 -B install.py "../Pilot Team" --config "../private.json"
open "../Pilot Team/Kontaktwerk Pilot.app"
```

Open the matching Guide folder in Claude Code. Try “Use pilot_followup for CRM 90001. Check the owner, status and date. Read only.” Substitute a visible record on that manager's first list page. Activity shows the requested owner and ID, then the verified result or a hold. The draft field stays blank for list checks. A timestamp marks the last update. A finished check is a snapshot. The app does not poll CRM while idle.

The check requires both the selected manager and an exact list link, then a matching owner email on the detail page. Missing or truncated data can cause a hold. A missing address refers only to the visible contact header. No outbound action follows. Follow-up review uses Sonnet through the Claude Code launcher and may consume additional quota. Reported tokens cover that inner check only.

Keep the installation private. Operational logs and receipts live under work. Optional record_review sends browser snapshots to the configured Claude session and retains the review stream locally, which can include other contacts. Leave it off unless recording is authorized. The five-minute draft card is separate from list reviews. Use pilot_refresh only for a locally saved draft with a matching receipt. Read-only installations can use the manual live check for a known draft. See GUIDE.md for tool behavior.


## Version 2.0 • Contact workflow

Each manager uses a separate private configuration and their own signed-in company browser. Keep the manager ID, name and owner email together. The Activity panel displays the active run, verified log count, status and follow-up. A completed run is a snapshot. Click **Open record** to check the CRM directly.

**New CRM test…** creates a real, persistent test record. Confirm the displayed manager before continuing. Pilot sets an empty recipient and disables reminders. Sonnet saves one contact, then two simulation notes with status 1 and 2. Pilot reopens the record after each save. The notes explicitly state that no mail went out. Exclude TEST records from reporting and outreach. No deletion, sending or Gmail permission is part of this test.

For a Claude Code run, the operator can instead create a private file `work/desktop18/approved-DemoRun001.json` in the installation with permissions 0600. Use a fresh unique key and your own manager ID.

```json
{"action":"simulate","manager":"123"}
```

Ask Claude to run `pilot_contact` once with key `DemoRun001` within 30 minutes. Use either the button or the tool for one test. Each key is consumed once. If a browser action fails, check the last saved record and history before proceeding. An interrupted save can have succeeded. Never start a second test to repair the first. To stop further actions, place a file called STOP inside the active work/desktop18/contact-KEY directory. This cannot cancel a save already in flight.

To resume an interrupted simulation, inspect its exact record and count its saved simulation notes first. With a fresh approval key, supply the original run key, saved CRM ID and verified stage (0, 1 or 2). The tool checks the original creation receipt, manager, test name and live history. It cannot create another record in this mode.

```json
{"action":"resume_test","original":"DemoRun001","crm":"90001","stage":1}
```

Local activity, page evidence and Claude streams may contain private CRM data. Limit access and retain only as needed. Browser actions are restricted to a new tab and the next expected operation. The JavaScript fallback selects a visible No option and verifies the form values. No generic JavaScript command is available through the Guide.


### Reviewed publisher operations • preview

These paths have offline coverage only. Keep them disabled until validated in a sandbox. The separate private flag `contact_writes` must be true. Never grant a blanket permission to log outreach. Prepare exactly one reviewed file per operation with an 8–15 character key using letters, numbers, underscores or hyphens. The manager must match your profile. The operator is responsible for matching the evidence, checking duplicates and ensuring the correct browser login. A draft is never proof of contact.

- Create requires a duplicate check and starts with reminders off. Supply a company of at most 32 characters and one to eight fields.
- Edit requires the exact previous values of every field. The operation stops when the values, record or owner differ.
- Log records an already confirmed contact and advances a single step from 0 through 9. It leaves reminders unchanged. The tool checks the visible history for repeated evidence. It does not independently verify external evidence. Never use it when the CRM has already recorded the same event.

Examples use fictional data. Put only one object in a plan.

```json
{"action":"create","manager":"123","company":"Demo Ltd","reviewed":true,"deduplicated":true,"fields":{"app":"Demo","website":"https://example.invalid"}}
```
```json
{"action":"edit","manager":"123","company":"Demo Ltd","reviewed":true,"crm":"90001","before":{"city":""},"fields":{"city":"Tokyo"}}
```
```json
{"action":"log","manager":"123","company":"Demo Ltd","reviewed":true,"crm":"90001","confirmed":true,"previous":1,"evidence":"Meeting-123","note":"Reviewed integration options"}
```

The editor supports first, last, app, website, phone, city, country, email, visits, global_rank and local_rank. Supply verified values yourself. This release has no automatic Similarweb lookup, tag editing or related-site creation.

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

For a compact test, sign into Claude Code and ensure the `claude` executable is on PATH **when building**. Copy example.txt to the clipboard, select Compact and click Check now. Pilot starts on Sonnet 5.6. At the first model run each day, each installation checks Anthropic's official [model catalog](https://platform.claude.com/docs/en/models/overview.md) for a newer stable Sonnet ID. One short tool-free Claude request tests a newer candidate against the local account. This probe uses quota. The app advances only if the canonical ID matches. A failed check keeps the last selected version and retries after one hour on demand. No background job runs. The managed Guide project picks up changes in a new session. Separate installations must upgrade Pilot once to enable these checks. Keep Claude Code current and restart older sessions after an upgrade. No automatic fallback to Haiku or Opus is configured. The Activity panel shows the verified model ID after a successful check. Claude usage and billing depend on the local account. There is no Codex runtime or OpenAI API client. Switching modes does not start a batch.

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
