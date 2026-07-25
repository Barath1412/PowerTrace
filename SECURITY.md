# Security Policy

## Reporting Security Issues

The PowerTrace project takes security vulnerabilities seriously. If you discover a security vulnerability in this repository, please follow these reporting guidelines:

1. **Do NOT report security vulnerabilities in public GitHub issues.**
2. Send a detailed report of the issue directly to the project maintainers.
3. Include:
   - Description of the vulnerability
   - Steps to reproduce
   - Potential impact
   - Suggested remediation (if known)

## Secret Management Policy

- **Environment Credentials**: All tokens, API keys, database credentials, and secret strings MUST be stored in `.env` files and accessed via `config.py`.
- **Never Commit Secrets**: Secrets must NEVER be committed to Git. Local `.env` files are excluded in `.gitignore`.
- **Secret Rotation**: If a secret is inadvertently committed or exposed, it must be **revoked immediately** at the provider source (e.g., Telegram BotFather) and rotated. Removing the file in a subsequent commit does NOT remove the secret from Git history; history scrubbing using `git-filter-repo` is required.

## Security Practices

- **Input Validation**: All API inputs are validated using Pydantic models with strict type and array size checks.
- **Secret Masking**: Application logs filter and mask sensitive data patterns before writing to output streams.
- **CORS Constraints**: Cross-Origin Resource Sharing (CORS) is restricted to configured origins in `CORS_ORIGINS`.
