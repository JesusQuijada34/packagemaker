# -*- coding: utf-8 -*-
"""Traducciones curadas de PushBox (Q-012).

El aviso de progreso de las tareas largas puede ser el diálogo iOS o la
notificación flotante PushBox. Estas claves viven aparte porque pertenecen a una
sola preferencia; el generador las trata igual que ``CURATED``.
"""

from __future__ import annotations

from typing import Dict

PUSHBOX_CURATED: Dict[str, Dict[str, str]] = {}

PUSHBOX_CURATED["fr"] = {
    "config.pushbox": "Style des avis",
    "config.pushbox_ios": "Boîte de dialogue iOS",
    "config.pushbox_native": "PushBox",
    "config.pushbox_hint": "PushBox affiche les avis dans une notification flottante ; la boîte de dialogue iOS les affiche dans une fenêtre modale.",
}

PUSHBOX_CURATED["de"] = {
    "config.pushbox": "Hinweisstil",
    "config.pushbox_ios": "iOS-Dialog",
    "config.pushbox_native": "PushBox",
    "config.pushbox_hint": "PushBox zeigt Hinweise in einer schwebenden Benachrichtigung; der iOS-Dialog zeigt sie in einem modalen Fenster.",
}

PUSHBOX_CURATED["it"] = {
    "config.pushbox": "Stile avvisi",
    "config.pushbox_ios": "Finestra iOS",
    "config.pushbox_native": "PushBox",
    "config.pushbox_hint": "PushBox mostra gli avvisi in una notifica flottante; la finestra iOS li mostra in una finestra modale.",
}

PUSHBOX_CURATED["pt"] = {
    "config.pushbox": "Estilo dos avisos",
    "config.pushbox_ios": "Diálogo iOS",
    "config.pushbox_native": "PushBox",
    "config.pushbox_hint": "O PushBox mostra os avisos numa notificação flutuante; o diálogo iOS mostra-os numa janela modal.",
}

PUSHBOX_CURATED["nl"] = {
    "config.pushbox": "Meldingsstijl",
    "config.pushbox_ios": "iOS-dialoog",
    "config.pushbox_native": "PushBox",
    "config.pushbox_hint": "PushBox toont meldingen in een zwevende notificatie; de iOS-dialoog toont ze in een modaal venster.",
}

PUSHBOX_CURATED["pl"] = {
    "config.pushbox": "Styl powiadomień",
    "config.pushbox_ios": "Okno iOS",
    "config.pushbox_native": "PushBox",
    "config.pushbox_hint": "PushBox pokazuje powiadomienia w pływającym oknie; okno iOS wyświetla je jako okno modalne.",
}

PUSHBOX_CURATED["tr"] = {
    "config.pushbox": "Bildirim stili",
    "config.pushbox_ios": "iOS iletişim kutusu",
    "config.pushbox_native": "PushBox",
    "config.pushbox_hint": "PushBox bildirimleri yüzen bir bildirimde gösterir; iOS iletişim kutusu bunları modal pencerede gösterir.",
}

PUSHBOX_CURATED["ru"] = {
    "config.pushbox": "Стиль уведомлений",
    "config.pushbox_ios": "Диалог iOS",
    "config.pushbox_native": "PushBox",
    "config.pushbox_hint": "PushBox показывает уведомления во всплывающем окне; диалог iOS показывает их в модальном окне.",
}

PUSHBOX_CURATED["ja"] = {
    "config.pushbox": "通知スタイル",
    "config.pushbox_ios": "iOSダイアログ",
    "config.pushbox_native": "PushBox",
    "config.pushbox_hint": "PushBox は通知をフローティング表示し、iOS ダイアログはモーダルウィンドウで表示します。",
}

PUSHBOX_CURATED["ko"] = {
    "config.pushbox": "알림 스타일",
    "config.pushbox_ios": "iOS 대화 상자",
    "config.pushbox_native": "PushBox",
    "config.pushbox_hint": "PushBox는 알림을 떠 있는 창으로 표시하고, iOS 대화 상자는 모달 창으로 표시합니다.",
}

PUSHBOX_CURATED["zh"] = {
    "config.pushbox": "通知样式",
    "config.pushbox_ios": "iOS 对话框",
    "config.pushbox_native": "PushBox",
    "config.pushbox_hint": "PushBox 以浮动通知显示消息；iOS 对话框以模态窗口显示。",
}

PUSHBOX_CURATED["ar"] = {
    "config.pushbox": "نمط الإشعارات",
    "config.pushbox_ios": "مربع حوار iOS",
    "config.pushbox_native": "PushBox",
    "config.pushbox_hint": "يعرض PushBox الإشعارات في نافذة عائمة، بينما يعرضها مربع حوار iOS في نافذة منبثقة.",
}

# Controles de la tarjeta PushBox (issue #59): expandir o contraer el mensaje.
_NOTIFICATION_CONTROLS = {
    "fr": ("Développer", "Réduire"),
    "de": ("Erweitern", "Einklappen"),
    "it": ("Espandi", "Riduci"),
    "pt": ("Expandir", "Recolher"),
    "nl": ("Uitvouwen", "Invouwen"),
    "pl": ("Rozwiń", "Zwiń"),
    "tr": ("Genişlet", "Daralt"),
    "ru": ("Развернуть", "Свернуть"),
    "ja": ("展開", "折りたたむ"),
    "ko": ("펼치기", "접기"),
    "zh": ("展开", "收起"),
    "ar": ("توسيع", "طي"),
}

for _code, (_expand, _collapse) in _NOTIFICATION_CONTROLS.items():
    PUSHBOX_CURATED.setdefault(_code, {}).update({
        "notifications.expand": _expand,
        "notifications.collapse": _collapse,
    })
