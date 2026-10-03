# Contributing

Thank you for considering contributing to this project. A few quick guidelines:

- Fork the repository and create a feature branch for your changes.
- Run the test suite locally before opening a pull request.
- Keep changes focused and well-documented; small PRs are easier to review.
- For code style, follow standard Python conventions (PEP8). Use `black` or an autoformatter if possible.
- When adding credentials or secrets, do not commit them — use environment variables and update `.env.example`.

If you're adding features related to M-PESA integration, include tests that mock external Daraja calls.
