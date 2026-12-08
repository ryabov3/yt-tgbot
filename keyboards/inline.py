from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup


def get_loading_keyboard(lexicon: dict[str, str]) -> InlineKeyboardMarkup:
    """Обязательная inline-кнопка для заглушки, чтобы Telegram прислал inline_message_id."""
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text=lexicon["btn_loading"],
                    callback_data="noop",
                )
            ]
        ]
    )


def get_start_keyboard(lexicon: dict[str, str]) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text=lexicon["btn_try_inline"],
                    switch_inline_query="",
                )
            ]
        ]
    )
