# -*- coding: utf-8 -*-
"""Traducciones curadas de las tarjetas nuevas de Configuración (issue #60).

Cubren los grupos de la página raíz, la tarjeta «Actualizaciones» y la tarjeta
«Carpetas y datos». Van en un módulo aparte para no engordar
``translations_curated.py``; el generador los mezcla igual que ``CURATED``.
"""

from __future__ import annotations

from typing import Dict

SETTINGS_CURATED: Dict[str, Dict[str, str]] = {}

SETTINGS_CURATED["fr"] = {
    "config.group_general": "Général",
    "config.group_interface": "Affichage",
    "config.group_updates": "Mises à jour et réseau",
    "config.group_advanced": "Avancé",
    "config.section_updates": "Mises à jour",
    "config.section_updates_hint": "Correctifs, nouveaux commits et fréquence de vérification",
    "config.section_paths": "Dossiers et données",
    "config.section_paths_hint": "Ouvre les dossiers de projets, de données et d'extensions",
    "config.paths_data": "Fichier de configuration",
    "config.paths_addons": "Dossier des extensions",
    "config.open_projects_dir": "Ouvrir les projets",
    "config.open_data_dir": "Ouvrir les données",
    "config.open_addons_dir": "Ouvrir les extensions",
    "config.addons_docs": "Voir la documentation",
    "config.patch_check_on_startup": "Vérifier au démarrage",
}

SETTINGS_CURATED["de"] = {
    "config.group_general": "Allgemein",
    "config.group_interface": "Darstellung",
    "config.group_updates": "Updates und Netzwerk",
    "config.group_advanced": "Erweitert",
    "config.section_updates": "Aktualisierungen",
    "config.section_updates_hint": "Patches, neue Commits und Prüfintervall",
    "config.section_paths": "Ordner und Daten",
    "config.section_paths_hint": "Öffnet die Projekt-, Daten- und Erweiterungsordner",
    "config.paths_data": "Konfigurationsdatei",
    "config.paths_addons": "Erweiterungsordner",
    "config.open_projects_dir": "Projekte öffnen",
    "config.open_data_dir": "Daten öffnen",
    "config.open_addons_dir": "Erweiterungen öffnen",
    "config.addons_docs": "Dokumentation ansehen",
    "config.patch_check_on_startup": "Beim Start prüfen",
}

SETTINGS_CURATED["it"] = {
    "config.group_general": "Generale",
    "config.group_interface": "Aspetto",
    "config.group_updates": "Aggiornamenti e rete",
    "config.group_advanced": "Avanzate",
    "config.section_updates": "Aggiornamenti",
    "config.section_updates_hint": "Patch, nuovi commit e frequenza dei controlli",
    "config.section_paths": "Cartelle e dati",
    "config.section_paths_hint": "Apre le cartelle di progetti, dati ed estensioni",
    "config.paths_data": "File di configurazione",
    "config.paths_addons": "Cartella delle estensioni",
    "config.open_projects_dir": "Apri progetti",
    "config.open_data_dir": "Apri dati",
    "config.open_addons_dir": "Apri estensioni",
    "config.addons_docs": "Vedi la documentazione",
    "config.patch_check_on_startup": "Controlla all'avvio",
}

SETTINGS_CURATED["pt"] = {
    "config.group_general": "Geral",
    "config.group_interface": "Aparência",
    "config.group_updates": "Atualizações e rede",
    "config.group_advanced": "Avançado",
    "config.section_updates": "Atualizações",
    "config.section_updates_hint": "Correções, novos commits e frequência de verificação",
    "config.section_paths": "Pastas e dados",
    "config.section_paths_hint": "Abre as pastas de projetos, dados e extensões",
    "config.paths_data": "Arquivo de configuração",
    "config.paths_addons": "Pasta de extensões",
    "config.open_projects_dir": "Abrir projetos",
    "config.open_data_dir": "Abrir dados",
    "config.open_addons_dir": "Abrir extensões",
    "config.addons_docs": "Ver documentação",
    "config.patch_check_on_startup": "Verificar ao iniciar",
}

SETTINGS_CURATED["nl"] = {
    "config.group_general": "Algemeen",
    "config.group_interface": "Weergave",
    "config.group_updates": "Updates en netwerk",
    "config.group_advanced": "Geavanceerd",
    "config.section_updates": "Bijwerken",
    "config.section_updates_hint": "Patches, nieuwe commits en controlefrequentie",
    "config.section_paths": "Mappen en gegevens",
    "config.section_paths_hint": "Opent de mappen voor projecten, gegevens en extensies",
    "config.paths_data": "Configuratiebestand",
    "config.paths_addons": "Extensiemap",
    "config.open_projects_dir": "Projecten openen",
    "config.open_data_dir": "Gegevens openen",
    "config.open_addons_dir": "Extensies openen",
    "config.addons_docs": "Documentatie bekijken",
    "config.patch_check_on_startup": "Controleren bij opstarten",
}

SETTINGS_CURATED["pl"] = {
    "config.group_general": "Ogólne",
    "config.group_interface": "Wygląd",
    "config.group_updates": "Aktualizacje i sieć",
    "config.group_advanced": "Zaawansowane",
    "config.section_updates": "Aktualizacje",
    "config.section_updates_hint": "Poprawki, nowe commity i częstotliwość sprawdzania",
    "config.section_paths": "Foldery i dane",
    "config.section_paths_hint": "Otwiera foldery projektów, danych i rozszerzeń",
    "config.paths_data": "Plik konfiguracji",
    "config.paths_addons": "Folder rozszerzeń",
    "config.open_projects_dir": "Otwórz projekty",
    "config.open_data_dir": "Otwórz dane",
    "config.open_addons_dir": "Otwórz rozszerzenia",
    "config.addons_docs": "Zobacz dokumentację",
    "config.patch_check_on_startup": "Sprawdzaj przy uruchomieniu",
}

SETTINGS_CURATED["tr"] = {
    "config.group_general": "Genel",
    "config.group_interface": "Görünüm",
    "config.group_updates": "Güncellemeler ve ağ",
    "config.group_advanced": "Gelişmiş",
    "config.section_updates": "Güncellemeler",
    "config.section_updates_hint": "Yamalar, yeni commit'ler ve denetim sıklığı",
    "config.section_paths": "Klasörler ve veriler",
    "config.section_paths_hint": "Projeler, veriler ve uzantılar klasörlerini açar",
    "config.paths_data": "Yapılandırma dosyası",
    "config.paths_addons": "Uzantı klasörü",
    "config.open_projects_dir": "Projeleri aç",
    "config.open_data_dir": "Verileri aç",
    "config.open_addons_dir": "Uzantıları aç",
    "config.addons_docs": "Belgeleri görüntüle",
    "config.patch_check_on_startup": "Başlangıçta denetle",
}

SETTINGS_CURATED["ru"] = {
    "config.group_general": "Общие",
    "config.group_interface": "Оформление",
    "config.group_updates": "Обновления и сеть",
    "config.group_advanced": "Дополнительно",
    "config.section_updates": "Обновления",
    "config.section_updates_hint": "Патчи, новые коммиты и частота проверки",
    "config.section_paths": "Папки и данные",
    "config.section_paths_hint": "Открывает папки проектов, данных и расширений",
    "config.paths_data": "Файл конфигурации",
    "config.paths_addons": "Папка расширений",
    "config.open_projects_dir": "Открыть проекты",
    "config.open_data_dir": "Открыть данные",
    "config.open_addons_dir": "Открыть расширения",
    "config.addons_docs": "Открыть документацию",
    "config.patch_check_on_startup": "Проверять при запуске",
}

SETTINGS_CURATED["ja"] = {
    "config.group_general": "一般",
    "config.group_interface": "表示",
    "config.group_updates": "アップデートとネットワーク",
    "config.group_advanced": "詳細設定",
    "config.section_updates": "アップデート",
    "config.section_updates_hint": "パッチ、新しいコミット、確認の頻度",
    "config.section_paths": "フォルダーとデータ",
    "config.section_paths_hint": "プロジェクト、データ、拡張機能のフォルダーを開きます",
    "config.paths_data": "設定ファイル",
    "config.paths_addons": "拡張機能フォルダー",
    "config.open_projects_dir": "プロジェクトを開く",
    "config.open_data_dir": "データを開く",
    "config.open_addons_dir": "拡張機能を開く",
    "config.addons_docs": "ドキュメントを見る",
    "config.patch_check_on_startup": "起動時に確認",
}

SETTINGS_CURATED["ko"] = {
    "config.group_general": "일반",
    "config.group_interface": "표시",
    "config.group_updates": "업데이트 및 네트워크",
    "config.group_advanced": "고급",
    "config.section_updates": "업데이트",
    "config.section_updates_hint": "패치, 새 커밋 및 확인 빈도",
    "config.section_paths": "폴더 및 데이터",
    "config.section_paths_hint": "프로젝트, 데이터 및 확장 폴더를 엽니다",
    "config.paths_data": "구성 파일",
    "config.paths_addons": "확장 폴더",
    "config.open_projects_dir": "프로젝트 열기",
    "config.open_data_dir": "데이터 열기",
    "config.open_addons_dir": "확장 열기",
    "config.addons_docs": "문서 보기",
    "config.patch_check_on_startup": "시작할 때 확인",
}

SETTINGS_CURATED["zh"] = {
    "config.group_general": "常规",
    "config.group_interface": "外观",
    "config.group_updates": "更新与网络",
    "config.group_advanced": "高级",
    "config.section_updates": "更新",
    "config.section_updates_hint": "补丁、新提交和检查频率",
    "config.section_paths": "文件夹与数据",
    "config.section_paths_hint": "打开项目、数据和扩展文件夹",
    "config.paths_data": "配置文件",
    "config.paths_addons": "扩展文件夹",
    "config.open_projects_dir": "打开项目",
    "config.open_data_dir": "打开数据",
    "config.open_addons_dir": "打开扩展",
    "config.addons_docs": "查看文档",
    "config.patch_check_on_startup": "启动时检查",
}

SETTINGS_CURATED["ar"] = {
    "config.group_general": "عام",
    "config.group_interface": "المظهر",
    "config.group_updates": "التحديثات والشبكة",
    "config.group_advanced": "متقدم",
    "config.section_updates": "التحديثات",
    "config.section_updates_hint": "التصحيحات والالتزامات الجديدة وتكرار الفحص",
    "config.section_paths": "المجلدات والبيانات",
    "config.section_paths_hint": "يفتح مجلدات المشاريع والبيانات والإضافات",
    "config.paths_data": "ملف الإعدادات",
    "config.paths_addons": "مجلد الإضافات",
    "config.open_projects_dir": "فتح المشاريع",
    "config.open_data_dir": "فتح البيانات",
    "config.open_addons_dir": "فتح الإضافات",
    "config.addons_docs": "عرض الوثائق",
    "config.patch_check_on_startup": "الفحص عند بدء التشغيل",
}
