# Official sources reviewed during bootstrap design (2026-11-21)

- Freebuff CLI: https://github.com/CodebuffAI/freebuff (`npm install -g freebuff`)
- Freebuff skills and instructions: https://freebuff.com/perspectives/blog/solution-recommendation/skip-the-app-builder-subscription-build-your-mvp-with-a-free-coding-agent
- GitHub Spec Kit: https://github.com/github/spec-kit/blob/main/docs/installation.md
- Generic Spec Kit integration: https://github.com/github/spec-kit/blob/main/src/specify_cli/command_init.py
- PostgreSQL Windows: https://www.postgresql.org/download/windows/
- EDB installer flags: https://www.enterprisedb.com/docs/supported-open-source/postgresql/installing/command_line_parameters/
- Python 3.13.17 downloads: https://www.python.org/ftp/python/3.13.17/
- Node 24.22.3: https://nodejs.org/dist/v24.22.3/
- Git for Windows: https://github.com/git-for-windows/git/releases/latest

Installers require Internet. Node MSI is SHA256 validated against `SHASUMS256.txt` from nodejs.org. Python/Git/EDB installers are checked for valid Authenticode signatures. Signatures prove publisher integrity, not absolute safety.
