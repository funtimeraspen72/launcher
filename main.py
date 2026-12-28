import threading

import customtkinter as ctk

import core

ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")


class LauncherApp(ctk.CTk):
    def __init__(self):
        super().__init__()

        self.title("Minecraft 1.12.2 — Launcher")
        self.geometry("520x420")
        self.minsize(480, 380)

        self.version_id = None
        self.is_busy = False

        # Заголовок
        title = ctk.CTkLabel(
            self,
            text="Minecraft 1.12.2 · Forge",
            font=ctk.CTkFont(size=22, weight="bold"),
        )
        title.pack(pady=(20, 10))

        # Поле ника
        nickname_frame = ctk.CTkFrame(self, fg_color="transparent")
        nickname_frame.pack(pady=8, padx=40, fill="x")

        ctk.CTkLabel(nickname_frame, text="Ник:").pack(side="left", padx=(0, 8))
        self.nickname_entry = ctk.CTkEntry(nickname_frame, width=180)
        self.nickname_entry.insert(0, "Player")
        self.nickname_entry.pack(side="left")

        # Статус
        self.status_label = ctk.CTkLabel(
            self, text="Готов к запуску", font=ctk.CTkFont(size=13)
        )
        self.status_label.pack(pady=(16, 4))

        # Прогресс-бар
        self.progress = ctk.CTkProgressBar(self, width=380)
        self.progress.pack(pady=4, padx=40)
        self.progress.set(0)

        # Кнопка «Играть»
        self.play_button = ctk.CTkButton(
            self,
            text="ИГРАТЬ",
            font=ctk.CTkFont(size=18, weight="bold"),
            height=50,
            corner_radius=10,
            command=self.on_play,
        )
        self.play_button.pack(pady=(20, 8), padx=40, fill="x")

        # Лог (короткий)
        self.log_box = ctk.CTkTextbox(self, height=80, width=440)
        self.log_box.pack(pady=(4, 16), padx=40, fill="both", expand=True)
        self.log_box.configure(state="disabled")

    def log(self, message: str):
        """Добавляет строку в лог и обновляет статус."""
        self.status_label.configure(text=message)
        self.log_box.configure(state="normal")
        self.log_box.insert("end", message + "\n")
        self.log_box.see("end")
        self.log_box.configure(state="disabled")
        self.update_idletasks()

    def set_progress(self, current: int, total: int):
        """Обновляет прогресс-бар синхронизации модов."""
        if total > 0:
            self.progress.set(current / total)

    def on_play(self):
        if self.is_busy:
            return
        self.is_busy = True
        self.play_button.configure(state="disabled", text="Подготовка...")

        thread = threading.Thread(target=self.prepare_and_launch, daemon=True)
        thread.start()

    def prepare_and_launch(self):
        try:
            # 1. Forge
            self.log("Проверка Forge...")
            self.version_id = core.install_forge_if_needed(
                status_callback=lambda s: self.log(s)
            )

            # 2. Синхронизация модов
            self.log("Синхронизация модов с GitHub...")
            core.sync_mods(
                status_callback=lambda s: self.log(s),
                progress_callback=self.set_progress,
            )
            self.progress.set(1)

            # 3. Запуск
            username = self.nickname_entry.get().strip() or "Player"
            self.log(f"Запуск Minecraft (ник: {username})...")
            core.launch_game(self.version_id, username=username)

            self.log("Игра запущена. Окно лаунчера можно закрыть.")
        except Exception as e:
            self.log(f"Ошибка: {e}")
        finally:
            self.is_busy = False
            self.play_button.configure(state="normal", text="ИГРАТЬ")


if __name__ == "__main__":
    app = LauncherApp()
    app.mainloop()