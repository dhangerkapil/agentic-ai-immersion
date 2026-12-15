---
title: Instructor FAQ
sidebar_label: Instructor
sidebar_position: 2
slug: /faq/instructor
---

# Instructor FAQ

## Where do I start?

Read the [Plan](/plan) and the [workshop guide](/docs/workshop-guide). Each module page has a facilitator runbook.

## How do I collect attendee progress?

Ask attendees to export their progress JSON from the [workshop tracker](/workshop) at the closeout. The [report](/report) page
prints a per-track summary and their roadmap.

## Which format should I run?

Run the [core one-day agenda](/docs/workshop-guide/delivery-guide#core-1-day) for a first engagement. Choose the
[two-day](/docs/workshop-guide/delivery-guide#standard-2-days) or
[three-to-four-day](/docs/workshop-guide/delivery-guide#deep-dive-3-to-4-days) agenda when the team will build a pilot.
The [time estimates per track](/docs/workshop-guide/delivery-guide#time-estimates-per-track) help you trim or extend.

## How many facilitators do I need?

One lead facilitator and one proctor per 8 to 10 attendees for hands-on labs. See
[roles](/docs/workshop-guide/delivery-guide#roles) for each role's responsibilities.

## When should attendees do the readiness pre-work?

The customer's platform owner runs the readiness check and shares the results one to two weeks before the workshop. Most lost time on day one is permissions and model
quota, so fix those early with the
[prerequisites checklist](/docs/workshop-guide/delivery-guide#prerequisites-and-permissions-checklist).

## What do I do when a module fails in the room?

Use the [troubleshooting runbook](/docs/workshop-guide/delivery-guide#troubleshooting-runbook). If you can't fix it in a few
minutes, switch the attendee to pair with a neighbour and log the issue. If a module is marked Blocked, demo it from the
recorded output or skip it, and say why.

## How do I run the demo modules?

Demo modules are facilitator-led. Run them on your own environment and project the screen. Attendees don't need extra
permissions for them. The [facilitation guide](/docs/workshop-guide/facilitation) has notes per track.

## How do I update a module's last-validated date?

Run the module end to end, then update `lastValidated` in its `website/data/modules/<ID>.json` file and open a pull request with the run
output. Keep the status label honest: if it no longer runs, mark it Blocked with the reason.
