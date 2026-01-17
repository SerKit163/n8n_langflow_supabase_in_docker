#!/usr/bin/env python3
"""
Установочный скрипт для Docker деплоя.
"""

from __future__ import annotations

import argparse
import subprocess
from pathlib import Path


def run(cmd: list[str], cwd: Path | None = None) -> None:
    subprocess.check_call(cmd, cwd=str(cwd) if cwd else None)


def load_env_template(project_dir: Path) -> str:
    template = project_dir / "env.example"
    if template.exists():
        return template.read_text(encoding="utf-8")
    return ""


def apply_env_overrides(env_text: str, overrides: dict[str, str]) -> str:
    lines = env_text.splitlines()
    existing_keys = {line.split("=", 1)[0] for line in lines if "=" in line and not line.strip().startswith("#")}
    updated_lines: list[str] = []
    for line in lines:
        key = line.split("=", 1)[0] if "=" in line and not line.strip().startswith("#") else None
        if key and key in overrides:
            updated_lines.append(f"{key}={overrides[key]}")
        else:
            updated_lines.append(line)
    for key, value in overrides.items():
        if key not in existing_keys:
            updated_lines.append(f"{key}={value}")
    return "\n".join(updated_lines).strip() + "\n"


def main() -> None:
    parser = argparse.ArgumentParser(description="Docker install for Info Bot")
    parser.add_argument("--repo", help="Git репозиторий (если нужно клонировать)")
    parser.add_argument("--dir", default="info-bot", help="Папка для установки")
    parser.add_argument("--public-admin-url", default="https://your-domain.example")
    parser.add_argument("--mini-app-url", default="")
    parser.add_argument("--use-postgres", action="store_true")
    parser.add_argument("--db-user", default="info_bot_user")
    parser.add_argument("--db-password", default="change_me")
    parser.add_argument("--db-name", default="info_bot")
    args = parser.parse_args()

    target_dir = Path(args.dir).resolve()

    if args.repo:
        if target_dir.exists():
            raise SystemExit(f"Target directory already exists: {target_dir}")
        run(["git", "clone", args.repo, str(target_dir)])
    elif not target_dir.exists():
        raise SystemExit(f"Project directory not found: {target_dir}")

    env_path = target_dir / ".env"
    if not env_path.exists():
        env_text = load_env_template(target_dir)
        mini_app_url = args.mini_app_url or f"{args.public_admin_url}/mini-app"
        overrides = {
            "PUBLIC_ADMIN_URL": args.public_admin_url,
            "MINI_APP_URL": mini_app_url,
            "ALLOWED_ORIGINS": args.public_admin_url,
        }
        if args.use_postgres:
            overrides["DB_URL"] = (
                f"postgresql+asyncpg://{args.db_user}:{args.db_password}"
                f"@db:5432/{args.db_name}"
            )
            overrides["POSTGRES_DB"] = args.db_name
            overrides["POSTGRES_USER"] = args.db_user
            overrides["POSTGRES_PASSWORD"] = args.db_password
        env_text = apply_env_overrides(env_text, overrides)
        env_path.write_text(env_text, encoding="utf-8")
        print(f"Created .env at {env_path}")

    compose_cmd = ["docker", "compose", "up", "-d", "--build"]
    if args.use_postgres:
        compose_cmd.insert(2, "--profile")
        compose_cmd.insert(3, "postgres")
    run(compose_cmd, cwd=target_dir)
    print("Docker deployment started.")


if __name__ == "__main__":
    main()
