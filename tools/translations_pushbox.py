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
    "config.pushbox": "Avis de progression",
    "config.pushbox_ios": "Boîte de dialogue iOS",
    "config.pushbox_native": "PushBox",
    "config.pushbox_hint": "PushBox affiche la progression dans une notification flottante sans bloquer la fenêtre ; la boîte de dialogue iOS l'assombrit jusqu'à la fin.",
}

PUSHBOX_CURATED["de"] = {
    "config.pushbox": "Fortschrittshinweise",
    "config.pushbox_ios": "iOS-Dialog",
    "config.pushbox_native": "PushBox",
    "config.pushbox_hint": "PushBox zeigt den Fortschritt in einer schwebenden Benachrichtigung, ohne das Fenster zu blockieren; der iOS-Dialog verdunkelt es bis zum Ende.",
}

PUSHBOX_CURATED["it"] = {
    "config.pushbox": "Avvisi di avanzamento",
    "config.pushbox_ios": "Finestra iOS",
    "config.pushbox_native": "PushBox",
    "config.pushbox_hint": "PushBox mostra l'avanzamento in una notifica flottante senza bloccare la finestra; la finestra iOS la oscura fino alla fine.",
}

PUSHBOX_CURATED["pt"] = {
    "config.pushbox": "Avisos de progresso",
    "config.pushbox_ios": "Diálogo iOS",
    "config.pushbox_native": "PushBox",
    "config.pushbox_hint": "O PushBox mostra o progresso numa notificação flutuante sem bloquear a janela; o diálogo iOS escurece-a até terminar.",
}

PUSHBOX_CURATED["nl"] = {
    "config.pushbox": "Voortgangsmeldingen",
    "config.pushbox_ios": "iOS-dialoog",
    "config.pushbox_native": "PushBox",
    "config.pushbox_hint": "PushBox toont de voortgang in een zwevende melding zonder het venster te blokkeren; de iOS-dialoog dimt het tot het einde.",
}

PUSHBOX_CURATED["pl"] = {
    "config.pushbox": "Powiadomienia o postępie",
    "config.pushbox_ios": "Okno iOS",
    "config.pushbox_native": "PushBox",
    "config.pushbox_hint": "PushBox pokazuje postęp w pływającym powiadomieniu bez blokowania okna; okno iOS przyciemnia je do końca.",
}

PUSHBOX_CURATED["tr"] = {
    "config.pushbox": "İlerleme bildirimleri",
    "config.pushbox_ios": "iOS iletişim kutusu",
    "config.pushbox_native": "PushBox",
    "config.pushbox_hint": "PushBox ilerlemeyi yüzen bir bildirimde gösterir ve pencereyi engellemez; iOS iletişim kutusu işlem bitene kadar pencereyi karartır.",
}

PUSHBOX_CURATED["ru"] = {
    "config.pushbox": "Уведомления о ходе работы",
    "config.pushbox_ios": "Диалог iOS",
    "config.pushbox_native": "PushBox",
    "config.pushbox_hint": "PushBox показывает ход работы во всплывающем уведомлении и не блокирует окно; диалог iOS затемняет его до завершения.",
}

PUSHBOX_CURATED["ja"] = {
    "config.pushbox": "進行状況の通知",
    "config.pushbox_ios": "iOSダイアログ",
    "config.pushbox_native": "PushBox",
    "config.pushbox_hint": "PushBox は進行状況をフローティング通知に表示し、ウィンドウをブロックしません。iOS ダイアログは完了までウィンドウを暗くします。",
}

PUSHBOX_CURATED["ko"] = {
    "config.pushbox": "진행 상황 알림",
    "config.pushbox_ios": "iOS 대화 상자",
    "config.pushbox_native": "PushBox",
    "config.pushbox_hint": "PushBox는 진행 상황을 떠 있는 알림으로 표시하며 창을 차단하지 않습니다. iOS 대화 상자는 완료될 때까지 창을 어둡게 합니다.",
}

PUSHBOX_CURATED["zh"] = {
    "config.pushbox": "进度通知",
    "config.pushbox_ios": "iOS 对话框",
    "config.pushbox_native": "PushBox",
    "config.pushbox_hint": "PushBox 在浮动通知中显示进度，不会阻塞窗口；iOS 对话框会在完成前使窗口变暗。",
}

PUSHBOX_CURATED["ar"] = {
    "config.pushbox": "إشعارات التقدم",
    "config.pushbox_ios": "مربع حوار iOS",
    "config.pushbox_native": "PushBox",
    "config.pushbox_hint": "يعرض PushBox التقدم في إشعار عائم دون حجب النافذة، بينما يعتم مربع حوار iOS النافذة حتى الانتهاء.",
}
