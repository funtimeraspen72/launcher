import hashlib
import json
import os
import subprocess
from pathlib import Path

import minecraft_launcher_lib
import requests

# ================== НАСТРОЙКИ ==================

GITHUB_REPO = "твой_ник/название_репозитория"  # например: "ivan/mc-1122-mods"
MINECRAFT_VERSION = "1.12.2"
FORGE_VERSION = "14.23.5.2859"  # фиксируем версию Forge

# Папка .minecraft внутри папки лаунчера
MINECRAFT_DIR = str(Path(__file__).parent / ".minecraft")

# ===============================================


def get_mods_dir() -> Path:
    """Возвращает путь к папке mods."""
    return Path(MINECRAFT_DIR) / "mods"


def ensure_minecraft_dir():
    """Создаёт .minecraft и mods, если их нет."""
    Path(MINECRAFT_DIR).mkdir(parents=True, exist_ok=True)
    get_mods_dir().mkdir(parents=True, exist_ok=True)


def install_forge_if_needed(status_callback=None):
    """
    Устанавливает Forge 1.12.2, если он ещё не установлен.
    Возвращает id версии, которую потом нужно передать в запуск.
    """
    ensure_minecraft_dir()

    version_id = f"{MINECRAFT_VERSION}-forge-{FORGE_VERSION}"

    installed_versions = minecraft_launcher_lib.utils.get_installed_versions(
        MINECRAFT_DIR
    )
    installed_ids = [v["id"] for v in installed_versions]

    if version_id in installed_ids:
        return version_id

    # Сначала ставим ванильную 1.12.2
    if status_callback:
        status_callback("Установка Minecraft 1.12.2...")
    minecraft_launcher_lib.install.install_minecraft_version(
        MINECRAFT_VERSION, MINECRAFT_DIR
    )

    # Потом Forge
    if status_callback:
        status_callback("Установка Forge...")
    callback = {}
    if status_callback:
        callback["setStatus"] = status_callback

    minecraft_launcher_lib.forge.install_forge_version(
        FORGE_VERSION, MINECRAFT_DIR, callback=callback or None
    )
    return version_id


def get_latest_release_assets() -> list[dict]:
    """
    Возвращает список ассетов (файлов) последнего релиза на GitHub.
    Каждый элемент: {"name": ..., "browser_download_url": ...}
    """
    url = f"https://api.github.com/repos/{GITHUB_REPO}/releases/latest"
    response = requests.get(url, timeout=30)
    response.raise_for_status()
    data = response.json()
    return data.get("assets", [])


def sha256_of_file(path: Path) -> str:
    """Считает SHA-256 файла."""
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(8192), b""):
            h.update(chunk)
    return h.hexdigest()


def sync_mods(status_callback=None, progress_callback=None) -> int:
    """
    Синхронизирует моды с последним релизом GitHub.
    Скачивает только те файлы, которых нет локально или хеш которых не совпадает.
    Возвращает количество скачанных файлов.
    """
    ensure_minecraft_dir()
    mods_dir = get_mods_dir()

    assets = get_latest_release_assets()
    if not assets:
        if status_callback:
            status_callback("В релизе нет файлов — синхронизация не требуется.")
        return 0

    downloaded = 0
    total = len(assets)

    for index, asset in enumerate(assets, start=1):
        name = asset["name"]
        url = asset["browser_download_url"]
        local_path = mods_dir / name

        if status_callback:
            status_callback(f"Проверка мода {index}/{total}: {name}")

        need_download = False

        if not local_path.exists():
            need_download = True
        else:
            # Если файл есть, проверяем хеш
            local_hash = sha256_of_file(local_path)
            remote_hash = asset.get("sha256") or get_remote_sha256(asset, url)
            if remote_hash and local_hash != remote_hash:
                need_download = True

        if need_download:
            if status_callback:
                status_callback(f"Скачивание {name}...")
            download_file(url, local_path)
            downloaded += 1

        if progress_callback:
            progress_callback(index, total)

    if status_callback:
        status_callback(
            f"Готово. Скачано новых модов: {downloaded}."
            if downloaded
            else "Все моды уже актуальны."
        )
    return downloaded


def get_remote_sha256(asset: dict, url: str) -> str | None:
    """
    Пытается получить SHA-256 от GitHub.
    GitHub не всегда отдаёт sha256 в API для релизов,
    поэтому при отсутствии просто возвращаем None — тогда файл не перекачивается.
    """
    # В API GitHub у ассетов релиза обычно нет поля sha256.
    # Если ты хочешь строгую проверку, можно хранить manifest.json отдельным ассетом.
    return asset.get("sha256")


def download_file(url: str, destination: Path):
    """Скачивает файл по URL в указанный путь."""
    destination.parent.mkdir(parents=True, exist_ok=True)
    with requests.get(url, stream=True, timeout=60) as r:
        r.raise_for_status()
        with open(destination, "wb") as f:
            for chunk in r.iter_content(chunk_size=8192):
                if chunk:
                    f.write(chunk)


def launch_game(version_id: str, username: str = "Player"):
    """
    Запускает Minecraft с оффлайн-аккаунтом.
    Для друзей можно передавать любой ник.
    """
    options = minecraft_launcher_lib.utils.generate_test_options()
    options["username"] = username
    options["launcherName"] = "MyFriendsLauncher"
    options["launcherVersion"] = "1.0"

    command = minecraft_launcher_lib.command.get_minecraft_command(
        version_id, MINECRAFT_DIR, options
    )
    subprocess.run(command, cwd=MINECRAFT_DIR)