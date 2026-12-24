## Instally-specific rules

- UI-agnostic: engines не импортируют frontend/ и не используют tkinter.
- Новые движки: обязательны on_log/on_progress, RC_TIMEOUT/RC_CANCELLED,
  install_path, failed_packages, already_installed, timed_out.
- PyQt6: не обновлять UI из фоновых потоков; только сигналы через UiAdapter.
- Стили: цвета/отступы только из frontend/styles.py / theme.py.
- Каталог: при добавлении программы заполнять choco/apt/dnf/snap/winget
  и snap_classic; фильтровать по ОС в catalog_loader.
- Тесты: мокать subprocess; проверять fallback-цепочки и отмену.
- Не менять catalog/без обновления catalog_loader и UI-фильтра.
