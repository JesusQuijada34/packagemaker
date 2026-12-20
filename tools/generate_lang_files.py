# -*- coding: utf-8 -*-
"""Genera los archivos lang/<code>.json para los idiomas adicionales.

Toma las claves de lang/es.json (fuente de verdad) y aplica las traducciones
curadas de este archivo. Las claves sin traducción propia caen al inglés.
Los archivos generados se versionan para que la aplicación no dependa de la red.
"""

import json
from pathlib import Path

LANG_DIR = Path(__file__).resolve().parent.parent / "lang"

TRANSLATIONS = {
    "fr": {
        "_meta": {"lang": "fr", "name": "Français"},
        "app": {"main_menu": "Menu principal", "context": "Contexte"},
        "sidebar": {"create": "Créer un projet", "build": "Compiler le paquet", "config": "Paramètres", "moonfix": "MoonFix", "about": "À propos"},
        "config": {
            "title": "Paramètres", "section_general": "Général", "section_language": "Langue",
            "section_appearance": "Apparence", "section_system": "Informations système",
            "section_fonts": "Polices de l'interface", "projects_path": "Dossier des projets",
            "fluthin_path": "Dossier Fluthin Apps", "browse": "Parcourir", "save": "Enregistrer",
            "reset": "Réinitialiser", "language": "Langue de l'interface",
            "auto_translate": "Traduction automatique si un texte manque",
            "auto_translate_hint": "Utilise la traduction en ligne et enregistre le résultat dans data/pm.data.",
            "display_mode": "Mode de fenêtre", "touch_mode": "Mode tactile", "dpi_scale": "Échelle DPI",
            "device_sim": "Simulation d'appareil", "interface_color": "Couleur de l'interface",
            "auto_color": "Couleur automatique selon le système", "notifications": "Notifications",
            "accent_color": "Couleur d'accent", "sidebar_accent": "Épaisseur de bordure active (sidebar)",
            "card_opacity": "Opacité des cartes UI", "ui_density": "Densité de l'interface",
            "density_normal": "Normale", "density_compact": "Compacte",
            "personalization_hint": "Ne change pas le titre de la fenêtre ni le nom de l'entreprise (Influent).",
            "saved_ok": "Paramètres enregistrés dans data/pm.data.", "saved_error": "Impossible d'enregistrer les paramètres.",
            "saved_restart": "Enregistré. Certains changements nécessitent un redémarrage.",
            "restart_banner": "Des changements en attente nécessitent de redémarrer PackageMaker.",
            "restart_btn": "Redémarrer maintenant", "reset_confirm": "Voulez-vous vraiment réinitialiser les paramètres ?",
            "reset_success": "Paramètres réinitialisés aux valeurs par défaut.",
            "default_editor": "Éditeur par défaut", "editor_placeholder": "Ex. : code, gedit, notepad",
        },
        "create": {"sandbox": "Sandbox sécurisé"},
        "common": {"ok": "Accepter", "cancel": "Annuler"},
    },
    "de": {
        "_meta": {"lang": "de", "name": "Deutsch"},
        "app": {"main_menu": "Hauptmenü", "context": "Kontext"},
        "sidebar": {"create": "Projekt erstellen", "build": "Paket kompilieren", "config": "Einstellungen", "moonfix": "MoonFix", "about": "Über"},
        "config": {
            "title": "Einstellungen", "section_general": "Allgemein", "section_language": "Sprache",
            "section_appearance": "Aussehen", "section_system": "Systeminformationen",
            "section_fonts": "Schriftarten der Oberfläche", "projects_path": "Projektordner",
            "fluthin_path": "Fluthin Apps Ordner", "browse": "Durchsuchen", "save": "Speichern",
            "reset": "Zurücksetzen", "language": "Sprache der Oberfläche",
            "auto_translate": "Automatische Übersetzung bei fehlendem Text",
            "auto_translate_hint": "Nutzt Online-Übersetzung und speichert das Ergebnis in data/pm.data.",
            "display_mode": "Fenstermodus", "touch_mode": "Touch-Modus", "dpi_scale": "DPI-Skalierung",
            "device_sim": "Gerätesimulation", "interface_color": "Farbe der Oberfläche",
            "auto_color": "Automatische Farbe nach System", "notifications": "Benachrichtigungen",
            "accent_color": "Akzentfarbe", "sidebar_accent": "Breite des aktiven Sidebar-Rands",
            "card_opacity": "Deckkraft der UI-Karten", "ui_density": "Oberflächendichte",
            "density_normal": "Normal", "density_compact": "Kompakt",
            "personalization_hint": "Ändert weder Fenstertitel noch Firmennamen (Influent).",
            "saved_ok": "Einstellungen in data/pm.data gespeichert.", "saved_error": "Einstellungen konnten nicht gespeichert werden.",
            "saved_restart": "Gespeichert. Einige Änderungen erfordern einen Neustart.",
            "restart_banner": "Ausstehende Änderungen erfordern einen Neustart von PackageMaker.",
            "restart_btn": "Jetzt neu starten", "reset_confirm": "Einstellungen wirklich zurücksetzen?",
            "reset_success": "Einstellungen auf Standardwerte zurückgesetzt.",
            "default_editor": "Standard-Editor", "editor_placeholder": "Z. B.: code, gedit, notepad",
        },
        "create": {"sandbox": "Sichere Sandbox"},
        "common": {"ok": "OK", "cancel": "Abbrechen"},
    },
    "it": {
        "_meta": {"lang": "it", "name": "Italiano"},
        "app": {"main_menu": "Menu principale", "context": "Contesto"},
        "sidebar": {"create": "Crea progetto", "build": "Compila pacchetto", "config": "Impostazioni", "moonfix": "MoonFix", "about": "Informazioni"},
        "config": {
            "title": "Impostazioni", "section_general": "Generale", "section_language": "Lingua",
            "section_appearance": "Aspetto", "section_system": "Informazioni di sistema",
            "section_fonts": "Font dell'interfaccia", "projects_path": "Cartella progetti",
            "fluthin_path": "Cartella Fluthin Apps", "browse": "Sfoglia", "save": "Salva",
            "reset": "Ripristina", "language": "Lingua dell'interfaccia",
            "auto_translate": "Traduzione automatica se manca un testo",
            "auto_translate_hint": "Usa la traduzione online e salva il risultato in data/pm.data.",
            "display_mode": "Modalità finestra", "touch_mode": "Modalità touch", "dpi_scale": "Scala DPI",
            "device_sim": "Simulazione dispositivo", "interface_color": "Colore interfaccia",
            "auto_color": "Colore automatico dal sistema", "notifications": "Notifiche",
            "accent_color": "Colore accento", "sidebar_accent": "Spessore bordo attivo (sidebar)",
            "card_opacity": "Opacità schede UI", "ui_density": "Densità interfaccia",
            "density_normal": "Normale", "density_compact": "Compatta",
            "personalization_hint": "Non cambia il titolo della finestra né il nome azienda (Influent).",
            "saved_ok": "Impostazioni salvate in data/pm.data.", "saved_error": "Impossibile salvare le impostazioni.",
            "saved_restart": "Salvato. Alcune modifiche richiedono il riavvio.",
            "restart_banner": "Modifiche in sospeso richiedono il riavvio di PackageMaker.",
            "restart_btn": "Riavvia ora", "reset_confirm": "Vuoi davvero ripristinare le impostazioni?",
            "reset_success": "Impostazioni ripristinate ai valori predefiniti.",
            "default_editor": "Editor predefinito", "editor_placeholder": "Es.: code, gedit, notepad",
        },
        "create": {"sandbox": "Sandbox sicura"},
        "common": {"ok": "OK", "cancel": "Annulla"},
    },
    "ru": {
        "_meta": {"lang": "ru", "name": "Русский"},
        "app": {"main_menu": "Главное меню", "context": "Контекст"},
        "sidebar": {"create": "Создать проект", "build": "Собрать пакет", "config": "Настройки", "moonfix": "MoonFix", "about": "О программе"},
        "config": {
            "title": "Настройки", "section_general": "Общие", "section_language": "Язык",
            "section_appearance": "Оформление", "section_system": "Системная информация",
            "section_fonts": "Шрифты интерфейса", "projects_path": "Папка проектов",
            "fluthin_path": "Папка Fluthin Apps", "browse": "Обзор", "save": "Сохранить",
            "reset": "Сбросить", "language": "Язык интерфейса",
            "auto_translate": "Автоперевод при отсутствии текста",
            "auto_translate_hint": "Использует онлайн-перевод и сохраняет результат в data/pm.data.",
            "display_mode": "Режим окна", "touch_mode": "Сенсорный режим", "dpi_scale": "Масштаб DPI",
            "device_sim": "Симуляция устройства", "interface_color": "Цвет интерфейса",
            "auto_color": "Автоцвет по системе", "notifications": "Уведомления",
            "accent_color": "Акцентный цвет", "sidebar_accent": "Толщина активной границы (боковая панель)",
            "card_opacity": "Прозрачность карточек UI", "ui_density": "Плотность интерфейса",
            "density_normal": "Обычная", "density_compact": "Компактная",
            "personalization_hint": "Не меняет заголовок окна и название компании (Influent).",
            "saved_ok": "Настройки сохранены в data/pm.data.", "saved_error": "Не удалось сохранить настройки.",
            "saved_restart": "Сохранено. Некоторые изменения требуют перезапуска.",
            "restart_banner": "Ожидающие изменения требуют перезапуска PackageMaker.",
            "restart_btn": "Перезапустить сейчас", "reset_confirm": "Действительно сбросить настройки?",
            "reset_success": "Настройки сброшены к значениям по умолчанию.",
            "default_editor": "Редактор по умолчанию", "editor_placeholder": "Напр.: code, gedit, notepad",
        },
        "create": {"sandbox": "Безопасная песочница"},
        "common": {"ok": "ОК", "cancel": "Отмена"},
    },
    "zh": {
        "_meta": {"lang": "zh", "name": "中文"},
        "app": {"main_menu": "主菜单", "context": "上下文"},
        "sidebar": {"create": "创建项目", "build": "编译软件包", "config": "设置", "moonfix": "MoonFix", "about": "关于"},
        "config": {
            "title": "设置", "section_general": "常规", "section_language": "语言",
            "section_appearance": "外观", "section_system": "系统信息",
            "section_fonts": "界面字体", "projects_path": "项目文件夹",
            "fluthin_path": "Fluthin Apps 文件夹", "browse": "浏览", "save": "保存",
            "reset": "重置", "language": "界面语言",
            "auto_translate": "缺少文本时自动翻译",
            "auto_translate_hint": "使用在线翻译并将结果保存到 data/pm.data。",
            "display_mode": "窗口模式", "touch_mode": "触摸模式", "dpi_scale": "DPI 缩放",
            "device_sim": "设备模拟", "interface_color": "界面颜色",
            "auto_color": "跟随系统的自动颜色", "notifications": "通知",
            "accent_color": "强调色", "sidebar_accent": "侧边栏活动边框宽度",
            "card_opacity": "UI 卡片不透明度", "ui_density": "界面密度",
            "density_normal": "正常", "density_compact": "紧凑",
            "personalization_hint": "不会更改窗口标题或公司名称（Influent）。",
            "saved_ok": "设置已保存到 data/pm.data。", "saved_error": "无法保存设置。",
            "saved_restart": "已保存。某些更改需要重启应用。",
            "restart_banner": "有待处理的更改需要重启 PackageMaker。",
            "restart_btn": "立即重启", "reset_confirm": "确定要将设置重置为默认值吗？",
            "reset_success": "设置已重置为默认值。",
            "default_editor": "默认编辑器", "editor_placeholder": "例如：code、gedit、notepad",
        },
        "create": {"sandbox": "安全沙箱"},
        "common": {"ok": "确定", "cancel": "取消"},
    },
    "ja": {
        "_meta": {"lang": "ja", "name": "日本語"},
        "app": {"main_menu": "メインメニュー", "context": "コンテキスト"},
        "sidebar": {"create": "プロジェクト作成", "build": "パッケージをビルド", "config": "設定", "moonfix": "MoonFix", "about": "情報"},
        "config": {
            "title": "設定", "section_general": "一般", "section_language": "言語",
            "section_appearance": "外観", "section_system": "システム情報",
            "section_fonts": "インターフェースのフォント", "projects_path": "プロジェクトフォルダ",
            "fluthin_path": "Fluthin Apps フォルダ", "browse": "参照", "save": "保存",
            "reset": "リセット", "language": "表示言語",
            "auto_translate": "テキストが不足している場合に自動翻訳",
            "auto_translate_hint": "オンライン翻訳を使用し、結果を data/pm.data に保存します。",
            "display_mode": "ウィンドウモード", "touch_mode": "タッチモード", "dpi_scale": "DPI スケール",
            "device_sim": "デバイスシミュレーション", "interface_color": "インターフェースの色",
            "auto_color": "システムに合わせた自動色", "notifications": "通知",
            "accent_color": "アクセントカラー", "sidebar_accent": "サイドバー選択枠の太さ",
            "card_opacity": "UI カードの不透明度", "ui_density": "インターフェースの密度",
            "density_normal": "標準", "density_compact": "コンパクト",
            "personalization_hint": "ウィンドウタイトルや会社名（Influent）は変更しません。",
            "saved_ok": "設定を data/pm.data に保存しました。", "saved_error": "設定を保存できませんでした。",
            "saved_restart": "保存しました。一部の変更は再起動が必要です。",
            "restart_banner": "保留中の変更を適用するには PackageMaker の再起動が必要です。",
            "restart_btn": "今すぐ再起動", "reset_confirm": "設定をデフォルトに戻しますか？",
            "reset_success": "設定をデフォルトに戻しました。",
            "default_editor": "既定のエディタ", "editor_placeholder": "例：code、gedit、notepad",
        },
        "create": {"sandbox": "安全なサンドボックス"},
        "common": {"ok": "OK", "cancel": "キャンセル"},
    },
    "ko": {
        "_meta": {"lang": "ko", "name": "한국어"},
        "app": {"main_menu": "기본 메뉴", "context": "컨텍스트"},
        "sidebar": {"create": "프로젝트 만들기", "build": "패키지 빌드", "config": "설정", "moonfix": "MoonFix", "about": "정보"},
        "config": {
            "title": "설정", "section_general": "일반", "section_language": "언어",
            "section_appearance": "모양", "section_system": "시스템 정보",
            "section_fonts": "인터페이스 글꼴", "projects_path": "프로젝트 폴더",
            "fluthin_path": "Fluthin Apps 폴더", "browse": "찾아보기", "save": "저장",
            "reset": "초기화", "language": "인터페이스 언어",
            "auto_translate": "텍스트가 없으면 자동 번역",
            "auto_translate_hint": "온라인 번역을 사용하고 결과를 data/pm.data에 저장합니다.",
            "display_mode": "창 모드", "touch_mode": "터치 모드", "dpi_scale": "DPI 배율",
            "device_sim": "장치 시뮬레이션", "interface_color": "인터페이스 색상",
            "auto_color": "시스템에 따른 자동 색상", "notifications": "알림",
            "accent_color": "강조 색상", "sidebar_accent": "사이드바 활성 테두리 두께",
            "card_opacity": "UI 카드 불투명도", "ui_density": "인터페이스 밀도",
            "density_normal": "보통", "density_compact": "조밀",
            "personalization_hint": "창 제목이나 회사 이름(Influent)은 변경하지 않습니다.",
            "saved_ok": "설정을 data/pm.data에 저장했습니다.", "saved_error": "설정을 저장할 수 없습니다.",
            "saved_restart": "저장했습니다. 일부 변경은 재시작이 필요합니다.",
            "restart_banner": "보류 중인 변경 사항을 적용하려면 PackageMaker를 재시작해야 합니다.",
            "restart_btn": "지금 재시작", "reset_confirm": "설정을 기본값으로 초기화할까요?",
            "reset_success": "설정을 기본값으로 초기화했습니다.",
            "default_editor": "기본 편집기", "editor_placeholder": "예: code, gedit, notepad",
        },
        "create": {"sandbox": "안전한 샌드박스"},
        "common": {"ok": "확인", "cancel": "취소"},
    },
    "ar": {
        "_meta": {"lang": "ar", "name": "العربية"},
        "app": {"main_menu": "القائمة الرئيسية", "context": "السياق"},
        "sidebar": {"create": "إنشاء مشروع", "build": "ترجمة الحزمة", "config": "الإعدادات", "moonfix": "MoonFix", "about": "حول"},
        "config": {
            "title": "الإعدادات", "section_general": "عام", "section_language": "اللغة",
            "section_appearance": "المظهر", "section_system": "معلومات النظام",
            "section_fonts": "خطوط الواجهة", "projects_path": "مجلد المشاريع",
            "fluthin_path": "مجلد Fluthin Apps", "browse": "استعراض", "save": "حفظ",
            "reset": "إعادة تعيين", "language": "لغة الواجهة",
            "auto_translate": "ترجمة تلقائية عند فقدان نص",
            "auto_translate_hint": "يستخدم الترجمة عبر الإنترنت ويحفظ النتيجة في data/pm.data.",
            "display_mode": "وضع النافذة", "touch_mode": "الوضع اللمسي", "dpi_scale": "مقياس DPI",
            "device_sim": "محاكاة الجهاز", "interface_color": "لون الواجهة",
            "auto_color": "لون تلقائي حسب النظام", "notifications": "الإشعارات",
            "accent_color": "لون التمييز", "sidebar_accent": "سماكة حد الشريط النشط",
            "card_opacity": "عتامة بطاقات الواجهة", "ui_density": "كثافة الواجهة",
            "density_normal": "عادي", "density_compact": "مضغوط",
            "personalization_hint": "لا يغيّر عنوان النافذة أو اسم الشركة (Influent).",
            "saved_ok": "تم حفظ الإعدادات في data/pm.data.", "saved_error": "تعذّر حفظ الإعدادات.",
            "saved_restart": "تم الحفظ. تتطلب بعض التغييرات إعادة التشغيل.",
            "restart_banner": "هناك تغييرات معلّقة تتطلب إعادة تشغيل PackageMaker.",
            "restart_btn": "إعادة التشغيل الآن", "reset_confirm": "هل تريد إعادة الإعدادات إلى القيم الافتراضية؟",
            "reset_success": "تمت إعادة الإعدادات إلى القيم الافتراضية.",
            "default_editor": "المحرر الافتراضي", "editor_placeholder": "مثال: code، gedit، notepad",
        },
        "create": {"sandbox": "بيئة معزولة آمنة"},
        "common": {"ok": "موافق", "cancel": "إلغاء"},
    },
    "nl": {
        "_meta": {"lang": "nl", "name": "Nederlands"},
        "app": {"main_menu": "Hoofdmenu", "context": "Context"},
        "sidebar": {"create": "Project aanmaken", "build": "Pakket compileren", "config": "Instellingen", "moonfix": "MoonFix", "about": "Over"},
        "config": {
            "title": "Instellingen", "section_general": "Algemeen", "section_language": "Taal",
            "section_appearance": "Uiterlijk", "section_system": "Systeeminformatie",
            "section_fonts": "Lettertypen van de interface", "projects_path": "Projectmap",
            "fluthin_path": "Fluthin Apps-map", "browse": "Bladeren", "save": "Opslaan",
            "reset": "Herstellen", "language": "Interfacetaal",
            "auto_translate": "Automatische vertaling bij ontbrekende tekst",
            "auto_translate_hint": "Gebruikt online vertaling en slaat het resultaat op in data/pm.data.",
            "display_mode": "Venstermodus", "touch_mode": "Aanraakmodus", "dpi_scale": "DPI-schaal",
            "device_sim": "Apparaatsimulatie", "interface_color": "Interfacekleur",
            "auto_color": "Automatische kleur volgens systeem", "notifications": "Meldingen",
            "accent_color": "Accentkleur", "sidebar_accent": "Breedte actieve zijbalkrand",
            "card_opacity": "Doorzichtigheid UI-kaarten", "ui_density": "Interfacedichtheid",
            "density_normal": "Normaal", "density_compact": "Compact",
            "personalization_hint": "Wijzigt de venstertitel of bedrijfsnaam (Influent) niet.",
            "saved_ok": "Instellingen opgeslagen in data/pm.data.", "saved_error": "Kon instellingen niet opslaan.",
            "saved_restart": "Opgeslagen. Sommige wijzigingen vereisen een herstart.",
            "restart_banner": "Openstaande wijzigingen vereisen een herstart van PackageMaker.",
            "restart_btn": "Nu herstarten", "reset_confirm": "Instellingen echt terugzetten?",
            "reset_success": "Instellingen teruggezet naar standaardwaarden.",
            "default_editor": "Standaardeditor", "editor_placeholder": "Bijv.: code, gedit, notepad",
        },
        "create": {"sandbox": "Veilige sandbox"},
        "common": {"ok": "OK", "cancel": "Annuleren"},
    },
    "pl": {
        "_meta": {"lang": "pl", "name": "Polski"},
        "app": {"main_menu": "Menu główne", "context": "Kontekst"},
        "sidebar": {"create": "Utwórz projekt", "build": "Kompiluj pakiet", "config": "Ustawienia", "moonfix": "MoonFix", "about": "O programie"},
        "config": {
            "title": "Ustawienia", "section_general": "Ogólne", "section_language": "Język",
            "section_appearance": "Wygląd", "section_system": "Informacje o systemie",
            "section_fonts": "Czcionki interfejsu", "projects_path": "Folder projektów",
            "fluthin_path": "Folder Fluthin Apps", "browse": "Przeglądaj", "save": "Zapisz",
            "reset": "Resetuj", "language": "Język interfejsu",
            "auto_translate": "Automatyczne tłumaczenie przy braku tekstu",
            "auto_translate_hint": "Używa tłumaczenia online i zapisuje wynik w data/pm.data.",
            "display_mode": "Tryb okna", "touch_mode": "Tryb dotykowy", "dpi_scale": "Skala DPI",
            "device_sim": "Symulacja urządzenia", "interface_color": "Kolor interfejsu",
            "auto_color": "Automatyczny kolor wg systemu", "notifications": "Powiadomienia",
            "accent_color": "Kolor akcentu", "sidebar_accent": "Grubość aktywnej krawędzi panelu",
            "card_opacity": "Krycie kart UI", "ui_density": "Gęstość interfejsu",
            "density_normal": "Normalna", "density_compact": "Kompaktowa",
            "personalization_hint": "Nie zmienia tytułu okna ani nazwy firmy (Influent).",
            "saved_ok": "Ustawienia zapisane w data/pm.data.", "saved_error": "Nie udało się zapisać ustawień.",
            "saved_restart": "Zapisano. Niektóre zmiany wymagają restartu.",
            "restart_banner": "Oczekujące zmiany wymagają restartu PackageMaker.",
            "restart_btn": "Uruchom ponownie", "reset_confirm": "Zresetować ustawienia do domyślnych?",
            "reset_success": "Ustawienia przywrócone do domyślnych.",
            "default_editor": "Domyślny edytor", "editor_placeholder": "Np.: code, gedit, notepad",
        },
        "create": {"sandbox": "Bezpieczna piaskownica"},
        "common": {"ok": "OK", "cancel": "Anuluj"},
    },
    "tr": {
        "_meta": {"lang": "tr", "name": "Türkçe"},
        "app": {"main_menu": "Ana menü", "context": "Bağlam"},
        "sidebar": {"create": "Proje oluştur", "build": "Paketi derle", "config": "Ayarlar", "moonfix": "MoonFix", "about": "Hakkında"},
        "config": {
            "title": "Ayarlar", "section_general": "Genel", "section_language": "Dil",
            "section_appearance": "Görünüm", "section_system": "Sistem bilgisi",
            "section_fonts": "Arayüz yazı tipleri", "projects_path": "Projeler klasörü",
            "fluthin_path": "Fluthin Apps klasörü", "browse": "Gözat", "save": "Kaydet",
            "reset": "Sıfırla", "language": "Arayüz dili",
            "auto_translate": "Metin eksikse otomatik çeviri",
            "auto_translate_hint": "Çevrimiçi çeviriyi kullanır ve sonucu data/pm.data'ya kaydeder.",
            "display_mode": "Pencere modu", "touch_mode": "Dokunma modu", "dpi_scale": "DPI ölçeği",
            "device_sim": "Cihaz simülasyonu", "interface_color": "Arayüz rengi",
            "auto_color": "Sisteme göre otomatik renk", "notifications": "Bildirimler",
            "accent_color": "Vurgu rengi", "sidebar_accent": "Etkin kenar çubuğu kenarlık kalınlığı",
            "card_opacity": "UI kart opaklığı", "ui_density": "Arayüz yoğunluğu",
            "density_normal": "Normal", "density_compact": "Kompakt",
            "personalization_hint": "Pencere başlığını veya şirket adını (Influent) değiştirmez.",
            "saved_ok": "Ayarlar data/pm.data'ya kaydedildi.", "saved_error": "Ayarlar kaydedilemedi.",
            "saved_restart": "Kaydedildi. Bazı değişiklikler yeniden başlatma gerektirir.",
            "restart_banner": "Bekleyen değişiklikler PackageMaker'ın yeniden başlatılmasını gerektirir.",
            "restart_btn": "Şimdi yeniden başlat", "reset_confirm": "Ayarlar varsayılana sıfırlansın mı?",
            "reset_success": "Ayarlar varsayılan değerlere sıfırlandı.",
            "default_editor": "Varsayılan düzenleyici", "editor_placeholder": "Örn.: code, gedit, notepad",
        },
        "create": {"sandbox": "Güvenli sanal alan"},
        "common": {"ok": "Tamam", "cancel": "İptal"},
    },
    "pt": {
        "_meta": {"lang": "pt", "name": "Português"},
        "app": {"main_menu": "Menu Principal", "context": "Contexto"},
        "sidebar": {"create": "Criar Projeto", "build": "Construir Pacote", "config": "Configuração", "moonfix": "MoonFix", "about": "Sobre"},
        "config": {
            "title": "Configuração", "section_general": "Geral", "section_language": "Idioma",
            "section_appearance": "Aparência", "section_system": "Informação do sistema",
            "section_fonts": "Tipos de letra da interface", "projects_path": "Pasta de projetos",
            "fluthin_path": "Pasta Fluthin Apps", "browse": "Procurar", "save": "Salvar",
            "reset": "Redefinir", "language": "Idioma da interface",
            "auto_translate": "Tradução automática quando faltar texto",
            "auto_translate_hint": "Usa tradução online e salva o resultado em data/pm.data.",
            "display_mode": "Modo da janela", "touch_mode": "Modo touch", "dpi_scale": "Escala DPI",
            "device_sim": "Simulação de dispositivo", "interface_color": "Cor da interface",
            "auto_color": "Cor automática conforme o sistema", "notifications": "Notificações",
            "accent_color": "Cor de destaque", "sidebar_accent": "Espessura da borda ativa (sidebar)",
            "card_opacity": "Opacidade dos cartões UI", "ui_density": "Densidade da interface",
            "density_normal": "Normal", "density_compact": "Compacta",
            "personalization_hint": "Não altera o título da janela nem o nome da empresa (Influent).",
            "saved_ok": "Configurações salvas em data/pm.data.", "saved_error": "Não foi possível salvar as configurações.",
            "saved_restart": "Salvo. Algumas alterações exigem reinício.",
            "restart_banner": "Alterações pendentes exigem reiniciar o PackageMaker.",
            "restart_btn": "Reiniciar agora", "reset_confirm": "Redefinir as configurações para o padrão?",
            "reset_success": "Configurações redefinidas para os valores padrão.",
            "default_editor": "Editor padrão", "editor_placeholder": "Ex.: code, gedit, notepad",
        },
        "create": {"sandbox": "Sandbox segura"},
        "common": {"ok": "OK", "cancel": "Cancelar"},
    },
}


def _deep_merge(base: dict, overlay: dict) -> dict:
    result = dict(base)
    for key, value in overlay.items():
        if isinstance(value, dict) and isinstance(result.get(key), dict):
            result[key] = _deep_merge(result[key], value)
        else:
            result[key] = value
    return result


def _existing_overlay(code: str) -> dict:
    """Traducciones curadas ya presentes en disco (p. ej. ``pt.json`` a mano).

    Se toman como capa intermedia para no perderlas al regenerar: sólo se
    rellenan con inglés las claves que falten, y el overlay de ``TRANSLATIONS``
    sigue teniendo la última palabra.
    """
    path = LANG_DIR / f"{code}.json"
    if not path.exists():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}
    data.pop("_meta", None)
    return data


def _nest(flat: dict) -> dict:
    """Reanida un diccionario plano ``seccion.clave`` -> valor."""
    nested: dict = {}
    for key, value in flat.items():
        parts = key.split(".")
        node = nested
        for part in parts[:-1]:
            node = node.setdefault(part, {})
        node[parts[-1]] = value
    return nested


def main() -> None:
    from tools.translations_curated import CURATED
    from tools.translations_extension import EXTENSION_CURATED
    from tools.translations_help import HELP_CURATED
    from tools.translations_updates import UPDATES_CURATED
    from tools.translations_settings import SETTINGS_CURATED
    from tools.translations_pushbox import PUSHBOX_CURATED
    from tools.translations_aide import AIDE_CURATED
    from tools.translations_editor import EDITOR_UI_CURATED
    from tools.translations_wizard import WIZARD_CURATED
    from tools.translations_issue import ISSUE_CURATED, REPORT_CURATED
    from tools.translations_cli import CLI_CURATED, CLI_ENGLISH, CLI_SOURCE
    from tools.translations_cli_help import HELP_ENGLISH, HELP_SOURCE

    source = json.loads((LANG_DIR / "es.json").read_text(encoding="utf-8"))
    fallback = json.loads((LANG_DIR / "en.json").read_text(encoding="utf-8"))
    # Los mensajes del CLI headless se declaran en ``translations_cli`` para no
    # editar a mano los dos catálogos base en cada clave nueva. La ayuda de
    # ``--help`` vive aparte y sólo se cura en español e inglés: el resto de
    # idiomas hereda el inglés de ``fallback``.
    source = _deep_merge(source, _nest(CLI_SOURCE))
    source = _deep_merge(source, _nest(HELP_SOURCE))
    fallback = _deep_merge(fallback, _nest(CLI_ENGLISH))
    fallback = _deep_merge(fallback, _nest(HELP_ENGLISH))

    for code, overlay in TRANSLATIONS.items():
        merged = _deep_merge(_deep_merge(source, fallback), _existing_overlay(code))
        # La ayuda de ``--help`` no tiene traducción propia en estos idiomas:
        # su texto canónico es ``HELP_ENGLISH``. Si el catálogo existente
        # tuviera la última palabra, cada cambio de la ayuda quedaría congelado
        # con el texto anterior (le pasó a ``cli.help_harden``).
        merged = _deep_merge(merged, _nest(HELP_ENGLISH))
        merged = _deep_merge(merged, overlay)
        # Las traducciones curadas tienen la última palabra: cubren las claves
        # que de otro modo caerían al inglés.
        merged = _deep_merge(merged, _nest(CURATED.get(code, {})))
        merged = _deep_merge(merged, _nest(EXTENSION_CURATED.get(code, {})))
        merged = _deep_merge(merged, _nest(HELP_CURATED.get(code, {})))
        merged = _deep_merge(merged, _nest(UPDATES_CURATED.get(code, {})))
        merged = _deep_merge(merged, _nest(SETTINGS_CURATED.get(code, {})))
        merged = _deep_merge(merged, _nest(PUSHBOX_CURATED.get(code, {})))
        merged = _deep_merge(merged, _nest(AIDE_CURATED.get(code, {})))
        merged = _deep_merge(merged, _nest(EDITOR_UI_CURATED.get(code, {})))
        merged = _deep_merge(merged, _nest(WIZARD_CURATED.get(code, {})))
        merged = _deep_merge(merged, _nest(ISSUE_CURATED.get(code, {})))
        merged = _deep_merge(merged, _nest(REPORT_CURATED.get(code, {})))
        merged = _deep_merge(merged, _nest(CLI_CURATED.get(code, {})))
        merged["_meta"] = overlay["_meta"]
        out = LANG_DIR / f"{code}.json"
        out.write_text(
            json.dumps(merged, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
        print(f"escrito {out.name}")

    for code, catalog in (("es", source), ("en", fallback)):
        out = LANG_DIR / f"{code}.json"
        out.write_text(
            json.dumps(catalog, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
        print(f"escrito {out.name}")


if __name__ == "__main__":
    main()
