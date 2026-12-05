# -*- coding: utf-8 -*-
"""Traducciones curadas de la tarjeta AIDE de Configuración (Q-029).

Viven aparte por la misma razón que ``translations_updates``: son claves de una
sola función y ``tools/translations_curated.py`` ya es enorme. El generador
importa ``AIDE_CURATED`` y lo trata igual que ``CURATED``.
"""

from __future__ import annotations

from typing import Dict

AIDE_CURATED: Dict[str, Dict[str, str]] = {}

AIDE_CURATED["fr"] = {
    "config.section_aide": "AIDE",
    "config.section_aide_hint": "Fournisseur et identifiants de l'assistant",
    "config.aide_provider": "Fournisseur",
    "config.aide_endpoint": "URL du point de terminaison",
    "config.aide_model": "Modèle",
    "config.aide_api_key": "Clé d'API",
    "config.aide_key_saved": "Clé enregistrée ; saisissez-en une nouvelle pour la remplacer",
    "config.aide_key_missing": "Aucune clé enregistrée",
    "config.aide_send_context": "Joindre le contexte du projet (nettoyé)",
    "config.aide_hint": "La clé est stockée dans data/pm.data et n'est envoyée qu'au point de terminaison indiqué. Rien ne quitte la machine sans cette configuration.",
    "aide.api_key_saved": "Clé enregistrée ; saisissez-en une nouvelle pour la remplacer",
    "aide.new_chat": "Nouvelle conversation",
    "aide.settings": "Réglages",
    "aide.empty_chat": "Écrivez votre première question sur le code.",
}

AIDE_CURATED["de"] = {
    "config.section_aide": "AIDE",
    "config.section_aide_hint": "Anbieter und Zugangsdaten des Assistenten",
    "config.aide_provider": "Anbieter",
    "config.aide_endpoint": "Endpunkt-URL",
    "config.aide_model": "Modell",
    "config.aide_api_key": "API-Schlüssel",
    "config.aide_key_saved": "Schlüssel gespeichert; zum Ersetzen einen neuen eingeben",
    "config.aide_key_missing": "Kein Schlüssel gespeichert",
    "config.aide_send_context": "Projektkontext anhängen (bereinigt)",
    "config.aide_hint": "Der Schlüssel liegt in data/pm.data und wird nur an den angegebenen Endpunkt gesendet. Ohne diese Einrichtung verlässt nichts den Rechner.",
    "aide.api_key_saved": "Schlüssel gespeichert; zum Ersetzen einen neuen eingeben",
    "aide.new_chat": "Neue Unterhaltung",
    "aide.settings": "Einstellungen",
    "aide.empty_chat": "Schreiben Sie Ihre erste Frage zum Code.",
}

AIDE_CURATED["it"] = {
    "config.section_aide": "AIDE",
    "config.section_aide_hint": "Provider e credenziali dell'assistente",
    "config.aide_provider": "Fornitore",
    "config.aide_endpoint": "URL dell'endpoint",
    "config.aide_model": "Modello",
    "config.aide_api_key": "Chiave API",
    "config.aide_key_saved": "Chiave salvata; scrivine una nuova per sostituirla",
    "config.aide_key_missing": "Nessuna chiave salvata",
    "config.aide_send_context": "Allega il contesto del progetto (ripulito)",
    "config.aide_hint": "La chiave è salvata in data/pm.data e viene inviata solo all'endpoint indicato. Nulla esce dal computer senza questa configurazione.",
    "aide.api_key_saved": "Chiave salvata; scrivine una nuova per sostituirla",
    "aide.new_chat": "Nuova conversazione",
    "aide.settings": "Impostazioni",
    "aide.empty_chat": "Scrivi la tua prima domanda sul codice.",
}

AIDE_CURATED["pt"] = {
    "config.section_aide": "AIDE",
    "config.section_aide_hint": "Provedor e credenciais do assistente",
    "config.aide_provider": "Provedor",
    "config.aide_endpoint": "URL do endpoint",
    "config.aide_model": "Modelo",
    "config.aide_api_key": "Chave de API",
    "config.aide_key_saved": "Chave salva; digite outra para substituí-la",
    "config.aide_key_missing": "Nenhuma chave salva",
    "config.aide_send_context": "Anexar contexto do projeto (saneado)",
    "config.aide_hint": "A chave fica em data/pm.data e só é enviada ao endpoint indicado. Nada sai do computador sem esta configuração.",
    "aide.api_key_saved": "Chave salva; digite outra para substituí-la",
    "aide.new_chat": "Nova conversa",
    "aide.settings": "Configurações",
    "aide.empty_chat": "Escreva sua primeira pergunta sobre o código.",
}

AIDE_CURATED["nl"] = {
    "config.section_aide": "AIDE",
    "config.section_aide_hint": "Provider en inloggegevens van de assistent",
    "config.aide_provider": "Aanbieder",
    "config.aide_endpoint": "Endpoint-URL",
    "config.aide_model": "Model",
    "config.aide_api_key": "API-sleutel",
    "config.aide_key_saved": "Sleutel opgeslagen; typ een nieuwe om hem te vervangen",
    "config.aide_key_missing": "Geen sleutel opgeslagen",
    "config.aide_send_context": "Projectcontext meesturen (opgeschoond)",
    "config.aide_hint": "De sleutel staat in data/pm.data en wordt alleen naar het opgegeven endpoint gestuurd. Zonder deze instelling verlaat niets de computer.",
    "aide.api_key_saved": "Sleutel opgeslagen; typ een nieuwe om hem te vervangen",
    "aide.new_chat": "Nieuw gesprek",
    "aide.settings": "Instellingen",
    "aide.empty_chat": "Schrijf je eerste vraag over de code.",
}

AIDE_CURATED["pl"] = {
    "config.section_aide": "AIDE",
    "config.section_aide_hint": "Dostawca i dane logowania asystenta",
    "config.aide_provider": "Dostawca",
    "config.aide_endpoint": "Adres URL punktu końcowego",
    "config.aide_model": "Model",
    "config.aide_api_key": "Klucz API",
    "config.aide_key_saved": "Klucz zapisany; wpisz nowy, aby go zastąpić",
    "config.aide_key_missing": "Brak zapisanego klucza",
    "config.aide_send_context": "Dołącz kontekst projektu (oczyszczony)",
    "config.aide_hint": "Klucz jest przechowywany w data/pm.data i wysyłany tylko do wskazanego punktu końcowego. Bez tej konfiguracji nic nie opuszcza komputera.",
    "aide.api_key_saved": "Klucz zapisany; wpisz nowy, aby go zastąpić",
    "aide.new_chat": "Nowa rozmowa",
    "aide.settings": "Ustawienia",
    "aide.empty_chat": "Napisz pierwsze pytanie o kod.",
}

AIDE_CURATED["ru"] = {
    "config.section_aide": "AIDE",
    "config.section_aide_hint": "Провайдер и учётные данные помощника",
    "config.aide_provider": "Провайдер",
    "config.aide_endpoint": "URL конечной точки",
    "config.aide_model": "Модель",
    "config.aide_api_key": "Ключ API",
    "config.aide_key_saved": "Ключ сохранён; введите новый, чтобы заменить его",
    "config.aide_key_missing": "Ключ не сохранён",
    "config.aide_send_context": "Прикреплять контекст проекта (очищенный)",
    "config.aide_hint": "Ключ хранится в data/pm.data и отправляется только на указанную конечную точку. Без этой настройки данные не покидают компьютер.",
    "aide.api_key_saved": "Ключ сохранён; введите новый, чтобы заменить его",
    "aide.new_chat": "Новый разговор",
    "aide.settings": "Настройки",
    "aide.empty_chat": "Напишите свой первый вопрос о коде.",
}

AIDE_CURATED["tr"] = {
    "config.section_aide": "AIDE",
    "config.section_aide_hint": "Asistan sağlayıcısı ve kimlik bilgileri",
    "config.aide_provider": "Sağlayıcı",
    "config.aide_endpoint": "Uç nokta URL'si",
    "config.aide_model": "Model",
    "config.aide_api_key": "API anahtarı",
    "config.aide_key_saved": "Anahtar kaydedildi; değiştirmek için yenisini yazın",
    "config.aide_key_missing": "Kayıtlı anahtar yok",
    "config.aide_send_context": "Proje bağlamını ekle (temizlenmiş)",
    "config.aide_hint": "Anahtar data/pm.data içinde saklanır ve yalnızca belirttiğiniz uç noktaya gönderilir. Bu ayar olmadan hiçbir veri bilgisayardan çıkmaz.",
    "aide.api_key_saved": "Anahtar kaydedildi; değiştirmek için yenisini yazın",
    "aide.new_chat": "Yeni sohbet",
    "aide.settings": "Ayarlar",
    "aide.empty_chat": "Kod hakkındaki ilk sorunuzu yazın.",
}

AIDE_CURATED["ar"] = {
    "config.section_aide": "AIDE",
    "config.section_aide_hint": "مزوّد المساعد وبيانات اعتماده",
    "config.aide_provider": "المزوّد",
    "config.aide_endpoint": "عنوان نقطة النهاية",
    "config.aide_model": "الطراز",
    "config.aide_api_key": "مفتاح API",
    "config.aide_key_saved": "المفتاح محفوظ؛ اكتب مفتاحًا جديدًا لاستبداله",
    "config.aide_key_missing": "لا يوجد مفتاح محفوظ",
    "config.aide_send_context": "إرفاق سياق المشروع (بعد التنقية)",
    "config.aide_hint": "يُحفظ المفتاح في data/pm.data ويُرسل فقط إلى نقطة النهاية التي تحددها. لا يغادر أي شيء الجهاز دون هذا الإعداد.",
    "aide.api_key_saved": "المفتاح محفوظ؛ اكتب مفتاحًا جديدًا لاستبداله",
    "aide.new_chat": "محادثة جديدة",
    "aide.settings": "الإعدادات",
    "aide.empty_chat": "اكتب سؤالك الأول عن الشيفرة.",
}

AIDE_CURATED["ja"] = {
    "config.section_aide": "AIDE",
    "config.section_aide_hint": "アシスタントのプロバイダーと認証情報",
    "config.aide_provider": "プロバイダー",
    "config.aide_endpoint": "エンドポイント URL",
    "config.aide_model": "モデル",
    "config.aide_api_key": "API キー",
    "config.aide_key_saved": "キーは保存済みです。変更するには新しいキーを入力してください",
    "config.aide_key_missing": "保存されたキーはありません",
    "config.aide_send_context": "プロジェクトのコンテキストを添付（サニタイズ済み）",
    "config.aide_hint": "キーは data/pm.data に保存され、指定したエンドポイントにのみ送信されます。この設定がない限り、データがこの端末から出ることはありません。",
    "aide.api_key_saved": "キーは保存済みです。変更するには新しいキーを入力してください",
    "aide.new_chat": "新しい会話",
    "aide.settings": "設定",
    "aide.empty_chat": "コードについて最初の質問を入力してください。",
}

AIDE_CURATED["ko"] = {
    "config.section_aide": "AIDE",
    "config.section_aide_hint": "어시스턴트 공급자 및 자격 증명",
    "config.aide_provider": "공급자",
    "config.aide_endpoint": "엔드포인트 URL",
    "config.aide_model": "모델",
    "config.aide_api_key": "API 키",
    "config.aide_key_saved": "키가 저장되었습니다. 바꾸려면 새 키를 입력하세요",
    "config.aide_key_missing": "저장된 키 없음",
    "config.aide_send_context": "프로젝트 컨텍스트 첨부(정리됨)",
    "config.aide_hint": "키는 data/pm.data에 저장되며 지정한 엔드포인트로만 전송됩니다. 이 설정이 없으면 어떤 데이터도 이 컴퓨터를 떠나지 않습니다.",
    "aide.api_key_saved": "키가 저장되었습니다. 바꾸려면 새 키를 입력하세요",
    "aide.new_chat": "새 대화",
    "aide.settings": "설정",
    "aide.empty_chat": "코드에 대한 첫 질문을 입력하세요.",
}

AIDE_CURATED["zh"] = {
    "config.section_aide": "AIDE",
    "config.section_aide_hint": "助手服务商与凭据",
    "config.aide_provider": "服务商",
    "config.aide_endpoint": "端点 URL",
    "config.aide_model": "模型",
    "config.aide_api_key": "API 密钥",
    "config.aide_key_saved": "密钥已保存；输入新的密钥可替换",
    "config.aide_key_missing": "尚未保存密钥",
    "config.aide_send_context": "附加项目上下文（已清理）",
    "config.aide_hint": "密钥保存在 data/pm.data 中，只会发送到你填写的端点。没有这项设置，任何数据都不会离开本机。",
    "aide.api_key_saved": "密钥已保存；输入新的密钥可替换",
    "aide.new_chat": "新对话",
    "aide.settings": "设置",
    "aide.empty_chat": "写下你关于代码的第一个问题。",
}

#: Mensajes del fallo de modelo de Copilot (R-6f2a9d17, issues #71 y #77).
#: Se añaden al final para no repetir el mismo par de claves en doce dicts.
_MODEL_ERRORS: Dict[str, Dict[str, str]] = {
    "fr": {
        "aide.model_unavailable": "Le modèle « {model} » n'est pas disponible. Modèles valides : {models}. Choisissez-en un autre dans Réglages → Modèle.",
        "aide.model_unavailable_hint": "Le modèle « {model} » n'est pas disponible pour votre compte. Choisissez un autre modèle valide dans Réglages → Modèle.",
    },
    "de": {
        "aide.model_unavailable": "Das Modell „{model}“ ist nicht verfügbar. Gültige Modelle: {models}. Wählen Sie in Einstellungen → Modell ein anderes.",
        "aide.model_unavailable_hint": "Das Modell „{model}“ ist für Ihr Konto nicht verfügbar. Wählen Sie in den Einstellungen → Modell ein anderes gültiges Modell.",
    },
    "it": {
        "aide.model_unavailable": "Il modello «{model}» non è disponibile. Modelli validi: {models}. Scegline un altro in Impostazioni → Modello.",
        "aide.model_unavailable_hint": "Il modello «{model}» non è disponibile per il tuo account. Scegli un altro modello valido in Impostazioni → Modello.",
    },
    "pt": {
        "aide.model_unavailable": "O modelo «{model}» não está disponível. Modelos válidos: {models}. Escolha outro em Definições → Modelo.",
        "aide.model_unavailable_hint": "O modelo «{model}» não está disponível para a sua conta. Escolha outro modelo válido em Definições → Modelo.",
    },
    "nl": {
        "aide.model_unavailable": "Het model ‘{model}’ is niet beschikbaar. Geldige modellen: {models}. Kies een ander in Instellingen → Model.",
        "aide.model_unavailable_hint": "Het model ‘{model}’ is niet beschikbaar voor je account. Kies een ander geldig model in Instellingen → Model.",
    },
    "pl": {
        "aide.model_unavailable": "Model „{model}” nie jest dostępny. Prawidłowe modele: {models}. Wybierz inny w Ustawieniach → Model.",
        "aide.model_unavailable_hint": "Model „{model}” nie jest dostępny na Twoim koncie. Wybierz inny prawidłowy model w Ustawieniach → Model.",
    },
    "ru": {
        "aide.model_unavailable": "Модель «{model}» недоступна. Допустимые модели: {models}. Выберите другую в «Настройки» → «Модель».",
        "aide.model_unavailable_hint": "Модель «{model}» недоступна для вашей учётной записи. Выберите другую допустимую модель в «Настройки» → «Модель».",
    },
    "tr": {
        "aide.model_unavailable": "«{model}» modeli kullanılamıyor. Geçerli modeller: {models}. Ayarlar → Model bölümünden başka bir model seçin.",
        "aide.model_unavailable_hint": "«{model}» modeli hesabınız için kullanılamıyor. Ayarlar → Model bölümünden geçerli başka bir model seçin.",
    },
    "ar": {
        "aide.model_unavailable": "الطراز «{model}» غير متاح. الطرازات الصالحة: {models}. اختر طرازًا آخر من الإعدادات ← الطراز.",
        "aide.model_unavailable_hint": "الطراز «{model}» غير متاح لحسابك. اختر طرازًا صالحًا آخر من الإعدادات ← الطراز.",
    },
    "ja": {
        "aide.model_unavailable": "モデル「{model}」は利用できません。有効なモデル: {models}。設定 → モデルで別のモデルを選択してください。",
        "aide.model_unavailable_hint": "モデル「{model}」はお使いのアカウントでは利用できません。設定 → モデルで別の有効なモデルを選択してください。",
    },
    "ko": {
        "aide.model_unavailable": "모델 '{model}'을(를) 사용할 수 없습니다. 사용 가능한 모델: {models}. 설정 → 모델에서 다른 모델을 선택하세요.",
        "aide.model_unavailable_hint": "모델 '{model}'을(를) 계정에서 사용할 수 없습니다. 설정 → 모델에서 다른 유효한 모델을 선택하세요.",
    },
    "zh": {
        "aide.model_unavailable": "模型“{model}”不可用。可用模型：{models}。请在“设置 → 模型”中选择其他模型。",
        "aide.model_unavailable_hint": "模型“{model}”在你的账户中不可用。请在“设置 → 模型”中选择其他有效模型。",
    },
}

#: Estados reales de un mensaje de AIDE (R-2e7b9a43). No hay «leído»: el SDK
#: no confirma la lectura, así que no se simula.
_HISTORY_KEYS: Dict[str, Dict[str, str]] = {
    "fr": {"aide.status_sending": "Envoi…", "aide.status_sent": "Envoyé"},
    "de": {"aide.status_sending": "Wird gesendet…", "aide.status_sent": "Gesendet"},
    "it": {"aide.status_sending": "Invio…", "aide.status_sent": "Inviato"},
    "pt": {"aide.status_sending": "A enviar…", "aide.status_sent": "Enviado"},
    "nl": {"aide.status_sending": "Versturen…", "aide.status_sent": "Verzonden"},
    "pl": {"aide.status_sending": "Wysyłanie…", "aide.status_sent": "Wysłano"},
    "ru": {"aide.status_sending": "Отправка…", "aide.status_sent": "Отправлено"},
    "tr": {"aide.status_sending": "Gönderiliyor…", "aide.status_sent": "Gönderildi"},
    "ar": {"aide.status_sending": "جارٍ الإرسال…", "aide.status_sent": "أُرسل"},
    "ja": {"aide.status_sending": "送信中…", "aide.status_sent": "送信済み"},
    "ko": {"aide.status_sending": "보내는 중…", "aide.status_sent": "보냄"},
    "zh": {"aide.status_sending": "正在发送…", "aide.status_sent": "已发送"},
}

for _code, _keys in _HISTORY_KEYS.items():
    AIDE_CURATED.setdefault(_code, {}).update(_keys)


for _code, _keys in _MODEL_ERRORS.items():
    AIDE_CURATED.setdefault(_code, {}).update(_keys)


#: El servicio de routing de Copilot no pudo elegir modelo (issues #79 y #80).
_ROUTING_ERRORS: Dict[str, str] = {
    "fr": "Copilot n'a pas pu choisir de modèle : le service de routage ne répond pas. Choisissez un modèle concret dans Réglages → Modèle (par exemple, gpt-4.1) ou réessayez.",
    "de": "Copilot konnte kein Modell auswählen: Der Routing-Dienst antwortet nicht. Wählen Sie in Einstellungen → Modell ein konkretes Modell (zum Beispiel gpt-4.1) oder versuchen Sie es erneut.",
    "it": "Copilot non è riuscito a scegliere un modello: il servizio di routing non risponde. Scegli un modello concreto in Impostazioni → Modello (ad esempio, gpt-4.1) o riprova.",
    "pt": "O Copilot não conseguiu escolher um modelo: o serviço de routing não responde. Escolha um modelo concreto em Definições → Modelo (por exemplo, gpt-4.1) ou tente novamente.",
    "nl": "Copilot kon geen model kiezen: de routingdienst reageert niet. Kies een concreet model in Instellingen → Model (bijvoorbeeld gpt-4.1) of probeer het opnieuw.",
    "pl": "Copilot nie mógł wybrać modelu: usługa routingu nie odpowiada. Wybierz konkretny model w Ustawieniach → Model (na przykład gpt-4.1) lub spróbuj ponownie.",
    "ru": "Copilot не смог выбрать модель: служба маршрутизации не отвечает. Выберите конкретную модель в «Настройки» → «Модель» (например, gpt-4.1) или повторите попытку.",
    "tr": "Copilot bir model seçemedi: yönlendirme hizmeti yanıt vermiyor. Ayarlar → Model bölümünden somut bir model seçin (örneğin gpt-4.1) veya tekrar deneyin.",
    "ar": "لم يتمكن Copilot من اختيار طراز: خدمة التوجيه لا تستجيب. اختر طرازًا محددًا من الإعدادات ← الطراز (مثل gpt-4.1) أو أعد المحاولة.",
    "ja": "Copilot がモデルを選択できませんでした。ルーティング サービスが応答していません。設定 → モデルで具体的なモデル（例: gpt-4.1）を選ぶか、もう一度お試しください。",
    "ko": "Copilot이 모델을 선택하지 못했습니다. 라우팅 서비스가 응답하지 않습니다. 설정 → 모델에서 구체적인 모델(예: gpt-4.1)을 선택하거나 다시 시도하세요.",
    "zh": "Copilot 无法选择模型：路由服务无响应。请在“设置 → 模型”中选择一个具体模型（例如 gpt-4.1），或重试。",
}

for _code, _text in _ROUTING_ERRORS.items():
    AIDE_CURATED.setdefault(_code, {})["aide.model_routing"] = _text


#: Fallo clasificado por su causa: sesión, plan/cuota o red (issue #85,
#: R-9e4b1d72). El backend devuelve la categoría y la interfaz la traduce.
_ERROR_CATEGORIES: Dict[str, Dict[str, str]] = {
    "fr": {
        "aide.error_auth": "La session n'est pas valide ou a expiré. Reconnectez-vous avec votre compte GitHub et réessayez.",
        "aide.error_plan": "Votre forfait ou votre quota ne permet pas cette requête. Vérifiez l'abonnement ou la limite d'utilisation, puis réessayez.",
        "aide.error_connection": "Impossible de joindre le service. Vérifiez votre connexion réseau et réessayez.",
    },
    "de": {
        "aide.error_auth": "Die Sitzung ist ungültig oder abgelaufen. Melden Sie sich erneut mit Ihrem GitHub-Konto an und versuchen Sie es noch einmal.",
        "aide.error_plan": "Ihr Tarif oder Kontingent erlaubt diese Anfrage nicht. Prüfen Sie das Abonnement oder das Nutzungslimit und versuchen Sie es erneut.",
        "aide.error_connection": "Der Dienst ist nicht erreichbar. Prüfen Sie Ihre Netzwerkverbindung und versuchen Sie es erneut.",
    },
    "it": {
        "aide.error_auth": "La sessione non è valida o è scaduta. Accedi di nuovo con il tuo account GitHub e riprova.",
        "aide.error_plan": "Il tuo piano o la quota non consentono questa richiesta. Controlla l'abbonamento o il limite di utilizzo e riprova.",
        "aide.error_connection": "Impossibile raggiungere il servizio. Controlla la connessione di rete e riprova.",
    },
    "pt": {
        "aide.error_auth": "A sessão não é válida ou expirou. Inicie sessão novamente com a sua conta GitHub e tente outra vez.",
        "aide.error_plan": "O seu plano ou quota não permite este pedido. Verifique a subscrição ou o limite de utilização e tente novamente.",
        "aide.error_connection": "Não foi possível contactar o serviço. Verifique a ligação de rede e tente novamente.",
    },
    "nl": {
        "aide.error_auth": "De sessie is ongeldig of verlopen. Meld je opnieuw aan met je GitHub-account en probeer het nog eens.",
        "aide.error_plan": "Je abonnement of quotum staat dit verzoek niet toe. Controleer het abonnement of de gebruikslimiet en probeer het opnieuw.",
        "aide.error_connection": "De dienst is niet bereikbaar. Controleer je netwerkverbinding en probeer het opnieuw.",
    },
    "pl": {
        "aide.error_auth": "Sesja jest nieprawidłowa lub wygasła. Zaloguj się ponownie na konto GitHub i spróbuj jeszcze raz.",
        "aide.error_plan": "Twój plan lub limit nie pozwala na to żądanie. Sprawdź subskrypcję albo limit użycia i spróbuj ponownie.",
        "aide.error_connection": "Nie można połączyć się z usługą. Sprawdź połączenie sieciowe i spróbuj ponownie.",
    },
    "ru": {
        "aide.error_auth": "Сеанс недействителен или истёк. Войдите снова в учётную запись GitHub и повторите попытку.",
        "aide.error_plan": "Ваш план или квота не позволяют выполнить этот запрос. Проверьте подписку или лимит использования и повторите попытку.",
        "aide.error_connection": "Не удалось связаться с сервисом. Проверьте сетевое подключение и повторите попытку.",
    },
    "tr": {
        "aide.error_auth": "Oturum geçersiz veya süresi dolmuş. GitHub hesabınızla yeniden oturum açıp tekrar deneyin.",
        "aide.error_plan": "Planınız veya kotanız bu isteğe izin vermiyor. Aboneliği ya da kullanım sınırını kontrol edip tekrar deneyin.",
        "aide.error_connection": "Hizmete ulaşılamadı. Ağ bağlantınızı kontrol edip tekrar deneyin.",
    },
    "ar": {
        "aide.error_auth": "الجلسة غير صالحة أو منتهية الصلاحية. سجّل الدخول مجددًا بحساب GitHub ثم أعد المحاولة.",
        "aide.error_plan": "خطتك أو حصتك لا تسمح بهذا الطلب. تحقق من الاشتراك أو حد الاستخدام ثم أعد المحاولة.",
        "aide.error_connection": "تعذّر الوصول إلى الخدمة. تحقق من اتصال الشبكة ثم أعد المحاولة.",
    },
    "ja": {
        "aide.error_auth": "セッションが無効か期限切れです。GitHub アカウントで再度サインインしてから、もう一度お試しください。",
        "aide.error_plan": "プランまたは割り当てがこのリクエストを許可していません。サブスクリプションまたは使用上限を確認して、もう一度お試しください。",
        "aide.error_connection": "サービスに接続できませんでした。ネットワーク接続を確認して、もう一度お試しください。",
    },
    "ko": {
        "aide.error_auth": "세션이 유효하지 않거나 만료되었습니다. GitHub 계정으로 다시 로그인한 뒤 재시도하세요.",
        "aide.error_plan": "요금제 또는 할당량이 이 요청을 허용하지 않습니다. 구독 또는 사용 한도를 확인한 뒤 다시 시도하세요.",
        "aide.error_connection": "서비스에 연결할 수 없습니다. 네트워크 연결을 확인한 뒤 다시 시도하세요.",
    },
    "zh": {
        "aide.error_auth": "会话无效或已过期。请使用 GitHub 账户重新登录后重试。",
        "aide.error_plan": "你的套餐或配额不允许此请求。请检查订阅或使用上限后重试。",
        "aide.error_connection": "无法连接到服务。请检查网络连接后重试。",
    },
}

for _code, _keys in _ERROR_CATEGORIES.items():
    AIDE_CURATED.setdefault(_code, {}).update(_keys)
