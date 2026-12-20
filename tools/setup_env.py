"""Proje kökünde .env dosyasını güçlü bir veritabanı parolasıyla oluşturur.

    python3 tools/setup_env.py

Parola ekrana yazılmaz. Dolu bir .env dosyasının üzerine yazılmaz.
"""
import os
import secrets
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PLACEHOLDER = "degistirin"


def main() -> int:
    env, example = ROOT / ".env", ROOT / ".env.example"
    source = env if env.exists() else example
    text = source.read_text(encoding="utf-8")
    lines = text.splitlines()
    targets = ("POSTGRES_PASSWORD=", "DATABASE_URL=", "TEST_DATABASE_URL=")
    pending = [line for line in lines if line.startswith(targets) and PLACEHOLDER in line]
    if env.exists() and not pending:
        print(".env zaten doldurulmuş; değiştirilmedi.")
        return 0
    if len(pending) != len(targets):
        print(f"{source.name} içinde üç yer tutucunun tamamı yok; elle kontrol edin.")
        return 1

    password = secrets.token_hex(24)  # yalnız 0-9 ve a-f: URL içinde sorun çıkarmaz
    lines = [line.replace(PLACEHOLDER, password) if line.startswith(targets) else line
             for line in lines]
    env.write_text("\n".join(lines) + "\n", encoding="utf-8")
    os.chmod(env, 0o600)
    print(".env hazır: üç değer aynı parolayla dolduruldu.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
