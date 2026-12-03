# Краткая сводка — Instally

**Что работает:** Windows (Choco+Winget) и Ubuntu (Apt+Snap) — установка, fallback-цепочки, отмена, прогресс, ZIP-скачивание, каталог ~50 программ, сервисное меню с тестами, UAC на Windows.

**Что работает частично:**

- **Поиск пути установки** — только Choco на Windows (`Deployed to 'C:\...'`). На Ubuntu/Fedora и для Winget — не работает (регулярка ждёт `C:\`).
- **Тесты пакетов** — Windows + Ubuntu; на Fedora проверяются apt-имена → всё ❌.
- **Кэш** — только `clear_choco_cache`; для apt/dnf функций нет (`ImportError`).
- **Права** — Windows UAC ✅; Linux при не-root молча закрывается.

**Что отсутствует:**

- Fallback для DNF (Fedora/RedOS) — нет.
- macOS — движка нет (`unknown`).
- Верификация ZIP (hash/signature) — нет.
- Различение «таймаут» и «отмена» — нет (оба `RC_CANCELLED`).
- `--add-data icon.ico` в сборке — нет.

**Топ-5 багов:**

1. `clear_apt_cache`/`clear_dnf_cache` не существуют — `ImportError`.
2. На Fedora тесты проверяют apt-имена — бесполезны.
3. `path_regex` только `[A-Z]:\\` — Linux не матчится.
4. В ветке `engine=="snap"` используется apt-имя как snap-имя.
5. Linux не-root → молчаливый `sys.exit(1)`.

**Приоритеты:** P0 — баги 1, 2, 5; P1 — путь на Linux, snap-имя, Dnf→Snap; P2 — таймаут, `--add-data`, pkexec; P3 — верификация ZIP.
