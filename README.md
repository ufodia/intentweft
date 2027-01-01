<p align="center">
  <img src="docs/studio.svg" width="100%" alt="IntentWeft flags two location fields outside the allowed analytics payload and identifies what to verify.">
</p>

<p align="center">
  <a href="https://ufodia.github.io/intentweft/">Visual walkthrough</a> ·
  <a href="#quick-start">Quick start</a> ·
  <a href="#use-it">Review modes</a> ·
  <a href="#what-a-finding-looks-like">Worked finding</a> ·
  <a href="#how-it-works">How it works</a> ·
  <a href="docs/INSTALLATION.md">Installation guide</a>
</p>

# IntentWeft

**Does the code still keep the promise in the brief?**

IntentWeft helps Codex and Claude Code trace a requirement to the lines that implement it, describe when it can fail and propose a check for the fix.

In the [sample location app](examples/location-privacy/REVIEW.md), the brief permits only an event name and a region code. `trackMapOpen()` also includes latitude and longitude. **Remove both fields and inspect the next test request.** The code establishes the mismatch. Production traffic remains unverified.

```text
$intentweft Review examples/location-privacy/analytics.ts against the brief
in that folder. Cite the fields that break the promise, propose the smallest
fix and tell me what a captured test request should contain.
```

After cloning, open [site/index.html](site/index.html) in your browser for the local walkthrough.

<p align="center">
  <img alt="CI status" src="https://img.shields.io/github/actions/workflow/status/ufodia/intentweft/validate.yml?branch=main&label=checks&style=flat-square">
  <img alt="MIT license" src="https://img.shields.io/github/license/ufodia/intentweft?style=flat-square">
  <img alt="Python 3.10 and newer" src="https://img.shields.io/badge/Python-3.10%2B-3776AB?style=flat-square&logo=python&logoColor=white">
  <img alt="Codex and Claude Code" src="https://img.shields.io/badge/Works%20with-Codex%20%2B%20Claude-6C63FF?style=flat-square">
</p>

## How it works

A finding follows one requirement from its source to a repeatable check.

<p align="center">
  <img src="docs/assets/intentweft-flow.svg" alt="Five review steps: define intent, trace evidence, test failure scenarios, take practical action, and report verification." width="100%">
</p>

## What you get

- **Four focused modes:** preflight, review, verify, and handoff.
- **Source-linked findings:** requirements, observed facts, inferences, and unknowns stay distinct.
- **Practical next steps:** each material finding names its trigger, impact, correction, and verification.
- **Honest results:** the report says what was inspected, which checks actually ran, and what remains unknown.
- **Optional report helpers:** a Markdown template, a structured JSON format, and a Python helper for file fingerprints and report consistency.
- [Edge and serverless reviews](skills/intentweft/references/edge-and-serverless.md) trace route placement, data consistency, cache variants and retry effects. The [offline comparison](skills/intentweft/scripts/compare_routes.py) groups paired timing samples by region, start state and cache result, retaining errors and missing observations.
- **Portable packaging:** one skill source and a local installer for Codex, Claude Code, or both.

The bundled installer and helper scripts need no API key, server, or third-party Python package.

## Quick start

Clone the repository and install IntentWeft into a project for both agents:

~~~bash
git clone https://github.com/ufodia/intentweft.git
cd intentweft
python scripts/install.py --agent both --scope project --project "/absolute/path/to/your-project" --dry-run
python scripts/install.py --agent both --scope project --project "/absolute/path/to/your-project"
~~~

Python 3.10 or later is required for the installer and helper scripts. The skill can also be installed manually by copying the complete `skills/intentweft/` folder. The installer checks all destinations first and refuses to overwrite an existing skill.

To install for one agent, pass `--agent codex` or `--agent claude`. To install for your user account across projects:

~~~bash
python scripts/install.py --agent both --scope user
~~~

On Windows, quote project paths that contain spaces. See the [installation guide](docs/INSTALLATION.md) for supported locations, manual installation, updates, and compatibility notes.

**Using ChatGPT?** Eligible accounts may upload the complete skill package through the Skills interface. See [ChatGPT installation and limits](docs/INSTALLATION.md#chatgpt). The upload and runtime have not been tested by this repository.

**Claude Code plugin**

~~~text
/plugin marketplace add ufodia/intentweft
/plugin install intentweft@intentweft
~~~

Invoke `/intentweft:intentweft`. Choose one Claude Code installation method to avoid loading duplicate copies.

To [update the plugin](https://code.claude.com/docs/en/plugins/install), run `claude plugin update intentweft@intentweft` in your terminal, then `/reload-plugins` in the session. This repository uses the Git revision as the plugin version. Claude Code may warn about the omitted version during validation.

## Use it

Start with `$intentweft` in Codex. In Claude Code, use `/intentweft` for a folder install or `/intentweft:intentweft` for the plugin. Describe the change and the project intent you want checked.

~~~text
Review this change against the project requirements.
Trace each material finding to source evidence, give me the smallest practical fix,
and report only the checks that actually ran. Keep the review within this change.
~~~

Choose a mode when it helps:

| Mode | Use it for |
| --- | --- |
| **Preflight** | Check a proposed plan against requirements and likely failure paths before implementation. |
| **Review** | Compare code, documents, or a change set with the intended outcome. |
| **Verify** | Revisit a finding after a fix and collect fresh evidence for the affected behavior. |
| **Handoff** | Give another agent a source-linked state it can reconstruct. |

Try a [session review](evals/fixtures/print-desk/review.md) or a [release check](evals/fixtures/catalogue/review.md) with synthetic evidence.

~~~text
$intentweft Review the recorded session from its starting revision to the final commit.
Which problems still affect the result? Separate unrelated edits and earlier corrections.
If release checks are supplied, match required jobs to this exact revision and report
which attempt supports each conclusion. Do not start a workflow.
~~~

You can also ask it to resolve conflicting instructions, review whether supplied documents support a claim, or prepare a release decision. Small tasks can stay as a short inline review; a durable report is optional.

## What a finding looks like

~~~text
F1 — Analytics event includes precise coordinates
Requirement — product-brief.md, “Data promise”
Evidence — analytics.ts, outgoing latitude/longitude fields
Trigger — the event is sent with a device position
Impact — the payload conflicts with the documented storage promise
Correction — remove precise coordinates and inspect related event fields
Verification — inspect a captured outgoing event after the fix
Status — not run; static inspection does not establish production traffic
~~~

Read the complete [worked example](examples/location-privacy/REVIEW.md) or explore the [synthetic evaluation cases](evals/README.md).

## Optional evidence helper

**Did the required tests run?** A JUnit suite can report zero failures when one test passed and the other was skipped. The [local JUnit check](skills/intentweft/references/review-protocol.md#check-a-junit-report) returns `review` in that example, with one pass and one skip. It compares case results with suite totals, flags retries and records the file fingerprint without printing test names or logs.

```sh
python -I -B skills/intentweft/scripts/evidence.py junit test-results/junit.xml --root .
```

For a durable JSON report, fingerprint only the files you selected:

~~~bash
python skills/intentweft/scripts/evidence.py snapshot --root /path/to/project --out sources.json product-brief.md src/analytics.ts
python skills/intentweft/scripts/evidence.py check report.json --root /path/to/project
python skills/intentweft/scripts/evidence.py recheck report.json --root /path/to/project
~~~

**Does each claim have a passing check?** A map event can omit both coordinates (R1) and accidentally drop the required region code (R2). If a report marks both requirements as met but its only passing check links to R1, [the optional coverage check](skills/intentweft/references/report-format.md#verify-requirement-coverage) names R2 and exits 1. Verify the missing assertion before claiming success.

```bash
python skills/intentweft/scripts/evidence.py check report.json --root . --require-coverage
```

Use `recheck` after a change to see stale or unavailable files alongside the recorded requirement, finding, and check IDs they affect. The old report stays intact so you can compare its basis with fresh evidence.

If an event dispatcher changes while the recorded analytics file stays the same, check whether the dispatcher was part of the previous review. Repeat `--changed-path` for each changed file. Inspect [unrecorded paths and missing evidence links](skills/intentweft/references/report-format.md#compare-the-change-list-with-file-evidence) before carrying a conclusion forward.

~~~bash
python skills/intentweft/scripts/evidence.py recheck report.json --root . --changed-path src/analytics.ts --changed-path src/dispatcher.ts
~~~

The helper reads the named files without network requests and stores paths and hashes, not file contents. It can detect listed files that have changed and check report structure and cross-references. It does not prove that a claim is true, find unlisted changes, run project tests, or certify correctness. See the [report format](skills/intentweft/references/report-format.md).

## Scope and limits

IntentWeft follows the host's permissions, project instructions, and the user's requested scope. A review request does not authorize deployment or publication. It does not guarantee that every problem will be found or certify security, legal outcomes, or correctness.

**“Ready” means ready within the stated scope and evidence.** Missing evidence stays visible, verification is limited to checks that actually ran, and accepted risks require an explicit decision.

The core skill uses common Agent Skills frontmatter and relative resource links. This repository documents local installation for Codex and Claude Code; ChatGPT account-level skills, Claude.ai, and remote sessions may need different packaging.

## Development and evaluation

Run the repository checks locally:

~~~bash
python scripts/check_repository.py
python -m unittest discover -s tests -v
~~~

GitHub Actions runs these checks on Ubuntu, Windows, and macOS with Python 3.10, 3.12, and 3.15. They check packaging and helper behavior, not model review quality. The synthetic evaluation procedure and its limits are in [evals/README.md](evals/README.md); the recorded scope is in [eval results](evals/RESULTS.md).

See [contributing](CONTRIBUTING.md), [security reporting](SECURITY.md), and the [MIT license](LICENSE).

## Related project

[**Venturemorph**](https://github.com/ufodia/venturemorph) helps founders and product teams revisit product direction, growth experiments, and brand decisions as evidence changes.

## Official format references

- [OpenAI: Build skills](https://learn.chatgpt.com/docs/build-skills)
- [Claude Code: Extend Claude with skills](https://code.claude.com/docs/en/skills)
- [Agent Skills specification](https://agentskills.io/specification)

## Support this project

<p align="center">
  <a href="https://buymeacoffee.com/ufodia">
    <img src="https://cdn.buymeacoffee.com/buttons/v2/default-yellow.png" alt="Buy Me a Coffee" height="60">
  </a>
</p>
