# Frequently asked questions

## What is Marketing Command Center?

It is a local-first marketing dashboard for Windows. You can plan campaigns, review English and Spanish drafts, and track performance. It is built with Python and SQLite, and local AI support is optional.

## Do I need an internet connection or an AI account?

The dashboard is designed to run locally. Start with `START-COMMUNITY.cmd` for the community setup. Use `START-WITH-LOCAL-AI.cmd` only when you want the optional local AI features and have a supported local model available.

## Where is my data stored?

Campaign and performance data is stored locally in SQLite. Back up the database file before moving the project or testing a change that alters stored data, and do not commit private campaign data or credentials.

## Which languages are supported for drafts?

The project is set up for reviewing English and Spanish drafts. Always review generated or translated text before publishing, especially names, prices, dates, and claims.

## What should I include in a bug report?

Include your Windows and Python versions, which start script you used, the steps that reproduce the problem, what you expected, what happened instead, and the full error message. Remove API keys, tokens, customer data, and other private information before posting.

## How can I contribute?

Read `CONTRIBUTING.md`, keep changes focused, and explain how you tested them. Documentation fixes and small, well-tested improvements are welcome.
