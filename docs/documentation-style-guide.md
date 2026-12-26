# Documentation style guide

This guide keeps Marketing Command Center documentation useful for community users, local AI users, and contributors.

## Start with the reader goal

- Say whether a guide is for the community setup, a local AI setup, or development.
- List required accounts, models, services, and operating system support first.
- Use the same feature and button names as the dashboard.
- Explain marketing terms where a new user may not know them.

## Structure setup guides

1. Describe the result after setup.
2. List prerequisites and where to obtain them.
3. Give commands or clicks in order.
4. Show how to confirm that the dashboard and router are running.
5. Add fixes for common startup and model selection errors.

## Examples and privacy

- Use fictional brands, campaigns, audiences, and performance figures.
- Remove API keys, tokens, customer lists, and private campaign data.
- Label sample results as examples, not promised marketing outcomes.
- State currency, date range, and data source for any reported metric.

## Formatting

- Use sentence case headings and short paragraphs.
- Put commands, file names, model names, and settings in code formatting.
- Give screenshots descriptive alternative text.
- Link to `CONTRIBUTING.md`, `SECURITY.md`, and the pull request template where relevant.

## Review checklist

- Follow startup steps from a clean checkout where possible.
- Check that script names match files such as `dashboard.py` and `router.py`.
- Confirm that model guidance matches `choose_models.py`.
- Remove instructions for services or models that are no longer supported.
