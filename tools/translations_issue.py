# -*- coding: utf-8 -*-
"""Traducciones curadas del texto de los issues de reporte (R-5b8d1c74).

El cuerpo del issue que abre la aplicación se construía con encabezados
literales en español («## Descripción», «## Entorno», «Archivos adjuntos» y la
nota final), así que con la interfaz en otro idioma el issue mezclaba dos
idiomas. Viven aquí por la misma razón que ``translations_help``: son textos de
un solo flujo y ``tools/translations_curated.py`` ya es enorme. El generador
importa ``ISSUE_CURATED`` y lo trata igual que ``CURATED``.
"""

from __future__ import annotations

from typing import Dict

ISSUE_CURATED: Dict[str, Dict[str, str]] = {}

ISSUE_CURATED["fr"] = {
    "issue.description": "Description du problème",
    "issue.trace": "Trace d'erreur",
    "issue.environment": "Environnement",
    "issue.attachments": "Fichiers joints",
    "issue.occurred_again": "Le problème s'est reproduit.",
    "issue.untitled": "Rapport sans titre",
    "issue.footer": "Rapport envoyé depuis l'application avec le compte GitHub de l'utilisateur.",
    "env.unknown": "inconnue",
}

ISSUE_CURATED["de"] = {
    "issue.description": "Beschreibung",
    "issue.trace": "Fehlerverlauf",
    "issue.environment": "Umgebung",
    "issue.attachments": "Angehängte Dateien",
    "issue.occurred_again": "Es ist erneut aufgetreten.",
    "issue.untitled": "Bericht ohne Titel",
    "issue.footer": "Bericht aus der Anwendung mit dem GitHub-Konto des Benutzers gesendet.",
    "env.unknown": "unbekannt",
}

ISSUE_CURATED["it"] = {
    "issue.description": "Descrizione",
    "issue.trace": "Traccia",
    "issue.environment": "Ambiente",
    "issue.attachments": "File allegati",
    "issue.occurred_again": "Si è verificato di nuovo.",
    "issue.untitled": "Segnalazione senza titolo",
    "issue.footer": "Segnalazione inviata dall'applicazione con l'account GitHub dell'utente.",
    "env.unknown": "sconosciuta",
}

ISSUE_CURATED["pt"] = {
    "issue.description": "Descrição",
    "issue.trace": "Rastreamento",
    "issue.environment": "Ambiente",
    "issue.attachments": "Arquivos anexados",
    "issue.occurred_again": "Ocorreu novamente.",
    "issue.untitled": "Relatório sem título",
    "issue.footer": "Relatório enviado a partir da aplicação com a conta GitHub do utilizador.",
    "env.unknown": "desconhecida",
}

ISSUE_CURATED["nl"] = {
    "issue.description": "Beschrijving",
    "issue.trace": "Fouttracering",
    "issue.environment": "Omgeving",
    "issue.attachments": "Bijgevoegde bestanden",
    "issue.occurred_again": "Het is opnieuw gebeurd.",
    "issue.untitled": "Rapport zonder titel",
    "issue.footer": "Rapport verzonden vanuit de toepassing met het GitHub-account van de gebruiker.",
    "env.unknown": "onbekend",
}

ISSUE_CURATED["pl"] = {
    "issue.description": "Opis",
    "issue.trace": "Ślad stosu",
    "issue.environment": "Środowisko",
    "issue.attachments": "Załączone pliki",
    "issue.occurred_again": "Wystąpiło ponownie.",
    "issue.untitled": "Raport bez tytułu",
    "issue.footer": "Raport wysłany z aplikacji przy użyciu konta GitHub użytkownika.",
    "env.unknown": "nieznana",
}

ISSUE_CURATED["tr"] = {
    "issue.description": "Açıklama",
    "issue.trace": "Hata izi",
    "issue.environment": "Ortam",
    "issue.attachments": "Ekli dosyalar",
    "issue.occurred_again": "Tekrar oluştu.",
    "issue.untitled": "Başlıksız rapor",
    "issue.footer": "Rapor, kullanıcının GitHub hesabıyla uygulamadan gönderildi.",
    "env.unknown": "bilinmiyor",
}

ISSUE_CURATED["ru"] = {
    "issue.description": "Описание",
    "issue.trace": "Трассировка",
    "issue.environment": "Окружение",
    "issue.attachments": "Прикреплённые файлы",
    "issue.occurred_again": "Проблема повторилась.",
    "issue.untitled": "Отчёт без названия",
    "issue.footer": "Отчёт отправлен из приложения с учётной записью GitHub пользователя.",
    "env.unknown": "неизвестно",
}

ISSUE_CURATED["ja"] = {
    "issue.description": "説明",
    "issue.trace": "スタックトレース",
    "issue.environment": "環境",
    "issue.attachments": "添付ファイル",
    "issue.occurred_again": "再び発生しました。",
    "issue.untitled": "無題のレポート",
    "issue.footer": "ユーザーの GitHub アカウントでアプリから送信されたレポートです。",
    "env.unknown": "不明",
}

ISSUE_CURATED["ko"] = {
    "issue.description": "설명",
    "issue.trace": "스택 추적",
    "issue.environment": "환경",
    "issue.attachments": "첨부 파일",
    "issue.occurred_again": "다시 발생했습니다.",
    "issue.untitled": "제목 없는 보고서",
    "issue.footer": "사용자의 GitHub 계정으로 앱에서 보낸 보고서입니다.",
    "env.unknown": "알 수 없음",
}

ISSUE_CURATED["zh"] = {
    "issue.description": "描述",
    "issue.trace": "堆栈跟踪",
    "issue.environment": "环境",
    "issue.attachments": "附件",
    "issue.occurred_again": "问题再次发生。",
    "issue.untitled": "无标题报告",
    "issue.footer": "此报告通过用户的 GitHub 账户从应用发送。",
    "env.unknown": "未知",
}

ISSUE_CURATED["ar"] = {
    "issue.description": "الوصف",
    "issue.trace": "تتبّع الخطأ",
    "issue.environment": "البيئة",
    "issue.attachments": "الملفات المرفقة",
    "issue.occurred_again": "تكرّرت المشكلة.",
    "issue.untitled": "تقرير بلا عنوان",
    "issue.footer": "أُرسل التقرير من التطبيق باستخدام حساب GitHub الخاص بالمستخدم.",
    "env.unknown": "غير معروف",
}
