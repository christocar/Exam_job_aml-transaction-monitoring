"""Static explanatory content for the AML dashboard, in Swedish and English.

CONTENT holds one dictionary per language with the same keys. The app
picks one with CONTENT[lang]. Facts about the dataset come from the load
on 2026-11-17 and the analysis in docs/decisions.md. Figures on money
laundering come from the public sources in SOURCES (retrieved 2026-12-16).
"""

SOURCES = [
    ("UNODC: Money laundering, overview", "https://www.unodc.org/unodc/en/money-laundering/overview.html"),
    (
        "UNODC: Estimating illicit financial flows (2011)",
        ("https://www.unodc.org/unodc/en/press/releases/2011/October/"
        "unodc-estimates-that-criminals-may-have-laundered-usdollar-1.6-trillion-in-2009.html"),
    ),
    ("Polisen: Så bekämpar polisen den kriminella ekonomin", "https://polisen.se/om-polisen/polisens-arbete/kriminell-ekonomi/"),
    (
        "Ekobrottsmyndigheten: Penningtvätt i näringsverksamhet (2024)",
        ("https://ekobrottsmyndigheten.se/wp-content/uploads/2024/12/"
        "penningtvatt-i-naringsverksamhet-inkl-sammanfattning-1.pdf"),
    ),
    ("IBM: AML-Data (GitHub)", "https://github.com/IBM/AML-Data"),
    (
        "IBM: Transactions for Anti Money Laundering (Kaggle)",
        "https://www.kaggle.com/datasets/ealtman2019/ibm-transactions-for-anti-money-laundering-aml",
    ),
]

SV = {
    # ---------- App frame ----------
    "page_title": "Transaktionsövervakning",
    "title": "Transaktionsövervakning",
    "caption": "Konton med misstänkt penningtvätt. Syntetisk data (IBM AML, HI-Small). "
    "Kontoinnehavare är pseudonymiserade och kontonummer är maskerade.",
    "views": {
        "start": "Start",
        "overview": "Översikt",
        "accounts": "Flaggade konton",
        "detail": "Granska ett konto",
        "about": "Om datan",
    },
    # ---------- Sidebar ----------
    "filter_header": "Filter",
    "filter_caption": "Filtren gäller kontolistan och kontogranskningen.",
    "filter_level": "Risknivå",
    "filter_rule": "Anledning",
    "filter_entity": "Typ av kontoinnehavare",
    "filter_entity_help": "Se fliken Om datan för förklaringar av typerna.",
    "filter_bank": "Bank (sök på namn)",
    # Streamlit's own placeholder is English, so the filters get their own text.
    "filter_placeholder": "Välj ett eller flera",
    "filter_entity_placeholder": "Alla typer",
    # ---------- Start ----------
    "start_header": "Varför behövs transaktionsövervakning?",
    "start_lead": "Penningtvätt gör brottspengar till pengar som ser lagliga ut. Det här verktyget "
    "hjälper banker att hitta konton med misstänkta mönster, så att utredarna kan granska "
    "de mest riskfyllda kontona först.",
    "start_metrics": [
        (
            "2–5 %",
            "Andel av världens BNP som tvättas per år",
            "Källa: UNODC. Motsvarar 800–2 000 miljarder US-dollar per år.",
        ),
        (
            "352 mdkr",
            "Kriminell ekonomi i Sverige per år",
            "Källa: Polisen. Cirka 185 miljarder kronor är brottsvinster.",
        ),
        (
            "< 2 %",
            "Brottsvinster som återtas i Sverige",
            "Källa: Polisen. Globalt beslagtas mindre än 1 % av de olagliga flödena (UNODC).",
        ),
    ],
    "scale_expander": "Mer om siffrorna",
    "start_scale": [
        (
            "**Globalt** bedömer FN:s kontor för bekämpning av narkotika och kriminalitet (UNODC) att 2–5 % av världens BNP "
            "tvättas varje år, motsvarande 800–2 000 miljarder US-dollar. Mindre än 1 % av de "
            "olagliga flödena beslagtas."
        ),
        (
            "**I Sverige** beräknas den kriminella ekonomin omsätta minst 352 miljarder kronor per år, "
            "varav cirka 185 miljarder kronor är brottsvinster."
        ),
        (
            "**I det svenska finansiella systemet** tvättas enligt Ekobrottsmyndigheten cirka "
            "130 miljarder kronor per år. År 2023 fick Finanspolisen 56 136 rapporter om misstänkt "
            "penningtvätt, 24 % fler än året innan."
        ),
    ],
    "principle_header": "Så fungerar penningtvätt",
    "principle_intro": "Penningtvätt brukar beskrivas i tre steg. Målet är att bryta kopplingen "
    "mellan pengarna och brottet de kommer ifrån.",
    "principle_steps": [
        ("input", "1. Placering", "Brottspengar förs in i systemet, till exempel genom kontantinsättningar eller växling."),
        ("shuffle", "2. Skiktning", "Pengarna flyttas i många led mellan konton och banker så att spåret blir svårt att följa."),
        ("verified", "3. Integration", "Pengarna återförs till den lagliga ekonomin, till exempel som lön, vinst eller bostadsköp."),
    ],
    "principle_note": "Verktyget letar efter spår av **skiktningen**. Det är där pengarna lämnar "
    "tydliga mönster i transaktionsdatan.",
    "affected_header": "Vem drabbas och vem utnyttjas?",
    "affected": [
        ("account_balance", "Banker", "Måste enligt lag övervaka och rapportera. Brister ger höga sanktionsavgifter."),
        ("credit_card", "Kort- och betalföretag", "Snabba betalningar gör det lätt att flytta pengar många gånger."),
        ("storefront", "Företag", "Används som täckmantel, till exempel genom falska fakturor."),
        ("person", "Privatpersoner", "Lockas att låna ut sitt konto som så kallade penningmålvakter och begår då själva ett brott."),
        ("public", "Samhället", "Förlorar skatteintäkter, och brottsvinster finansierar ny brottslighet."),
    ],
    "why_header": "Därför behövs verktyg som det här",
    "why_tools": [
        ("stacks", "Volymerna är för stora", "Datasetet har över 5 miljoner transaktioner på 18 dagar. Ingen hinner granska allt för hand."),
        ("hub", "Mönster syns bara i helheten", "En enskild betalning ser normal ut. Mönstret syns först när många ses tillsammans."),
        ("sort", "Utredarnas tid räcker inte", "Konton sorteras efter risk, så att de mest misstänkta granskas först."),
        ("gavel", "Lagen kräver det", "Banker måste upptäcka och rapportera misstänkta transaktioner till Finanspolisen."),
    ],
    "data_header": "Datan bakom verktyget",
    "data_points": [
        ("**Syntetisk data från IBM.** En simulerad värld med privatpersoner, företag och banker, "
        "där en liten del av aktörerna tvättar pengar."),
        ("**Facit finns.** Varje transaktion är märkt som penningtvätt eller inte, vilket sällan går "
        "med riktig bankdata."),
        "**Hela ekosystemet syns.** Transaktioner mellan många banker, medan en riktig bank bara ser sina egna kunder.",
    ],
    "data_more_button": "Läs mer om datan",
    "live_header": "Från test till verklig drift",
    "live_intro": "Verktyget körs i dag på syntetisk data som laddas en gång. För att en bank ska kunna "
    "använda det på sina riktiga transaktioner behövs följande anpassningar.",
    "live_steps": [
        (
            "stream",
            "Löpande datainflöde",
            ("Ersätt filuppladdningen med ett flöde från bankens betalsystem, till exempel via en "
            "meddelandekö. Bygg om modellerna så att bara nya transaktioner bearbetas (inkrementellt)."),
        ),
        (
            "schema",
            "Bankens dataformat",
            ("Översätt bankens format, till exempel ISO 20022-meddelanden, till verktygets datamodell. Lägg till "
            "växelkurser, uppgifter från kundkännedomen (KYC) och fler kontroller av datakvaliteten."),
        ),
        (
            "tune",
            "Kalibrerade regler",
            ("Använd rullande tidsfönster och sätt trösklarna efter bankens historiska utredningar. "
            "Lägg till regler för belopp, högriskländer och sanktionslistor."),
        ),
        (
            "lock",
            "Säkerhet och integritet",
            ("Rollbaserad åtkomst, loggning av vem som tittat på vad och data inom EU enligt GDPR. "
            "Nyckeln till pseudonymiseringen stannar hos banken."),
        ),
        (
            "settings",
            "Drift och övervakning",
            ("Schemalagda körningar med larm vid fel (Dagster), betald BigQuery utan gratisversionens "
            "gräns på 60 dagar och infrastruktur som kod (Terraform)."),
        ),
        (
            "assignment",
            "Ärenden och rapportering",
            ("Ärendehantering med status och beslut, rapportering till Finanspolisen via goAML och "
            "spårbarhet för tillsyn från Finansinspektionen."),
        ),
    ],
    "sources_header": "Källor",
    "cta_text": "Se vilka konton som flaggats och varför.",
    "cta_button": "Gå till översikten",
    # ---------- Overview ----------
    "overview_header": "Hur bra fungerar reglerna?",
    "overview_lead": "Här ser du vad reglerna letar efter, hur många konton som flaggats och hur ofta "
    "varje regel och kombination av regler har rätt. Fäll ut en rubrik för att läsa mer.",
    "levels_expander": "Hur läser jag risknivåerna?",
    "levels_text": "Risknivån bygger på hur ofta konton med **samma kombination av regler** faktiskt "
    "var inblandade i penningtvätt i datan.\n\n"
    "**Hög:** minst 50 av 100 var inblandade. Granska först.\n\n"
    "**Medel:** 5–50 av 100.\n\n"
    "**Låg:** färre än 5 av 100. Flaggat, men kan vänta.\n\n"
    "**Navkonto:** ett konto med över 1 000 transaktioner, som en betalningsförmedlare. Med så många "
    "transaktioner rör kontot nästan alltid någon tvättransaktion av en slump, så träffsäkerheten säger "
    "inget. Navkonton granskas med andra metoder och ligger sist i listan.\n\n"
    "En flaggning är en signal att granska kontot, inte ett bevis på brott.",
    "looking_for": "Vad letar vi efter?",
    "why_suspicious": "Varför är det misstänkt?",
    "status_header": "Läget just nu",
    "metric_flagged": "Flaggade konton",
    "metric_high": "Hög risk, granska först",
    "metric_medium": "Medelrisk",
    "metric_low": "Låg risk",
    "metric_hub": "Navkonton",
    "combo_header": "Vilka kombinationer träffar bäst?",
    "combo_caption": "Varje konto räknas en gång, efter vilken kombination av regler som slog till. "
    "Risknivån följer av hur ofta kombinationen var penningtvätt. Som jämförelse är ungefär 1 av 80 "
    "konton i hela datan inblandat. Navkonton är inte med. Små grupper ger osäkrare siffror.",
    "combo_cols": ["Kombination", "Flaggade konton", "Inblandade i penningtvätt", "Bättre än att gissa", "Risknivå"],
    "slider_header": "Hur bra är varje regel?",
    "slider_intro": "Reglaget står på dagens tröskel och visar hur många konton regeln flaggar, hur ofta "
    "de är penningtvätt och hur stor del av de kända fallen den hittar. Flytta det för att se vad en "
    "annan tröskel skulle ge: en lägre tröskel hittar fler fall men ger också fler falsklarm. Det är "
    "den avvägningen varje bank måste göra.",
    "slider_rule": "Regel",
    "slider_units": {"FAN-OUT": "motparter", "FAN-IN": "motparter", "CYCLE": "dagar"},
    "slider_label": {
        "FAN-OUT": "Minsta antal mottagare",
        "FAN-IN": "Minsta antal avsändare",
        "CYCLE": "Längsta tid för en kedja (dagar)",
    },
    "slider_current": "I dag: {value} {unit}",
    "slider_metrics": ["Flaggade konton", "Inblandade i penningtvätt", "Andel kända fall som hittas"],
    "slider_delta_help": "Skillnaden jämfört med dagens tröskel.",
    "slider_more": "Du hittar **{cases}** fler fall men måste granska **{accounts}** fler konton, "
    "ungefär **{per_case}** konton per nytt fall.",
    "slider_fewer": "Du slipper granska **{accounts}** konton men missar **{cases}** fall, "
    "ungefär **{per_case}** konton per missat fall.",
    "slider_same_cases": "Antalet hittade fall ändras inte, men antalet konton att granska ändras med {accounts}.",
    "slider_is_current": "Det här är dagens tröskel.",
    "slider_chart_caption": "Träffsäkerhet och andel hittade kända fall, i procent, för varje tröskel.",
    "slider_chart_series": ["Träffsäkerhet (%)", "Hittade kända fall (%)"],
    # ---------- Flagged accounts ----------
    "accounts_header": "Vilka konton bör granskas först?",
    "accounts_lead": "Arbetslistan visar de flaggade kontona i prioritetsordning, med högst förväntad "
    "träffsäkerhet först. Avgränsa urvalet med filtren och klicka på en rad för att granska kontot.",
    "accounts_summary": ["Konton i urvalet", "Troliga fall", "Hög risk", "Medelrisk", "Låg risk", "Navkonton"],
    "accounts_expected_help": "Summan av träffsäkerheten för kontona i urvalet: ungefär så många av dem "
    "kan väntas vara inblandade i penningtvätt.",
    "accounts_hint": "Kontona visas i prioritetsordning: högst förväntad träffsäkerhet först. "
    "Klicka på en kolumnrubrik för att sortera och på en rad för att granska kontot.",
    "accounts_cols": {
        "priority": "Prioritet",
        "risk_level": "Risknivå",
        "hit_rate": "Träffsäkerhet",
        "account": "Konto",
        "reasons": "Anledningar",
        "receivers": "Mottagare",
        "senders": "Avsändare",
        "cycle": "Steg i kedja",
        "bank": "Bank",
        "type": "Typ",
        "account_number": "Kontonummer",
    },
    "accounts_help": {
        "priority": "Plats i arbetslistan. 1 granskas först.",
        "hit_rate": "Hur ofta konton med samma kombination av regler var inblandade i penningtvätt.",
        "receivers": "Antal olika konton som kontot har skickat pengar till. Vanligt: 1.",
        "senders": "Antal olika konton som kontot har tagit emot pengar från. Vanligt: 2.",
        "cycle": "Antal steg innan pengarna kom tillbaka till kontot. Färre steg är en tydligare kedja.",
    },
    "download_label": "Ladda ner urvalet (CSV)",
    "download_file": "flaggade_konton.csv",
    # ---------- Account detail ----------
    "detail_header": "Granska ett flaggat konto",
    "detail_lead": "Välj ett konto för att se vilka regler som slog till, hur pengarna har rört sig och "
    "vilka transaktioner som ligger bakom flaggningen. Fäll ut en rubrik för att läsa mer.",
    "no_match": "Inga konton matchar filtren.",
    "select_account": "Välj konto",
    "select_account_help": "Skriv för att söka på risknivå, typ, bank eller anledning. Listan är i prioritetsordning.",
    "detail_hit_rate": "{n} av 100 liknande konton var inblandade",
    "detail_hub": "{n} transaktioner på 18 dagar · granskas med andra metoder",
    "type_pills_label": "Typ av kontoinnehavare",
    "type_pills_help": "Välj en eller flera typer. Inget val visar alla. Samma filter som i sidopanelen.",
    "detail_metrics": ["Risknivå", "Bank", "Typ", "Innehavare"],
    "flag_count_label": "Transaktioner bakom flaggning",
    "flag_count_help": "Transaktionerna som fick reglerna att slå till, med samma urval som reglerna. "
    "En transaktion räknas en gång även om den ingår i flera regler.",
    "flag_count_by_rule": "Per regel: {parts}.",
    "flag_amount_label": "Typiskt belopp ({currency})",
    "flag_amount_help": "Medianen: hälften av transaktionerna bakom flaggningen är på högst "
    "{median} {currency}. Totalt {total} {currency}, och den största enskilda transaktionen är på "
    "{largest}. Summan domineras ofta av ett fåtal mycket stora transaktioner, därför visas "
    "medianen. Olika valutor räknas aldrig ihop, eftersom datan saknar växelkurser.",
    "flag_amount_other": "Övriga valutor: {others}.",
    "flag_period_label": "Period",
    "flag_period_value": "{days} dagar",
    "flag_period_value_one": "1 dag",
    "flag_period_help": "Från första till sista transaktionen bakom flaggningen: {first} – {last}.",
    "reasons_header": "Därför flaggades kontot",
    "reason_what": "Vad hände",
    "reason_normal": "Vad är normalt",
    "reason_why": "Varför är det misstänkt",
    "network_header": "Så rör sig pengarna",
    "network_intro": "**Siffran på en pil är antal transaktioner.** Kontot står i mitten, konton som "
    "skickar pengar till det står till vänster och konton som tar emot står till höger.",
    "network_legend": "**Röda pilar** är transaktionerna bakom flaggningen. För kedjor visas även "
    "länkarna mellan de andra kontona, så att man ser hur pengarna går runt. Grå pilar är övriga "
    "transaktioner.",
    "network_more": {
        "out": "+{n} fler mottagare · {transactions} transaktioner",
        "in": "+{n} fler avsändare · {transactions} transaktioner",
    },
    "network_hidden": "För att bilden ska gå att läsa visas högst åtta motparter per sida: flaggade "
    "först, sedan flest transaktioner och därefter störst belopp. Resten är samlade i de streckade rutorna.",
    "transactions_header": "Kontots transaktioner",
    "transactions_caption": "{n} transaktioner. Motparternas kontonummer är maskerade.",
    "transaction_cols": {
        "transaction_at": "Tidpunkt",
        "direction": "Riktning",
        "counterparty_account": "Motpart",
        "counterparty_bank": "Motpartens bank",
        "amount_paid": "Belopp",
        "currency": "Valuta",
        "payment_format": "Betalsätt",
    },
    # ---------- About the data ----------
    "about_header": "Om datan bakom verktyget",
    "about_lead": "Datan är syntetisk och framtagen av IBM, men hanteras som riktig bankdata: "
    "kontoinnehavare är pseudonymiserade och kontonummer maskerade. Fäll ut en rubrik för att läsa mer.",
    "source_header": "Var kommer datan ifrån?",
    "source_text": "Datan kommer från IBM:s dataset *Transactions for Anti Money Laundering*. "
    "Den är **syntetisk**: IBM har simulerat en värld med privatpersoner, företag och banker "
    "som gör vanliga betalningar, där några av dem dessutom tvättar pengar. "
    "Fördelen är att vi vet exakt vilka transaktioner som är penningtvätt, vilket "
    "sällan går att veta med riktig bankdata. Vi använder varianten **HI-Small**, "
    "som har en högre andel penningtvätt än den mer realistiska varianten LI.",
    "facts_header": "Vad innehåller datan?",
    "facts_cols": ["Vad", "Antal"],
    "dataset_facts": [
        ("Transaktioner", "5 078 345"),
        ("Konton", "518 581"),
        ("Banker", "cirka 30 500"),
        ("Period", "1–18 september 2022 (18 dagar)"),
        ("Valutor", "15"),
        ("Betalsätt", "7"),
        ("Kända penningtvättsförsök", "370, med totalt 3 209 transaktioner"),
        ("Konton inblandade i penningtvätt", "cirka 1 av 80"),
    ],
    "entity_header": "Typer av kontoinnehavare",
    "entity_cols": ["Typ i datan", "Närmaste svenska motsvarighet", "Förklaring"],
    "entity_types": [
        ("Corporation", "Aktiebolag", "Företag med eget juridiskt ansvar."),
        ("Partnership", "Handelsbolag", "Företag som ägs av två eller flera delägare."),
        ("Sole Proprietorship", "Enskild firma", "Företag som ägs och drivs av en person."),
        ("Individual", "Privatperson", "En enskild person."),
        ("Country", "Ingen svensk motsvarighet", "Kategori från datakällan. Betydelsen är inte dokumenterad."),
        ("Direct", "Ingen svensk motsvarighet", "Kategori från datakällan. Betydelsen är inte dokumenterad."),
    ],
    "expectations_header": "Vad kan du förvänta dig av resultaten?",
    "expectations": [
        (
            "percent",
            "De flesta flaggade är inte penningtvätt",
            ("Totalt är ungefär 7 av 100 flaggade konton inblandade. Eftersom bara 1 av 80 konton är "
            "inblandat i hela datan är det ändå ungefär 6 gånger bättre än att välja på måfå."),
        ),
        (
            "priority_high",
            "Börja med Hög risk",
            ("Hög risk är de få konton där kombinationen av regler träffade i minst hälften av fallen, "
            "till exempel konton som både sprider och samlar in pengar."),
        ),
        (
            "storefront",
            "Många motparter är inte alltid misstänkt",
            "Stora företag med många kunder eller leverantörer flaggas ofta utan att vara misstänkta.",
        ),
        (
            "gavel",
            "En signal, inte ett bevis",
            "Flaggningen visar vad som bör granskas. Beslutet tas alltid av en utredare.",
        ),
    ],
    "limitations_header": "Begränsningar",
    "limitations": [
        (
            "science",
            "Simulerad data",
            ("Mönstren liknar verklig penningtvätt men kommer inte från en riktig bank.\n\n"
            "**Förbättring:** validera reglerna mot historisk bankdata innan drift."),
        ),
        (
            "currency_exchange",
            "Olika valutor",
            ("Belopp räknas inte om till en gemensam valuta, eftersom datan saknar växelkurser.\n\n"
            "**Förbättring:** räkna om till kronor med dagliga växelkurser."),
        ),
        (
            "link",
            "Bara korta kedjor",
            ("*Pengar går runt* hittar kedjor med 2–3 steg. Datan har kedjor med upp till 10 steg.\n\n"
            "**Förbättring:** sök längre kedjor med en grafdatabas eller rekursiv sökning."),
        ),
        (
            "calendar_month",
            "Kort period",
            ("Datan täcker 18 dagar. Beteenden som utvecklas under längre tid syns inte.\n\n"
            "**Förbättring:** rullande tidsfönster över flera månader."),
        ),
        (
            "payments",
            "Belopp ignoreras",
            ("Reglerna ser på antal motparter och kedjor, inte på hur stora beloppen är.\n\n"
            "**Förbättring:** beloppsregler, till exempel många betalningar strax under en gräns."),
        ),
        (
            "hub",
            "Navkonton",
            ("15 konton har 6 500–170 000 transaktioner och beter sig som betalningsförmedlare, med "
            "belopp på upp till 1,6 miljarder dollar per transaktion. De utvärderas för sig.\n\n"
            "**Förbättring:** egna regler och trösklar för stora kunder, som banker gör med kundsegment."),
        ),
    ],
}

EN = {
    # ---------- App frame ----------
    "page_title": "Transaction monitoring",
    "title": "Transaction monitoring",
    "caption": "Accounts with suspected money laundering. Synthetic data (IBM AML, HI-Small). "
    "Account holders are pseudonymized and account numbers are masked.",
    "views": {
        "start": "Start",
        "overview": "Overview",
        "accounts": "Flagged accounts",
        "detail": "Review an account",
        "about": "About the data",
    },
    # ---------- Sidebar ----------
    "filter_header": "Filters",
    "filter_caption": "The filters apply to the account list and the account review.",
    "filter_level": "Risk level",
    "filter_rule": "Reason",
    "filter_entity": "Type of account holder",
    "filter_entity_help": "See the tab About the data for explanations of the types.",
    "filter_bank": "Bank (search by name)",
    # Streamlit's own placeholder is English, so the filters get their own text.
    "filter_placeholder": "Choose one or more",
    "filter_entity_placeholder": "All types",
    # ---------- Start ----------
    "start_header": "Why is transaction monitoring needed?",
    "start_lead": "Money laundering turns criminal money into money that looks legal. This tool "
    "helps banks find accounts with suspicious patterns, so that investigators can review "
    "the riskiest accounts first.",
    "start_metrics": [
        (
            "2–5 %",
            "Share of global GDP laundered yearly",
            "Source: UNODC. Equal to USD 800–2,000 billion per year.",
        ),
        (
            "SEK 352 bn",
            "Criminal economy in Sweden per year",
            "Source: Swedish Police. About SEK 185 billion is criminal profit.",
        ),
        (
            "< 2 %",
            "Criminal proceeds recovered in Sweden",
            "Source: Swedish Police. Globally, less than 1 % of illicit flows is seized (UNODC).",
        ),
    ],
    "scale_expander": "More about the figures",
    "start_scale": [
        (
            "**Globally**, the United Nations Office on Drugs and Crime (UNODC) estimates that 2–5 % of "
            "global GDP is laundered every year, or USD 800–2,000 billion. Less than 1 % of the "
            "illicit flows is seized."
        ),
        (
            "**In Sweden**, the criminal economy is estimated to turn over at least SEK 352 billion a year, "
            "of which about SEK 185 billion is criminal profit."
        ),
        (
            "**In the Swedish financial system**, about SEK 130 billion is laundered every year according to "
            "the Swedish Economic Crime Authority. In 2023 the Financial Intelligence Unit received 56,136 "
            "reports of suspected money laundering, 24 % more than the year before."
        ),
    ],
    "principle_header": "How money laundering works",
    "principle_intro": "Money laundering is usually described in three stages. The goal is to break "
    "the link between the money and the crime it comes from.",
    "principle_steps": [
        ("input", "1. Placement", "Criminal money enters the system, for example through cash deposits or currency exchange."),
        ("shuffle", "2. Layering", "The money is moved in many steps between accounts and banks so the trail is hard to follow."),
        ("verified", "3. Integration", "The money returns to the legal economy, for example as salary, profit or a home purchase."),
    ],
    "principle_note": "The tool looks for traces of **layering**. That is where the money leaves "
    "clear patterns in the transaction data.",
    "affected_header": "Who is harmed and who is exploited?",
    "affected": [
        ("account_balance", "Banks", "Are legally required to monitor and report. Failures lead to large fines."),
        ("credit_card", "Card and payment companies", "Fast payments make it easy to move money many times."),
        ("storefront", "Businesses", "Are used as fronts, for example through fake invoices."),
        ("person", "Private individuals", "Are lured into lending their account as money mules and can become suspects."),
        ("public", "Society", "Loses tax revenue, and criminal proceeds fund new crime."),
    ],
    "why_header": "Why tools like this are needed",
    "why_tools": [
        ("stacks", "The volumes are too large", "The dataset has over 5 million transactions in 18 days. Nobody can review it all by hand."),
        ("hub", "Patterns only show in the whole", "A single payment looks normal. The pattern appears only when many are seen together."),
        ("sort", "Investigators' time is limited", "Accounts are ranked by risk, so the most suspicious are reviewed first."),
        ("gavel", "The law requires it", "Banks must detect and report suspicious transactions to the Financial Intelligence Unit."),
    ],
    "data_header": "The data behind the tool",
    "data_points": [
        ("**Synthetic data from IBM.** A simulated world of individuals, companies and banks, "
        "where a small share of the actors launder money."),
        ("**The answers are known.** Every transaction is labelled as laundering or not, which is rarely "
        "possible with real bank data."),
        "**The whole ecosystem is visible.** Transactions between many banks, while a real bank only sees its own customers.",
    ],
    "data_more_button": "Read more about the data",
    "live_header": "From test to live operation",
    "live_intro": "Today the tool runs on synthetic data that is loaded once. For a bank to use it on its "
    "real transactions, the following adaptations are needed.",
    "live_steps": [
        (
            "stream",
            "Continuous data feed",
            ("Replace the file upload with a feed from the bank's payment systems, for example through "
            "a message queue. Rebuild the models so that only new transactions are processed (incremental)."),
        ),
        (
            "schema",
            "The bank's data format",
            ("Translate the bank's format, for example ISO 20022 messages, into the tool's data model. Add exchange "
            "rates, customer due diligence data (KYC) and more data quality checks."),
        ),
        (
            "tune",
            "Calibrated rules",
            ("Use rolling time windows and set the thresholds from the bank's historical investigations. "
            "Add rules for amounts, high-risk countries and sanctions lists."),
        ),
        (
            "lock",
            "Security and privacy",
            ("Role-based access, logging of who viewed what and data kept in the EU under GDPR. "
            "The key to the pseudonymization stays with the bank."),
        ),
        (
            "settings",
            "Operations and monitoring",
            ("Scheduled runs with alerts on failure (Dagster), paid BigQuery without the free version's "
            "60-day limit and infrastructure as code (Terraform)."),
        ),
        (
            "assignment",
            "Cases and reporting",
            ("Case management with status and decisions, reporting to the Financial Intelligence Unit "
            "through goAML and an audit trail for the financial supervisor."),
        ),
    ],
    "sources_header": "Sources",
    "cta_text": "See which accounts have been flagged and why.",
    "cta_button": "Go to the overview",
    # ---------- Overview ----------
    "overview_header": "How well do the rules work?",
    "overview_lead": "Here you can see what the rules look for, how many accounts have been flagged and "
    "how often each rule and combination of rules is right. Open a heading to read more.",
    "levels_expander": "How do I read the risk levels?",
    "levels_text": "The risk level is based on how often accounts with **the same combination of rules** "
    "were actually involved in money laundering in the data.\n\n"
    "**High:** at least 50 in 100 were involved. Review first.\n\n"
    "**Medium:** 5–50 in 100.\n\n"
    "**Low:** fewer than 5 in 100. Flagged, but can wait.\n\n"
    "**Hub account:** an account with more than 1,000 transactions, like a payment processor. With that "
    "many transactions it almost always touches some laundering transaction by chance, so a hit rate "
    "says nothing. Hub accounts need other review methods and come last in the list.\n\n"
    "A flag is a signal to review the account, not proof of a crime.",
    "looking_for": "What are we looking for?",
    "why_suspicious": "Why is it suspicious?",
    "status_header": "Current status",
    "metric_flagged": "Flagged accounts",
    "metric_high": "High risk, review first",
    "metric_medium": "Medium risk",
    "metric_low": "Low risk",
    "metric_hub": "Hub accounts",
    "combo_header": "Which combinations hit best?",
    "combo_caption": "Each account is counted once, by the combination of rules that was triggered. "
    "The risk level follows from how often the combination was laundering. For comparison, about 1 in "
    "80 accounts in the whole dataset is involved. Hub accounts are not included. Small groups give less certain figures.",
    "combo_cols": ["Combination", "Flagged accounts", "Involved in laundering", "Better than guessing", "Risk level"],
    "slider_header": "How good is each rule?",
    "slider_intro": "The slider starts at today's threshold and shows how many accounts the rule flags, "
    "how often they are laundering and how many of the known cases it finds. Move it to see what another "
    "threshold would give: a lower threshold finds more cases but also gives more false alarms. That is "
    "the trade-off every bank has to make.",
    "slider_rule": "Rule",
    "slider_units": {"FAN-OUT": "counterparties", "FAN-IN": "counterparties", "CYCLE": "days"},
    "slider_label": {
        "FAN-OUT": "Minimum number of receivers",
        "FAN-IN": "Minimum number of senders",
        "CYCLE": "Longest time for a chain (days)",
    },
    "slider_current": "Today: {value} {unit}",
    "slider_metrics": ["Flagged accounts", "Involved in laundering", "Finds of the known cases"],
    "slider_delta_help": "The difference compared with today's threshold.",
    "slider_more": "You find **{cases}** more cases but must review **{accounts}** more accounts, "
    "about **{per_case}** accounts per new case.",
    "slider_fewer": "You avoid reviewing **{accounts}** accounts but miss **{cases}** cases, "
    "about **{per_case}** accounts per missed case.",
    "slider_same_cases": "The number of cases found does not change, but the accounts to review change by {accounts}.",
    "slider_is_current": "This is today's threshold.",
    "slider_chart_caption": "Hit rate and share of known cases found, in percent, for each threshold.",
    "slider_chart_series": ["Hit rate (%)", "Finds of known cases (%)"],
    # ---------- Flagged accounts ----------
    "accounts_header": "Which accounts should be reviewed first?",
    "accounts_lead": "The work list shows the flagged accounts in priority order, with the highest "
    "expected hit rate first. Narrow the selection with the filters and click a row to review the account.",
    "accounts_summary": ["Accounts in selection", "Likely cases", "High risk", "Medium risk", "Low risk", "Hub accounts"],
    "accounts_expected_help": "The sum of the hit rates of the accounts in the selection: about this many "
    "of them can be expected to be involved in money laundering.",
    "accounts_hint": "Accounts are shown in priority order: highest expected hit rate first. "
    "Click a column header to sort and a row to review the account.",
    "accounts_cols": {
        "priority": "Priority",
        "risk_level": "Risk level",
        "hit_rate": "Hit rate",
        "account": "Account",
        "reasons": "Reasons",
        "receivers": "Receivers",
        "senders": "Senders",
        "cycle": "Steps in chain",
        "bank": "Bank",
        "type": "Type",
        "account_number": "Account number",
    },
    "accounts_help": {
        "priority": "Position in the work list. 1 is reviewed first.",
        "hit_rate": "How often accounts with the same combination of rules were involved in laundering.",
        "receivers": "Number of different accounts this account has sent money to. Typical: 1.",
        "senders": "Number of different accounts this account has received money from. Typical: 2.",
        "cycle": "Number of steps before the money came back to the account. Fewer steps is a clearer chain.",
    },
    "download_label": "Download the selection (CSV)",
    "download_file": "flagged_accounts.csv",
    # ---------- Account detail ----------
    "detail_header": "Review a flagged account",
    "detail_lead": "Choose an account to see which rules were triggered, how the money moved and "
    "which transactions are behind the flag. Open a heading to read more.",
    "no_match": "No accounts match the filters.",
    "select_account": "Choose an account",
    "select_account_help": "Type to search by risk level, type, bank or reason. The list is in priority order.",
    "detail_hit_rate": "{n} in 100 similar accounts were involved",
    "detail_hub": "{n} transactions in 18 days · needs other review methods",
    "type_pills_label": "Type of account holder",
    "type_pills_help": "Choose one or more types. No choice shows all. Same filter as in the sidebar.",
    "detail_metrics": ["Risk level", "Bank", "Type", "Holder"],
    "flag_count_label": "Transactions behind the flag",
    "flag_count_help": "The transactions that triggered the rules, with the same selection as the rules. "
    "A transaction is counted once even if it is part of several rules.",
    "flag_count_by_rule": "Per rule: {parts}.",
    "flag_amount_label": "Typical amount ({currency})",
    "flag_amount_help": "The median: half of the transactions behind the flag are at most "
    "{median} {currency}. In total {total} {currency}, and the largest single transaction is "
    "{largest}. The sum is often dominated by a few very large transactions, so the median is "
    "shown. Different currencies are never added together, since the data has no exchange rates.",
    "flag_amount_other": "Other currencies: {others}.",
    "flag_period_label": "Period",
    "flag_period_value": "{days} days",
    "flag_period_value_one": "1 day",
    "flag_period_help": "From the first to the last transaction behind the flag: {first} – {last}.",
    "reasons_header": "Why the account was flagged",
    "reason_what": "What happened",
    "reason_normal": "What is normal",
    "reason_why": "Why it is suspicious",
    "network_header": "How the money moves",
    "network_intro": "**The number on an arrow is the number of transactions.** The account is in the "
    "middle, accounts that send money to it are on the left and accounts that receive money are on the right.",
    "network_legend": "**Red arrows** are the transactions behind the flag. For chains, the links "
    "between the other accounts are shown too, so you can see how the money goes around. Grey arrows "
    "are other transactions.",
    "network_more": {
        "out": "+{n} more receivers · {transactions} transactions",
        "in": "+{n} more senders · {transactions} transactions",
    },
    "network_hidden": "To keep the picture readable, at most eight counterparties are shown per side: "
    "flagged first, then most transactions and then the largest amount. The rest are gathered in the dashed boxes.",
    "transactions_header": "The account's transactions",
    "transactions_caption": "{n} transactions. Counterparty account numbers are masked.",
    "transaction_cols": {
        "transaction_at": "Time",
        "direction": "Direction",
        "counterparty_account": "Counterparty",
        "counterparty_bank": "Counterparty bank",
        "amount_paid": "Amount",
        "currency": "Currency",
        "payment_format": "Payment format",
    },
    # ---------- About the data ----------
    "about_header": "About the data behind the tool",
    "about_lead": "The data is synthetic and created by IBM, but it is handled as real bank data: "
    "account holders are pseudonymized and account numbers are masked. Open a heading to read more.",
    "source_header": "Where does the data come from?",
    "source_text": "The data comes from IBM's dataset *Transactions for Anti Money Laundering*. "
    "It is **synthetic**: IBM has simulated a world of individuals, companies and banks making "
    "ordinary payments, where some of them also launder money. The advantage is that we know "
    "exactly which transactions are money laundering, which is rarely possible with real bank "
    "data. We use the variant **HI-Small**, which has a higher share of laundering than the "
    "more realistic LI variant.",
    "facts_header": "What does the data contain?",
    "facts_cols": ["What", "Count"],
    "dataset_facts": [
        ("Transactions", "5,078,345"),
        ("Accounts", "518,581"),
        ("Banks", "about 30,500"),
        ("Period", "1–18 September 2022 (18 days)"),
        ("Currencies", "15"),
        ("Payment formats", "7"),
        ("Known laundering attempts", "370, with 3,209 transactions in total"),
        ("Accounts involved in laundering", "about 1 in 80"),
    ],
    "entity_header": "Types of account holders",
    "entity_cols": ["Type in the data", "Meaning", "Explanation"],
    "entity_types": [
        ("Corporation", "Limited company", "A company with its own legal liability."),
        ("Partnership", "Partnership", "A business owned by two or more partners."),
        ("Sole Proprietorship", "Sole trader", "A business owned and run by one person."),
        ("Individual", "Private individual", "A single person."),
        ("Country", "Not documented", "Category from the data source. Its meaning is not documented."),
        ("Direct", "Not documented", "Category from the data source. Its meaning is not documented."),
    ],
    "expectations_header": "What can you expect from the results?",
    "expectations": [
        (
            "percent",
            "Most flagged accounts are not laundering",
            ("Overall, about 7 in 100 flagged accounts are involved. Since only 1 in 80 accounts is involved "
            "in the whole dataset, that is still about 6 times better than picking at random."),
        ),
        (
            "priority_high",
            "Start with High risk",
            ("High risk is the few accounts whose combination of rules hit in at least half of the cases, "
            "for example accounts that both spread and collect money."),
        ),
        (
            "storefront",
            "Many counterparties is not always suspicious",
            "Large companies with many customers or suppliers are often flagged without being suspicious.",
        ),
        (
            "gavel",
            "A signal, not proof",
            "A flag shows what should be reviewed. The decision is always made by an investigator.",
        ),
    ],
    "limitations_header": "Limitations",
    "limitations": [
        (
            "science",
            "Simulated data",
            ("The patterns resemble real money laundering but do not come from a real bank.\n\n"
            "**Improvement:** validate the rules against historical bank data before going live."),
        ),
        (
            "currency_exchange",
            "Different currencies",
            ("Amounts are not converted to a common currency, since the data has no exchange rates.\n\n"
            "**Improvement:** convert to one currency with daily exchange rates."),
        ),
        (
            "link",
            "Only short chains",
            ("*Money goes in circles* finds chains of 2–3 steps. The data has chains of up to 10 steps.\n\n"
            "**Improvement:** search longer chains with a graph database or recursive search."),
        ),
        (
            "calendar_month",
            "Short period",
            ("The data covers 18 days. Behaviour that develops over a longer time is not visible.\n\n"
            "**Improvement:** rolling time windows over several months."),
        ),
        (
            "payments",
            "Amounts are ignored",
            ("The rules look at counterparties and chains, not at the size of the amounts.\n\n"
            "**Improvement:** amount rules, for example many payments just below a threshold."),
        ),
        (
            "hub",
            "Hub accounts",
            ("15 accounts have 6,500–170,000 transactions and behave like payment processors, with "
            "amounts of up to USD 1.6 billion per transaction. They are evaluated separately.\n\n"
            "**Improvement:** own rules and thresholds for large customers, as banks do with customer segments."),
        ),
    ],
}

CONTENT = {"sv": SV, "en": EN}
