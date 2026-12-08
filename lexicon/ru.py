LEXICON_RU: dict[str, str] = {
    # Команды в личке
    "start_message": (
        "Привет! Я скачиваю короткие видео с YouTube и отправляю их прямо в чат как видео.\n\n"
        "<b>Как пользоваться в любом чате:</b>\n"
        "Напиши <code>@{bot_username} ссылка_на_youtube</code>, подожди секунду и нажми на появившуюся карточку.\n\n"
        "Также можешь просто прислать ссылку сюда в личку."
    ),
    "help_message": (
        "Поддерживаются ссылки <code>youtube.com/shorts/...</code>, "
        "<code>youtu.be/...</code> и <code>youtube.com/watch?v=...</code>.\n"
        "Максимальная длительность ролика — <b>{max_duration} сек.</b>, "
        "размер — до <b>{max_size} МБ</b>."
    ),
    "btn_try_inline": "Попробовать в чате",
    # Инлайн-подсказки
    "inline_empty_title": "Вставьте ссылку на короткое видео YouTube",
    "inline_empty_description": "Пример: @{bot_username} https://youtube.com/shorts/...",
    "inline_empty_message": (
        "Чтобы отправить видео, введите <code>@{bot_username}</code> и вставьте ссылку на YouTube."
    ),
    "inline_invalid_title": "Некорректная ссылка",
    "inline_invalid_description": "Поддерживаются только ссылки YouTube / YouTube Shorts",
    "inline_invalid_message": "Пожалуйста, укажите корректную ссылку на YouTube.",
    "inline_download_title": "Скачать и отправить видео",
    "inline_download_description": "Нажмите, чтобы загрузить ролик прямо в этот чат",
    "inline_cached_title": "Отправить видео (из кэша)",
    "inline_cached_description": "Мгновенная отправка без ожидания",
    # Состояния загрузки
    "loading_caption": "⏳ Скачиваю видео с YouTube...",
    "btn_loading": "⏳ Загрузка...",
    "still_downloading": "Видео ещё скачивается, подождите пару секунд.",
    "video_caption": "{title}",
    "dm_downloading": "⏳ Скачиваю видео...",
    # Ошибки
    "error_too_long": (
        "❌ Видео слишком длинное ({duration} сек.). "
        "Максимальная длительность — {max_duration} сек."
    ),
    "error_too_large": (
        "❌ Видео весит больше {max_size} МБ и не помещается в лимит Telegram."
    ),
    "error_download_failed": (
        "❌ Не удалось скачать видео. Проверьте ссылку, доступность ролика или настройки прокси."
    ),
    "error_inline_feedback_missing": (
        "❌ Не удалось обновить сообщение. Убедитесь, что в @BotFather включён Inline Feedback (100%)."
    ),
}
