# Troubleshooting

Marketing Command Center helps plan and generate marketing campaigns with local or hosted AI models. Use these checks when setup, model access, or generated output does not work as expected.

## Setup does not finish

- Confirm that Python is installed and available from the terminal you use to start the project.
- Run the setup from the repository root so relative paths resolve correctly.
- If package downloads fail, check your network connection and any proxy settings, then retry.
- Keep the first error message, because later errors often follow from it.

## A model cannot be reached

- Confirm that the selected provider account is active and that the model is available to it.
- Recheck environment variable names and values for typing errors. Never post API keys in an issue.
- If you use a local model, confirm that the local server is running before starting a campaign.
- Try a short test prompt before running a full campaign.

## The dashboard does not open

- Check the terminal output for the address and port the dashboard is using.
- If the port is already in use, stop the other process or choose a different port if the project allows it.
- Reload the page after restarting the dashboard.
- Try a private browser window to rule out a stale cached page.

## Campaign output is empty or incomplete

- Check that the brand, audience, and campaign inputs are filled in.
- Look for provider rate limit or quota errors in the terminal output.
- Run a smaller campaign first to see whether the problem affects one step or the whole workflow.
- Save the prompt and settings that produced the incomplete output, with secrets removed.

## Reporting a problem

Open an issue with your operating system, Python version, model provider and model name, steps to reproduce the problem, expected behaviour, actual behaviour, and redacted error text.
