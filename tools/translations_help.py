# -*- coding: utf-8 -*-
"""Traducciones curadas de los temas de ayuda (R-1a7c6d94, issue #22).

Viven aparte por la misma razón que ``translations_aide``: son textos largos de
una sola página y ``tools/translations_curated.py`` ya es enorme. El generador
importa ``HELP_CURATED`` y lo trata igual que ``CURATED``.
"""

from __future__ import annotations

from typing import Dict

HELP_CURATED: Dict[str, Dict[str, str]] = {}

HELP_CURATED["fr"] = {
    "help.topics.interface.title": "Parcourir l'interface",
    "help.topics.interface.body": "La barre latérale regroupe les pages : Créer, Compiler, Paramètres, MoonFix, Rapports, Aide, AIDE et À propos ; le bouton de l'en-tête la réduit à des icônes. Chaque page s'ouvre avec sa barre d'actions : le titre à gauche et les boutons qui agissent sur la sélection à droite. En haut, la barre de titre déplace la fenêtre et, par un triple geste, passe en plein écran ; en bas, la barre d'état indique la progression et les erreurs.",
    "help.topics.artifacts.title": "Ce que contient un projet",
    "help.topics.artifacts.body": "Chaque projet démarre avec details.xml (éditeur, application, version et auteur), version.res (numéro de version), autorun et autorun.bat (lanceurs), .storedetail (état de l'éditeur), updater.py (mise à jour du projet), config/settings.json (options d'exécution) et un marqueur .container dans chaque sous-dossier. La compilation ajoute le paquet .iflapp, le binaire blindé .blindkpkg et, si vous le demandez, l'installeur .run.",
    "help.topics.naming.title": "Noms canoniques et plateformes",
    "help.topics.naming.body": "Chaque artefact public se nomme éditeur.application.vX.x[.z]-AA.MM-HH.MM-Plateforme. L'éditeur garde ses majuscules, le nom de l'application passe en minuscules et la date est celle du conditionnement. Il n'existe que trois plateformes : Danenone pour Linux, Knosthalij pour Windows et AlphaCube pour plusieurs ; les alias Linux et Windows sont normalisés. Un dossier qui ne suit pas le modèle est rejeté.",
    "help.topics.sandbox.title": "Compiler dans un environnement isolé",
    "help.topics.sandbox.body": "Chaque projet compile dans son propre environnement sous build/pm-sandbox : un environnement virtuel est créé, les dépendances du projet et du compilateur sont installées et la compilation s'exécute à part. La carte Paramètres → Réseau choisit entre « sans restriction », qui autorise les téléchargements, et « usage mesuré », qui compile avec le moteur intégré. Si l'environnement échoue, le moteur intégré prend le relais.",
    "help.topics.cli.title": "Travailler sans la fenêtre",
    "help.topics.cli.body": "Les commandes du terminal n'ouvrent jamais l'interface et fonctionnent même avec une fenêtre ouverte : --list-compilers, --list-hardening, --list-fonts, --inspect avec le chemin d'un paquet, --create et --compile. Créer un projet exige --force pour écraser un projet existant. Sur une machine sans écran, --tui ouvre l'application en mode texte. Toutes les commandes acceptent --help.",
}

HELP_CURATED["de"] = {
    "help.topics.interface.title": "Die Oberfläche kennenlernen",
    "help.topics.interface.body": "Die Seitenleiste bündelt die Seiten: Erstellen, Kompilieren, Einstellungen, MoonFix, Berichte, Hilfe, AIDE und Über; die Schaltfläche in der Kopfzeile blendet sie auf Symbole zusammen. Jede Seite öffnet mit ihrer eigenen Aktionsleiste: Titel links und die Schaltflächen für die Auswahl rechts. Oben verschiebt die Titelleiste das Fenster und wechselt mit einer Dreifachgeste in den Vollbildmodus; unten meldet die Statusleiste Fortschritt und Fehler.",
    "help.topics.artifacts.title": "Was ein Projekt enthält",
    "help.topics.artifacts.body": "Jedes Projekt startet mit details.xml (Herausgeber, Anwendung, Version und Autor), version.res (Versionsnummer), autorun und autorun.bat (Starter), .storedetail (Editorzustand), updater.py (Projektaktualisierung), config/settings.json (Laufzeitoptionen) und einer .container-Markierung in jedem Unterordner. Beim Kompilieren entstehen das Paket .iflapp, die gehärtete Binärdatei .blindkpkg und, auf Wunsch, der Installer .run.",
    "help.topics.naming.title": "Kanonische Namen und Plattformen",
    "help.topics.naming.body": "Jedes öffentliche Artefakt heißt herausgeber.anwendung.vX.x[.z]-JJ.MM-HH.MM-Plattform. Der Herausgeber behält seine Großschreibung, der Anwendungsname wird kleingeschrieben und das Datum ist das der Paketierung. Es gibt nur drei Plattformen: Danenone für Linux, Knosthalij für Windows und AlphaCube für mehrere; die Aliasse Linux und Windows werden normalisiert. Ein Ordner, der dem Muster nicht folgt, wird abgelehnt.",
    "help.topics.sandbox.title": "Kompilieren in einer isolierten Umgebung",
    "help.topics.sandbox.body": "Jedes Projekt kompiliert in seiner eigenen Umgebung unter build/pm-sandbox: Eine virtuelle Umgebung wird angelegt, die Abhängigkeiten von Projekt und Compiler werden installiert und der Bau läuft getrennt. Die Karte Einstellungen → Netzwerk wählt zwischen „ohne Einschränkung“, das Downloads erlaubt, und „gemessene Nutzung“, das mit der eingebetteten Engine baut. Scheitert die Umgebung, übernimmt die eingebettete Engine.",
    "help.topics.cli.title": "Arbeiten ohne Fenster",
    "help.topics.cli.body": "Terminalbefehle öffnen die Oberfläche nie und funktionieren auch bei offenem Fenster: --list-compilers, --list-hardening, --list-fonts, --inspect mit dem Pfad zu einem Paket, --create und --compile. Zum Erstellen eines Projekts ist --force nötig, um ein vorhandenes zu überschreiben. Auf einem Rechner ohne Bildschirm öffnet --tui die Anwendung im Textmodus. Alle Befehle akzeptieren --help.",
}

HELP_CURATED["it"] = {
    "help.topics.interface.title": "Orientarsi nell'interfaccia",
    "help.topics.interface.body": "La barra laterale raggruppa le pagine: Crea, Compila, Impostazioni, MoonFix, Rapporti, Aiuto, AIDE e Informazioni; il pulsante dell'intestazione la riduce a icone. Ogni pagina si apre con la sua barra delle azioni: il titolo a sinistra e i pulsanti che agiscono sulla selezione a destra. In alto la barra del titolo sposta la finestra e, con un triplo gesto, passa a schermo intero; in basso la barra di stato riporta avanzamento ed errori.",
    "help.topics.artifacts.title": "Cosa contiene un progetto",
    "help.topics.artifacts.body": "Ogni progetto nasce con details.xml (editore, applicazione, versione e autore), version.res (numero di versione), autorun e autorun.bat (avviatori), .storedetail (stato dell'editor), updater.py (aggiornamento del progetto), config/settings.json (opzioni di esecuzione) e un marcatore .container in ogni sottocartella. La compilazione aggiunge il pacchetto .iflapp, il binario blindato .blindkpkg e, se richiesto, l'installer .run.",
    "help.topics.naming.title": "Nomi canonici e piattaforme",
    "help.topics.naming.body": "Ogni artefatto pubblico si chiama editore.applicazione.vX.x[.z]-AA.MM-OO.MM-Piattaforma. L'editore mantiene le maiuscole, il nome dell'applicazione passa in minuscolo e la data è quella del confezionamento. Esistono solo tre piattaforme: Danenone per Linux, Knosthalij per Windows e AlphaCube per più sistemi; gli alias Linux e Windows vengono normalizzati. Una cartella che non segue lo schema viene rifiutata.",
    "help.topics.sandbox.title": "Compilare in un ambiente isolato",
    "help.topics.sandbox.body": "Ogni progetto compila nel proprio ambiente sotto build/pm-sandbox: si crea un ambiente virtuale, si installano le dipendenze del progetto e del compilatore e la build avviene separatamente. La scheda Impostazioni → Rete sceglie tra «senza restrizioni», che consente i download, e «uso misurato», che compila con il motore integrato. Se l'ambiente fallisce, subentra il motore integrato.",
    "help.topics.cli.title": "Lavorare senza finestra",
    "help.topics.cli.body": "I comandi da terminale non aprono mai l'interfaccia e funzionano anche con una finestra aperta: --list-compilers, --list-hardening, --list-fonts, --inspect con il percorso di un pacchetto, --create e --compile. Per creare un progetto serve --force per sovrascrivere uno esistente. Su una macchina senza schermo, --tui apre l'applicazione in modalità testo. Tutti i comandi accettano --help.",
}

HELP_CURATED["pt"] = {
    "help.topics.interface.title": "Conhecer a interface",
    "help.topics.interface.body": "A barra lateral reúne as páginas: Criar, Compilar, Configurações, MoonFix, Relatórios, Ajuda, AIDE e Sobre; o botão do cabeçalho reduz a barra a ícones. Cada página abre com a sua barra de ações: o título à esquerda e os botões que atuam sobre a seleção à direita. Em cima, a barra de título move a janela e, com um gesto triplo, entra em ecrã inteiro; em baixo, a barra de estado informa o progresso e os erros.",
    "help.topics.artifacts.title": "O que contém um projeto",
    "help.topics.artifacts.body": "Cada projeto nasce com details.xml (editor, aplicação, versão e autor), version.res (número de versão), autorun e autorun.bat (lançadores), .storedetail (estado do editor), updater.py (atualização do projeto), config/settings.json (opções de execução) e um marcador .container em cada subpasta. A compilação acrescenta o pacote .iflapp, o binário blindado .blindkpkg e, se o pedir, o instalador .run.",
    "help.topics.naming.title": "Nomes canónicos e plataformas",
    "help.topics.naming.body": "Todo o artefacto público chama-se editor.aplicacao.vX.x[.z]-AA.MM-HH.MM-Plataforma. O editor conserva as maiúsculas, o nome da aplicação passa a minúsculas e a data é a da empacotagem. Só existem três plataformas: Danenone para Linux, Knosthalij para Windows e AlphaCube para várias; os alias Linux e Windows são normalizados. Uma pasta que não siga o padrão é rejeitada.",
    "help.topics.sandbox.title": "Compilar num ambiente isolado",
    "help.topics.sandbox.body": "Cada projeto compila no seu próprio ambiente dentro de build/pm-sandbox: cria-se um ambiente virtual, instalam-se as dependências do projeto e do compilador e a compilação corre em separado. O cartão Configurações → Rede escolhe entre «sem restrição», que permite transferências, e «uso medido», que compila com o motor incorporado. Se o ambiente falhar, o motor incorporado assume.",
    "help.topics.cli.title": "Trabalhar sem janela",
    "help.topics.cli.body": "Os comandos de terminal nunca abrem a interface e continuam a funcionar com uma janela aberta: --list-compilers, --list-hardening, --list-fonts, --inspect com o caminho de um pacote, --create e --compile. Criar um projeto exige --force para substituir um existente. Num computador sem ecrã, --tui abre a aplicação em modo texto. Todos os comandos aceitam --help.",
}

HELP_CURATED["nl"] = {
    "help.topics.interface.title": "De interface leren kennen",
    "help.topics.interface.body": "De zijbalk groepeert de pagina's: Aanmaken, Compileren, Instellingen, MoonFix, Rapporten, Help, AIDE en Over; de knop in de koptekst klapt hem in tot pictogrammen. Elke pagina opent met een eigen actiebalk: de titel links en de knoppen die op de selectie werken rechts. Boven verplaatst de titelbalk het venster en gaat met een drievoudige beweging naar volledig scherm; onder meldt de statusbalk voortgang en fouten.",
    "help.topics.artifacts.title": "Wat een project bevat",
    "help.topics.artifacts.body": "Elk project begint met details.xml (uitgever, toepassing, versie en auteur), version.res (versienummer), autorun en autorun.bat (starters), .storedetail (toestand van de editor), updater.py (bijwerken van het project), config/settings.json (uitvoeropties) en een .container-markering in elke submap. Bij het compileren komen het pakket .iflapp, het geharde binaire bestand .blindkpkg en, op verzoek, de installer .run.",
    "help.topics.naming.title": "Canonieke namen en platformen",
    "help.topics.naming.body": "Elk openbaar artefact heet uitgever.toepassing.vX.x[.z]-JJ.MM-UU.MM-Platform. De uitgever behoudt zijn hoofdletters, de naam van de toepassing wordt kleine letters en de datum is die van het verpakken. Er bestaan maar drie platformen: Danenone voor Linux, Knosthalij voor Windows en AlphaCube voor meerdere; de aliassen Linux en Windows worden genormaliseerd. Een map die niet aan het patroon voldoet, wordt geweigerd.",
    "help.topics.sandbox.title": "Compileren in een geïsoleerde omgeving",
    "help.topics.sandbox.body": "Elk project compileert in zijn eigen omgeving onder build/pm-sandbox: er wordt een virtuele omgeving gemaakt, de afhankelijkheden van project en compiler worden geïnstalleerd en de build loopt apart. De kaart Instellingen → Netwerk kiest tussen ‘geen beperking’, dat downloads toestaat, en ‘gemeten gebruik’, dat met de ingebouwde engine bouwt. Mislukt de omgeving, dan neemt de ingebouwde engine het over.",
    "help.topics.cli.title": "Werken zonder venster",
    "help.topics.cli.body": "Terminalopdrachten openen nooit de interface en blijven werken terwijl een venster open is: --list-compilers, --list-hardening, --list-fonts, --inspect met het pad naar een pakket, --create en --compile. Voor het aanmaken van een project is --force nodig om een bestaand project te overschrijven. Op een machine zonder scherm opent --tui de toepassing in tekstmodus. Alle opdrachten accepteren --help.",
}

HELP_CURATED["pl"] = {
    "help.topics.interface.title": "Poznanie interfejsu",
    "help.topics.interface.body": "Pasek boczny grupuje strony: Utwórz, Kompiluj, Ustawienia, MoonFix, Raporty, Pomoc, AIDE i Informacje; przycisk w nagłówku zwija go do ikon. Każda strona otwiera się własnym paskiem akcji: tytuł po lewej, a przyciski działające na zaznaczeniu po prawej. U góry pasek tytułu przesuwa okno i potrójnym gestem przechodzi na pełny ekran; u dołu pasek stanu pokazuje postęp i błędy.",
    "help.topics.artifacts.title": "Co zawiera projekt",
    "help.topics.artifacts.body": "Każdy projekt powstaje z details.xml (wydawca, aplikacja, wersja i autor), version.res (numer wersji), autorun i autorun.bat (programy startowe), .storedetail (stan edytora), updater.py (aktualizator projektu), config/settings.json (opcje uruchomienia) i znacznikiem .container w każdym podfolderze. Kompilacja dodaje pakiet .iflapp, utwardzony plik binarny .blindkpkg i, na żądanie, instalator .run.",
    "help.topics.naming.title": "Nazwy kanoniczne i platformy",
    "help.topics.naming.body": "Każdy publiczny artefakt nazywa się wydawca.aplikacja.vX.x[.z]-RR.MM-GG.MM-Platforma. Wydawca zachowuje wielkie litery, nazwa aplikacji przechodzi na małe litery, a data to data pakowania. Istnieją tylko trzy platformy: Danenone dla Linuksa, Knosthalij dla Windows i AlphaCube dla wielu; aliasy Linux i Windows są normalizowane. Folder niezgodny ze wzorcem jest odrzucany.",
    "help.topics.sandbox.title": "Kompilacja w izolowanym środowisku",
    "help.topics.sandbox.body": "Każdy projekt kompiluje się we własnym środowisku pod build/pm-sandbox: tworzone jest środowisko wirtualne, instalowane są zależności projektu i kompilatora, a budowa przebiega osobno. Karta Ustawienia → Sieć wybiera między „bez ograniczeń”, które pozwala na pobieranie, a „użyciem mierzonym”, które kompiluje wbudowanym silnikiem. Jeśli środowisko zawiedzie, przejmuje je wbudowany silnik.",
    "help.topics.cli.title": "Praca bez okna",
    "help.topics.cli.body": "Polecenia terminala nigdy nie otwierają interfejsu i działają także przy otwartym oknie: --list-compilers, --list-hardening, --list-fonts, --inspect ze ścieżką pakietu, --create i --compile. Utworzenie projektu wymaga --force, aby nadpisać istniejący. Na maszynie bez ekranu --tui otwiera aplikację w trybie tekstowym. Wszystkie polecenia przyjmują --help.",
}

HELP_CURATED["tr"] = {
    "help.topics.interface.title": "Arayüzü tanıma",
    "help.topics.interface.body": "Kenar çubuğu sayfaları toplar: Oluştur, Derle, Ayarlar, MoonFix, Raporlar, Yardım, AIDE ve Hakkında; başlıktaki düğme çubuğu simgelere daraltır. Her sayfa kendi eylem çubuğuyla açılır: solda başlık, sağda seçim üzerinde çalışan düğmeler. Üstte başlık çubuğu pencereyi taşır ve üçlü hareketle tam ekrana geçer; altta durum çubuğu ilerlemeyi ve hataları bildirir.",
    "help.topics.artifacts.title": "Bir proje neler içerir",
    "help.topics.artifacts.body": "Her proje details.xml (yayıncı, uygulama, sürüm ve yazar), version.res (sürüm numarası), autorun ve autorun.bat (başlatıcılar), .storedetail (düzenleyici durumu), updater.py (proje güncelleyici), config/settings.json (çalışma seçenekleri) ve her alt klasörde bir .container işaretiyle doğar. Derleme; .iflapp paketini, sağlamlaştırılmış .blindkpkg ikili dosyasını ve isterseniz .run kurucusunu ekler.",
    "help.topics.naming.title": "Kurallı adlar ve platformlar",
    "help.topics.naming.body": "Her genel artefakt yayinci.uygulama.vX.x[.z]-YY.AA-SS.DD-Platform adını taşır. Yayıncı büyük harflerini korur, uygulama adı küçük harfe döner ve tarih paketleme tarihidir. Yalnızca üç platform vardır: Linux için Danenone, Windows için Knosthalij ve birkaçı için AlphaCube; Linux ve Windows takma adları normalleştirilir. Kalıba uymayan klasör reddedilir.",
    "help.topics.sandbox.title": "Yalıtılmış ortamda derleme",
    "help.topics.sandbox.body": "Her proje build/pm-sandbox altında kendi ortamında derlenir: bir sanal ortam oluşturulur, proje ve derleyici bağımlılıkları kurulur ve derleme ayrı yürür. Ayarlar → Ağ kartı, indirmelere izin veren «kısıtlama yok» ile gömülü motorla derleyen «ölçülü kullanım» arasında seçim yapar. Ortam başarısız olursa gömülü motor devreye girer.",
    "help.topics.cli.title": "Pencere olmadan çalışma",
    "help.topics.cli.body": "Uçbirim komutları arayüzü asla açmaz ve pencere açıkken de çalışır: --list-compilers, --list-hardening, --list-fonts, bir paketin yoluyla --inspect, --create ve --compile. Proje oluşturmak, var olanın üzerine yazmak için --force gerektirir. Ekransız bir makinede --tui uygulamayı metin modunda açar. Tüm komutlar --help kabul eder.",
}

HELP_CURATED["ru"] = {
    "help.topics.interface.title": "Знакомство с интерфейсом",
    "help.topics.interface.body": "Боковая панель объединяет страницы: Создать, Сборка, Настройки, MoonFix, Отчёты, Справка, AIDE и О программе; кнопка в заголовке сворачивает её до значков. Каждая страница открывается своей панелью действий: заголовок слева и кнопки для выделенного справа. Сверху заголовок окна перемещает его и тройным жестом включает полный экран; снизу строка состояния сообщает о ходе работы и ошибках.",
    "help.topics.artifacts.title": "Что содержит проект",
    "help.topics.artifacts.body": "Каждый проект создаётся с details.xml (издатель, приложение, версия и автор), version.res (номер версии), autorun и autorun.bat (запускатели), .storedetail (состояние редактора), updater.py (обновление проекта), config/settings.json (параметры запуска) и маркером .container в каждой подпапке. Сборка добавляет пакет .iflapp, защищённый двоичный файл .blindkpkg и, по запросу, установщик .run.",
    "help.topics.naming.title": "Канонические имена и платформы",
    "help.topics.naming.body": "Каждый публичный артефакт называется издатель.приложение.vX.x[.z]-ГГ.ММ-ЧЧ.ММ-Платформа. Издатель сохраняет регистр, имя приложения переводится в нижний регистр, а дата — дата упаковки. Существуют только три платформы: Danenone для Linux, Knosthalij для Windows и AlphaCube для нескольких; псевдонимы Linux и Windows нормализуются. Папка, не следующая шаблону, отклоняется.",
    "help.topics.sandbox.title": "Сборка в изолированной среде",
    "help.topics.sandbox.body": "Каждый проект собирается в своей среде внутри build/pm-sandbox: создаётся виртуальное окружение, устанавливаются зависимости проекта и компилятора, а сборка идёт отдельно. Карточка Настройки → Сеть выбирает между «без ограничений», что разрешает загрузки, и «измеряемым использованием», которое собирает встроенным движком. Если среда не работает, используется встроенный движок.",
    "help.topics.cli.title": "Работа без окна",
    "help.topics.cli.body": "Команды терминала никогда не открывают интерфейс и работают при открытом окне: --list-compilers, --list-hardening, --list-fonts, --inspect с путём к пакету, --create и --compile. Для создания проекта нужен --force, чтобы перезаписать существующий. На машине без экрана --tui открывает приложение в текстовом режиме. Все команды принимают --help.",
}

HELP_CURATED["ja"] = {
    "help.topics.interface.title": "画面の見かた",
    "help.topics.interface.body": "サイドバーにはページが並びます。作成、ビルド、設定、MoonFix、レポート、ヘルプ、AIDE、情報の順で、見出しのボタンでアイコンだけに折りたためます。各ページは上部のアクションバーで始まり、左にタイトル、右に選択項目を操作するボタンがあります。上部のタイトルバーでウィンドウを移動でき、3回の操作で全画面になります。下部のステータスバーは進捗とエラーを知らせます。",
    "help.topics.artifacts.title": "プロジェクトの中身",
    "help.topics.artifacts.body": "プロジェクトには details.xml（発行元、アプリ名、バージョン、作者）、version.res（バージョン番号）、autorun と autorun.bat（起動用）、.storedetail（エディターの状態）、updater.py（プロジェクトの更新）、config/settings.json（実行オプション）があり、各サブフォルダーに .container の目印が付きます。ビルドすると .iflapp パッケージ、保護された .blindkpkg バイナリ、希望すれば .run インストーラーが加わります。",
    "help.topics.naming.title": "正式な名前とプラットフォーム",
    "help.topics.naming.body": "公開する成果物はすべて 発行元.アプリ名.vX.x[.z]-YY.MM-HH.MM-プラットフォーム という名前になります。発行元は大文字を保ち、アプリ名は小文字になり、日付はパッケージ化した日です。プラットフォームは3つだけで、Linux は Danenone、Windows は Knosthalij、複数対応は AlphaCube です。Linux と Windows という別名は正規化されます。この形に合わないフォルダーは拒否されます。",
    "help.topics.sandbox.title": "隔離された環境でのビルド",
    "help.topics.sandbox.body": "各プロジェクトは build/pm-sandbox の下の専用環境でビルドされます。仮想環境を作り、プロジェクトとコンパイラーの依存関係を入れ、別々にビルドします。設定 → ネットワークのカードで、ダウンロードを許す「制限なし」と、内蔵エンジンでビルドする「従量制」を選べます。環境の準備に失敗した場合は内蔵エンジンを使います。",
    "help.topics.cli.title": "ウィンドウなしでの作業",
    "help.topics.cli.body": "端末のコマンドは画面を開かず、ウィンドウを開いたままでも動きます。--list-compilers、--list-hardening、--list-fonts、パッケージのパスを渡す --inspect、--create、--compile があります。プロジェクトの作成で既存のものを上書きするには --force が必要です。画面のない環境では --tui でテキストモードで起動します。どのコマンドも --help を受け付けます。",
}

HELP_CURATED["ko"] = {
    "help.topics.interface.title": "인터페이스 살펴보기",
    "help.topics.interface.body": "사이드바에는 페이지가 모여 있습니다. 만들기, 빌드, 설정, MoonFix, 보고서, 도움말, AIDE, 정보 순이며 헤더의 버튼으로 아이콘만 남게 접을 수 있습니다. 각 페이지는 위쪽의 작업 표시줄로 시작하며 왼쪽에 제목, 오른쪽에 선택 항목에 적용되는 버튼이 있습니다. 위쪽 제목 표시줄로 창을 옮기고 세 번의 동작으로 전체 화면이 되며, 아래쪽 상태 표시줄은 진행 상황과 오류를 알려 줍니다.",
    "help.topics.artifacts.title": "프로젝트에 들어 있는 것",
    "help.topics.artifacts.body": "프로젝트에는 details.xml(게시자, 앱 이름, 버전, 작성자), version.res(버전 번호), autorun과 autorun.bat(실행 파일), .storedetail(편집기 상태), updater.py(프로젝트 업데이터), config/settings.json(실행 옵션)이 있고 각 하위 폴더에 .container 표시가 있습니다. 빌드하면 .iflapp 패키지, 보호된 .blindkpkg 바이너리, 원하면 .run 설치 파일이 추가됩니다.",
    "help.topics.naming.title": "정식 이름과 플랫폼",
    "help.topics.naming.body": "공개 산출물의 이름은 게시자.앱이름.vX.x[.z]-YY.MM-HH.MM-플랫폼 형식입니다. 게시자는 대소문자를 유지하고 앱 이름은 소문자가 되며 날짜는 패키징한 날짜입니다. 플랫폼은 세 가지뿐입니다. Linux는 Danenone, Windows는 Knosthalij, 여러 플랫폼은 AlphaCube입니다. Linux와 Windows라는 별칭은 정규화됩니다. 이 형식을 따르지 않는 폴더는 거부됩니다.",
    "help.topics.sandbox.title": "격리된 환경에서 빌드하기",
    "help.topics.sandbox.body": "각 프로젝트는 build/pm-sandbox 아래의 전용 환경에서 빌드됩니다. 가상 환경을 만들고 프로젝트와 컴파일러의 의존성을 설치한 뒤 따로 빌드합니다. 설정 → 네트워크 카드에서 다운로드를 허용하는 '제한 없음'과 내장 엔진으로 빌드하는 '종량제' 중에서 고릅니다. 환경 준비에 실패하면 내장 엔진을 사용합니다.",
    "help.topics.cli.title": "창 없이 작업하기",
    "help.topics.cli.body": "터미널 명령은 화면을 열지 않으며 창이 열려 있어도 동작합니다. --list-compilers, --list-hardening, --list-fonts, 패키지 경로를 주는 --inspect, --create, --compile이 있습니다. 기존 프로젝트를 덮어쓰려면 --create에 --force가 필요합니다. 화면이 없는 환경에서는 --tui가 텍스트 모드로 실행합니다. 모든 명령은 --help를 받습니다.",
}

HELP_CURATED["zh"] = {
    "help.topics.interface.title": "认识界面",
    "help.topics.interface.body": "侧边栏集中了各个页面：创建、编译、设置、MoonFix、报告、帮助、AIDE 和关于；标题栏按钮可把它折叠成图标。每个页面都有顶部的操作栏：左侧是标题，右侧是对选中项生效的按钮。上方标题栏可移动窗口，三次手势进入全屏；下方状态栏显示进度和错误。",
    "help.topics.artifacts.title": "项目包含什么",
    "help.topics.artifacts.body": "每个项目都有 details.xml（发布者、应用、版本和作者）、version.res（版本号）、autorun 与 autorun.bat（启动器）、.storedetail（编辑器状态）、updater.py（项目更新器）、config/settings.json（运行选项），每个子文件夹还有一个 .container 标记。编译后会生成 .iflapp 包、加固后的 .blindkpkg 二进制文件，如需还会有 .run 安装程序。",
    "help.topics.naming.title": "规范名称与平台",
    "help.topics.naming.body": "所有公开产物的名称都是 发布者.应用.vX.x[.z]-YY.MM-HH.MM-平台。发布者保留大小写，应用名改为小写，日期是打包日期。平台只有三个：Linux 用 Danenone，Windows 用 Knosthalij，多平台用 AlphaCube；Linux 和 Windows 别名会被规范化。不符合该格式的文件夹会被拒绝。",
    "help.topics.sandbox.title": "在隔离环境中编译",
    "help.topics.sandbox.body": "每个项目都在 build/pm-sandbox 下的独立环境中编译：先创建虚拟环境，安装项目和编译器的依赖，然后单独构建。设置 → 网络卡片可选择允许下载的“无限制”或使用内置引擎构建的“按量使用”。如果环境准备失败，就改用内置引擎。",
    "help.topics.cli.title": "不用窗口工作",
    "help.topics.cli.body": "终端命令不会打开界面，窗口开着时也能用：--list-compilers、--list-hardening、--list-fonts、带包路径的 --inspect、--create 和 --compile。创建项目时用 --force 覆盖已有项目。没有屏幕的机器上，--tui 以文本模式启动。所有命令都接受 --help。",
}

HELP_CURATED["ar"] = {
    "help.topics.interface.title": "التعرّف على الواجهة",
    "help.topics.interface.body": "يجمع الشريط الجانبي الصفحات: إنشاء، بناء، إعدادات، MoonFix، تقارير، مساعدة، AIDE وحول؛ وزر الترويسة يطويه إلى أيقونات. تبدأ كل صفحة بشريط إجراءاتها: العنوان على اليسار والأزرار التي تعمل على التحديد على اليمين. في الأعلى ينقل شريط العنوان النافذة ويدخل ملء الشاشة بثلاث حركات؛ وفي الأسفل يعرض شريط الحالة التقدّم والأخطاء.",
    "help.topics.artifacts.title": "ماذا يحتوي المشروع",
    "help.topics.artifacts.body": "يبدأ كل مشروع بملف details.xml (الناشر والتطبيق والإصدار والمؤلف)، وversion.res (رقم الإصدار)، وautorun وautorun.bat (المشغّلات)، و.storedetail (حالة المحرر)، وupdater.py (محدّث المشروع)، وconfig/settings.json (خيارات التشغيل)، وعلامة .container في كل مجلد فرعي. ويضيف البناء حزمة .iflapp والملف الثنائي المحصّن .blindkpkg، وعند الطلب مثبّت .run.",
    "help.topics.naming.title": "الأسماء المعتمدة والمنصات",
    "help.topics.naming.body": "يُسمّى كل أثر عام ناشر.تطبيق.vX.x[.z]-YY.MM-HH.MM-المنصة. يحتفظ الناشر بحروفه الكبيرة، ويصبح اسم التطبيق بحروف صغيرة، والتاريخ هو تاريخ التغليف. لا توجد إلا ثلاث منصات: Danenone لنظام Linux وKnosthalij لنظام Windows وAlphaCube لعدة أنظمة؛ ويُعاد ضبط الاسمين البديلين Linux وWindows. يُرفض أي مجلد لا يتبع هذا النمط.",
    "help.topics.sandbox.title": "البناء في بيئة معزولة",
    "help.topics.sandbox.body": "يُبنى كل مشروع في بيئته الخاصة داخل build/pm-sandbox: تُنشأ بيئة افتراضية، وتُثبَّت تبعيات المشروع والمترجم، ويجري البناء منفصلاً. تختار بطاقة الإعدادات ← الشبكة بين «بلا قيود» الذي يسمح بالتنزيل، و«استخدام مقيس» الذي يبني بالمحرك المدمج. وإذا فشلت البيئة يحل المحرك المدمج مكانها.",
    "help.topics.cli.title": "العمل بلا نافذة",
    "help.topics.cli.body": "أوامر الطرفية لا تفتح الواجهة أبداً وتعمل حتى مع نافذة مفتوحة: ‏--list-compilers و--list-hardening و--list-fonts و--inspect مع مسار حزمة و--create و--compile. ويتطلب إنشاء مشروع الخيار --force لاستبدال مشروع قائم. وعلى جهاز بلا شاشة يفتح --tui التطبيق في وضع النص. وكل الأوامر تقبل --help.",
}

# Ciclo 166 (issue #89): índice, actualizaciones y glosario.
HELP_CURATED["fr"].update({
    "help.index": "Sommaire",
    "help.topics.updates.title": "Mises à jour et correctifs",
    "help.topics.updates.body": "PackageMaker vérifie toutes les six heures si main a de nouveaux commits ; l'avis apparaît dans la barre d'état et rien n'est téléchargé automatiquement. Sur une installation git, le correctif s'applique depuis l'avis avec fetch et merge --ff-only, jamais force ni rebase, et le commit précédent est conservé pour pouvoir revenir en arrière. Si l'arbre a des changements locaux, si la branche n'est pas main ou si le dossier n'est pas un dépôt, rien n'est touché. En mode réseau « usage mesuré », la vérification est ignorée et les mises à jour restent à la charge de l'utilisateur.",
    "help.topics.glossary.title": "Glossaire",
    "help.topics.glossary.body": "Éditeur : signature du paquet, qui garde ses majuscules. Application : nom de l'application, toujours en minuscules. Plateforme : suffixe du nom qui indique la cible (Danenone, Knosthalij ou AlphaCube). Version : numéro vX.x[.z] avec l'estampille AA.MM-HH.MM du conditionnement. Paquet : conteneur .iflapp avec en-tête, icône, détails et signature. Moteur : backend qui transforme le projet en binaire (Nuitka, PyInstaller, zipapp, cx_Freeze ou PyOxidizer). Environnement isolé : dossier build/pm-sandbox avec un environnement virtuel par backend. Blindage : couches strip, upx, somme de contrôle, signature HMAC-SHA256 et intégrité. Correctif : nouveau commit de main annoncé puis appliqué sans téléchargement. Extension : addon avec manifeste YAML qui ajoute une page ou une fonction.",
})

HELP_CURATED["de"].update({
    "help.index": "Übersicht",
    "help.topics.updates.title": "Aktualisierungen und Patches",
    "help.topics.updates.body": "PackageMaker prüft alle sechs Stunden, ob main neue Commits hat; der Hinweis erscheint in der Statusleiste und es wird nichts von selbst heruntergeladen. Bei einer git-Installation wird der Patch aus dem Hinweis mit fetch und merge --ff-only angewendet, nie mit force oder rebase, und der vorige Commit bleibt für ein Zurück erhalten. Bei lokalen Änderungen, einem anderen Branch als main oder ohne Repository wird nichts angefasst. Im Netzmodus „gemessene Nutzung“ entfällt die Prüfung und die Aktualisierung bleibt dem Benutzer überlassen.",
    "help.topics.glossary.title": "Glossar",
    "help.topics.glossary.body": "Herausgeber: Signatur des Pakets, behält die Großschreibung. App: Name der Anwendung, immer klein geschrieben. Plattform: Namensendung für das Ziel (Danenone, Knosthalij oder AlphaCube). Version: Nummer vX.x[.z] mit dem Stempel JJ.MM-HH.MM der Paketierung. Paket: .iflapp-Container mit Kopf, Symbol, Details und Signatur. Engine: Backend, das das Projekt in eine Binärdatei übersetzt (Nuitka, PyInstaller, zipapp, cx_Freeze oder PyOxidizer). Isolierte Umgebung: Ordner build/pm-sandbox mit einer virtuellen Umgebung je Backend. Härtung: Schichten aus strip, upx, Prüfsumme, HMAC-SHA256-Signatur und Integrität. Patch: neuer Commit auf main, der gemeldet und ohne Downloads angewendet wird. Addon: Erweiterung mit YAML-Manifest, die eine Seite oder eine Funktion hinzufügt.",
})

HELP_CURATED["it"].update({
    "help.index": "Indice",
    "help.topics.updates.title": "Aggiornamenti e patch",
    "help.topics.updates.body": "PackageMaker controlla ogni sei ore se main ha nuovi commit; l'avviso compare nella barra di stato e non scarica nulla da solo. Con un'installazione git la patch si applica dall'avviso con fetch e merge --ff-only, mai force né rebase, e il commit precedente resta per poter tornare indietro. Se l'albero ha modifiche locali, il ramo non è main o la cartella non è un repository, non si tocca nulla. In modalità rete «uso misurato» il controllo viene saltato e gli aggiornamenti restano all'utente.",
    "help.topics.glossary.title": "Glossario",
    "help.topics.glossary.body": "Publisher: firma del pacchetto, conserva le maiuscole. App: nome dell'applicazione, sempre in minuscolo. Piattaforma: suffisso del nome che indica la destinazione (Danenone, Knosthalij o AlphaCube). Versione: numero vX.x[.z] con il timbro AA.MM-HH.MM del confezionamento. Pacchetto: contenitore .iflapp con intestazione, icona, dettagli e firma. Motore: backend che traduce il progetto in binario (Nuitka, PyInstaller, zipapp, cx_Freeze o PyOxidizer). Ambiente isolato: cartella build/pm-sandbox con un ambiente virtuale per backend. Blindatura: livelli strip, upx, checksum, firma HMAC-SHA256 e integrità. Patch: nuovo commit di main annunciato e applicato senza download. Addon: estensione con manifest YAML che aggiunge una pagina o una funzione.",
})

HELP_CURATED["pt"].update({
    "help.index": "Índice",
    "help.topics.updates.title": "Atualizações e correções",
    "help.topics.updates.body": "O PackageMaker verifica a cada seis horas se main tem commits novos; o aviso aparece na barra de estado e nada é baixado por conta própria. Numa instalação git, a correção é aplicada a partir do aviso com fetch e merge --ff-only, nunca force nem rebase, e o commit anterior é guardado para poder reverter. Se a árvore tiver alterações locais, o ramo não for main ou a pasta não for um repositório, nada é tocado. No modo de rede «uso medido» a verificação é omitida e as atualizações ficam com o utilizador.",
    "help.topics.glossary.title": "Glossário",
    "help.topics.glossary.body": "Publisher: assinatura do pacote, que conserva as maiúsculas. App: nome da aplicação, sempre em minúsculas. Plataforma: sufixo do nome que indica o destino (Danenone, Knosthalij ou AlphaCube). Versão: número vX.x[.z] com o selo AA.MM-HH.MM do empacotamento. Pacote: contêiner .iflapp com cabeçalho, ícone, detalhes e assinatura. Motor: backend que converte o projeto em binário (Nuitka, PyInstaller, zipapp, cx_Freeze ou PyOxidizer). Ambiente isolado: pasta build/pm-sandbox com um ambiente virtual por backend. Blindagem: camadas strip, upx, checksum, assinatura HMAC-SHA256 e integridade. Correção: novo commit de main anunciado e aplicado sem downloads. Addon: extensão com manifesto YAML que adiciona uma página ou uma função.",
})

HELP_CURATED["nl"].update({
    "help.index": "Inhoud",
    "help.topics.updates.title": "Updates en patches",
    "help.topics.updates.body": "PackageMaker controleert elke zes uur of main nieuwe commits heeft; de melding verschijnt in de statusbalk en er wordt niets vanzelf gedownload. Bij een git-installatie wordt de patch vanuit de melding toegepast met fetch en merge --ff-only, nooit force of rebase, en de vorige commit blijft bewaard om terug te kunnen. Bij lokale wijzigingen, een andere branch dan main of geen repository wordt niets aangeraakt. In netwerkmodus ‘gemeten gebruik’ vervalt de controle en blijven updates aan de gebruiker.",
    "help.topics.glossary.title": "Woordenlijst",
    "help.topics.glossary.body": "Publisher: de ondertekening van het pakket, met behoud van hoofdletters. App: de naam van de toepassing, altijd in kleine letters. Platform: het achtervoegsel dat de bestemming aangeeft (Danenone, Knosthalij of AlphaCube). Versie: nummer vX.x[.z] met de stempel JJ.MM-UU.MM van het verpakken. Pakket: .iflapp-container met kop, pictogram, details en handtekening. Engine: backend die het project naar een binair bestand vertaalt (Nuitka, PyInstaller, zipapp, cx_Freeze of PyOxidizer). Geïsoleerde omgeving: map build/pm-sandbox met een virtuele omgeving per backend. Beveiliging: lagen strip, upx, controlesom, HMAC-SHA256-handtekening en integriteit. Patch: nieuwe commit op main die wordt gemeld en zonder downloads wordt toegepast. Addon: uitbreiding met YAML-manifest die een pagina of functie toevoegt.",
})

HELP_CURATED["pl"].update({
    "help.index": "Spis treści",
    "help.topics.updates.title": "Aktualizacje i poprawki",
    "help.topics.updates.body": "PackageMaker co sześć godzin sprawdza, czy main ma nowe commity; powiadomienie pojawia się na pasku stanu i nic nie jest pobierane samoczynnie. W instalacji git poprawkę stosuje się z powiadomienia przez fetch i merge --ff-only, nigdy force ani rebase, a poprzedni commit zostaje do wycofania. Przy lokalnych zmianach, innej gałęzi niż main lub braku repozytorium nic nie jest ruszane. W trybie sieci „użycie mierzone” sprawdzanie jest pomijane, a aktualizacje zostają po stronie użytkownika.",
    "help.topics.glossary.title": "Słownik",
    "help.topics.glossary.body": "Publisher: podpis pakietu, zachowuje wielkie litery. Aplikacja: nazwa programu, zawsze małymi literami. Platforma: przyrostek nazwy wskazujący cel (Danenone, Knosthalij lub AlphaCube). Wersja: numer vX.x[.z] ze znacznikiem RR.MM-DD.MM pakowania. Pakiet: kontener .iflapp z nagłówkiem, ikoną, szczegółami i podpisem. Silnik: backend zamieniający projekt w plik binarny (Nuitka, PyInstaller, zipapp, cx_Freeze lub PyOxidizer). Środowisko izolowane: katalog build/pm-sandbox ze środowiskiem wirtualnym dla każdego backendu. Ochrona: warstwy strip, upx, suma kontrolna, podpis HMAC-SHA256 i integralność. Poprawka: nowy commit na main ogłaszany i stosowany bez pobierania. Addon: rozszerzenie z manifestem YAML dodające stronę lub funkcję.",
})

HELP_CURATED["tr"].update({
    "help.index": "Dizin",
    "help.topics.updates.title": "Güncellemeler ve yamalar",
    "help.topics.updates.body": "PackageMaker altı saatte bir main üzerinde yeni commit olup olmadığını denetler; bildirim durum çubuğunda görünür ve kendiliğinden hiçbir şey indirilmez. git kurulumunda yama bildirimden fetch ve merge --ff-only ile uygulanır; force veya rebase asla kullanılmaz ve geri dönebilmek için önceki commit saklanır. Yerel değişiklik varsa, dal main değilse veya klasör bir depo değilse hiçbir şeye dokunulmaz. «Ölçülü kullanım» ağ modunda denetim atlanır ve güncellemeler kullanıcıya bırakılır.",
    "help.topics.glossary.title": "Sözlük",
    "help.topics.glossary.body": "Publisher: paketin imzası, büyük harflerini korur. Uygulama: programın adı, her zaman küçük harfle. Platform: hedefi belirten ad eki (Danenone, Knosthalij veya AlphaCube). Sürüm: vX.x[.z] numarası ve YY.AA-SS.DD paketleme damgası. Paket: başlık, simge, ayrıntılar ve imza içeren .iflapp kabı. Motor: projeyi ikili dosyaya çeviren arka uç (Nuitka, PyInstaller, zipapp, cx_Freeze veya PyOxidizer). Yalıtılmış ortam: her arka uç için sanal ortam barındıran build/pm-sandbox klasörü. Sertleştirme: strip, upx, sağlama toplamı, HMAC-SHA256 imzası ve bütünlük katmanları. Yama: main üzerindeki yeni commit; duyurulur ve indirme yapılmadan uygulanır. Eklenti: sayfa veya işlev ekleyen YAML bildirimli uzantı.",
})

HELP_CURATED["ru"].update({
    "help.index": "Указатель",
    "help.topics.updates.title": "Обновления и патчи",
    "help.topics.updates.body": "PackageMaker каждые шесть часов проверяет, есть ли в main новые коммиты; уведомление появляется в строке состояния, и ничего не загружается само. В установке git патч применяется из уведомления через fetch и merge --ff-only, никогда force или rebase, а предыдущий коммит сохраняется для отката. При локальных изменениях, ветке не main или отсутствии репозитория ничего не трогается. В режиме сети «измеряемый трафик» проверка пропускается, и обновления остаются за пользователем.",
    "help.topics.glossary.title": "Глоссарий",
    "help.topics.glossary.body": "Publisher: подпись пакета, сохраняет заглавные буквы. Приложение: имя программы, всегда строчными. Платформа: суффикс имени, указывающий назначение (Danenone, Knosthalij или AlphaCube). Версия: номер vX.x[.z] с отметкой ГГ.ММ-ЧЧ.ММ упаковки. Пакет: контейнер .iflapp с заголовком, значком, сведениями и подписью. Движок: серверная часть, превращающая проект в двоичный файл (Nuitka, PyInstaller, zipapp, cx_Freeze или PyOxidizer). Изолированная среда: папка build/pm-sandbox с виртуальной средой для каждой серверной части. Защита: слои strip, upx, контрольная сумма, подпись HMAC-SHA256 и целостность. Патч: новый коммит main, о котором сообщается и который применяется без загрузок. Дополнение: расширение с манифестом YAML, добавляющее страницу или функцию.",
})

HELP_CURATED["ja"].update({
    "help.index": "索引",
    "help.topics.updates.title": "更新とパッチ",
    "help.topics.updates.body": "PackageMaker は 6 時間ごとに main の新しいコミットを確認します。通知はステータスバーに表示され、自動では何もダウンロードしません。git の導入環境では、通知から fetch と merge --ff-only でパッチを適用し、force や rebase は使いません。元に戻せるよう前のコミットを保存します。ローカルの変更がある場合、ブランチが main でない場合、リポジトリでない場合は何も変更しません。「従量制」ネットワークモードでは確認を行わず、更新は利用者に任せます。",
    "help.topics.glossary.title": "用語集",
    "help.topics.glossary.body": "Publisher: パッケージの署名。大文字を保ちます。アプリ: アプリケーション名。常に小文字です。プラットフォーム: 対象を示す名前の接尾辞 (Danenone、Knosthalij、AlphaCube)。バージョン: vX.x[.z] の番号と YY.MM-HH.MM の梱包日時。パッケージ: ヘッダー、アイコン、詳細、署名を含む .iflapp コンテナ。エンジン: プロジェクトをバイナリに変換するバックエンド (Nuitka、PyInstaller、zipapp、cx_Freeze、PyOxidizer)。隔離環境: バックエンドごとに仮想環境を持つ build/pm-sandbox フォルダー。強化: strip、upx、チェックサム、HMAC-SHA256 署名、整合性の各層。パッチ: main の新しいコミット。通知され、ダウンロードなしで適用されます。アドオン: ページや機能を追加する YAML マニフェスト付き拡張。",
})

HELP_CURATED["ko"].update({
    "help.index": "색인",
    "help.topics.updates.title": "업데이트와 패치",
    "help.topics.updates.body": "PackageMaker는 6시간마다 main에 새 커밋이 있는지 확인합니다. 알림은 상태 표시줄에 나타나며 스스로 아무것도 내려받지 않습니다. git 설치에서는 알림에서 fetch와 merge --ff-only로 패치를 적용하고 force나 rebase는 쓰지 않으며, 되돌릴 수 있도록 이전 커밋을 보관합니다. 로컬 변경이 있거나 브랜치가 main이 아니거나 저장소가 아니면 아무것도 건드리지 않습니다. ‘종량제’ 네트워크 모드에서는 확인을 건너뛰고 업데이트는 사용자에게 맡깁니다.",
    "help.topics.glossary.title": "용어집",
    "help.topics.glossary.body": "Publisher: 패키지의 서명이며 대문자를 유지합니다. 앱: 애플리케이션 이름, 항상 소문자입니다. 플랫폼: 대상을 나타내는 이름 접미사(Danenone, Knosthalij, AlphaCube). 버전: vX.x[.z] 번호와 YY.MM-HH.MM 패키징 표시. 패키지: 헤더, 아이콘, 세부 정보, 서명이 있는 .iflapp 컨테이너. 엔진: 프로젝트를 바이너리로 바꾸는 백엔드(Nuitka, PyInstaller, zipapp, cx_Freeze, PyOxidizer). 격리 환경: 백엔드마다 가상 환경을 두는 build/pm-sandbox 폴더. 보강: strip, upx, 체크섬, HMAC-SHA256 서명, 무결성 계층. 패치: main의 새 커밋으로, 알림 후 다운로드 없이 적용됩니다. 애드온: 페이지나 기능을 추가하는 YAML 매니페스트 확장.",
})

HELP_CURATED["zh"].update({
    "help.index": "索引",
    "help.topics.updates.title": "更新与补丁",
    "help.topics.updates.body": "PackageMaker 每六小时检查 main 是否有新提交；提示显示在状态栏，不会自行下载任何内容。在 git 安装中，从提示处用 fetch 和 merge --ff-only 应用补丁，绝不使用 force 或 rebase，并保留上一个提交以便回退。如果有本地改动、分支不是 main 或不是仓库，则不做任何更改。在“计量使用”网络模式下跳过检查，更新由用户决定。",
    "help.topics.glossary.title": "术语表",
    "help.topics.glossary.body": "Publisher：包的署名，保留大写。应用：应用程序名称，始终小写。平台：表示目标的后缀（Danenone、Knosthalij 或 AlphaCube）。版本：vX.x[.z] 编号加 YY.MM-HH.MM 打包时间。包：包含头、图标、详细信息和签名的 .iflapp 容器。引擎：把项目转换为二进制的后端（Nuitka、PyInstaller、zipapp、cx_Freeze 或 PyOxidizer）。隔离环境：build/pm-sandbox 文件夹，每个后端一个虚拟环境。加固：strip、upx、校验和、HMAC-SHA256 签名和完整性各层。补丁：main 上的新提交，会提示并在不下载的情况下应用。插件：带 YAML 清单、可添加页面或功能的扩展。",
})

HELP_CURATED["ar"].update({
    "help.index": "فهرس",
    "help.topics.updates.title": "التحديثات والرقع",
    "help.topics.updates.body": "يتحقق PackageMaker كل ست ساعات مما إذا كان main يحتوي التزامات جديدة؛ يظهر الإشعار في شريط الحالة ولا ينزّل شيئًا من تلقاء نفسه. في تثبيت git تُطبق الرقعة من الإشعار عبر fetch وmerge --ff-only، دون force أو rebase، ويُحفظ الالتزام السابق للرجوع. إذا كانت هناك تغييرات محلية أو كان الفرع ليس main أو لم يكن المجلد مستودعًا فلا يُلمس شيء. في وضع الشبكة «الاستخدام المقاس» يُتخطى الفحص وتُترك التحديثات للمستخدم.",
    "help.topics.glossary.title": "مسرد المصطلحات",
    "help.topics.glossary.body": "Publisher: توقيع الحزمة ويحتفظ بالأحرف الكبيرة. التطبيق: اسم البرنامج، دائمًا بأحرف صغيرة. المنصة: لاحقة الاسم التي تحدد الهدف (Danenone أو Knosthalij أو AlphaCube). الإصدار: رقم vX.x[.z] مع ختم التغليف YY.MM-HH.MM. الحزمة: حاوية .iflapp مع رأس وأيقونة وتفاصيل وتوقيع. المحرك: الواجهة الخلفية التي تحوّل المشروع إلى ملف ثنائي (Nuitka أو PyInstaller أو zipapp أو cx_Freeze أو PyOxidizer). البيئة المعزولة: مجلد build/pm-sandbox مع بيئة افتراضية لكل واجهة خلفية. التحصين: طبقات strip وupx والمجموع الاختباري وتوقيع HMAC-SHA256 والسلامة. الرقعة: التزام جديد في main يُعلن عنه ويُطبق دون تنزيلات. الإضافة: امتداد بملف تعريف YAML يضيف صفحة أو وظيفة.",
})
