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
    "Kontoinnehavare är pseudonymiserade och kontonummer är maskade.",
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
            "Kriminella ekonomin i Sverige per år",
            "Källa: Ekobrottsmyndigheten, via Polisen. Cirka 185 miljarder kronor är brottsvinster.",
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
            "**Globalt** bedömer FN:s kontor mot narkotika och brott (UNODC) att 2–5 % av världens BNP "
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
        ("person", "Privatpersoner", "Lockas att låna ut sitt konto som penningmula och kan själva bli misstänkta."),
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
    "sources_header": "Källor",
    "cta_text": "Se vilka konton som flaggats och varför.",
    "cta_button": "Gå till översikten",
    # ---------- Overview ----------
    "levels_expander": "Hur läser jag risknivåerna?",
    "levels_text": "**Hög risk** betyder att två av reglerna slår till samtidigt. Sådana konton är "
    "nästan dubbelt så ofta inblandade i penningtvätt och bör granskas först.\n\n"
    "**Medelrisk** betyder att en regel slår till.\n\n"
    "En flaggning är en signal att granska kontot, inte ett bevis på brott.",
    "looking_for": "Vad letar vi efter?",
    "why_suspicious": "Varför är det misstänkt?",
    "status_header": "Läget just nu",
    "metric_flagged": "Flaggade konton",
    "metric_high": "Hög risk, granska först",
    "metric_medium": "Medelrisk",
    "per_rule_header": "Varför flaggas konton?",
    "col_reason": "Anledning",
    "col_accounts": "Antal konton",
    "eval_header": "Hur ofta har reglerna rätt?",
    "eval_caption": "Utvärderat mot kända fall av penningtvätt i datan. "
    "Ungefär 1 av 80 konton är inblandat i penningtvätt.",
    "eval_cols": ["Anledning", "Flaggade konton", "Inblandade i penningtvätt",
                  "Hittar av de kända fallen", "Bättre än att gissa"],
    # ---------- Flagged accounts ----------
    "accounts_summary": ["Konton i urvalet", "Hög risk", "Medelrisk"],
    "accounts_hint": "Hög risk visas först. Klicka på en rad för att granska kontot.",
    "accounts_cols": {
        "risk_level": "Risknivå",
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
        "receivers": "Antal olika konton som kontot har skickat pengar till. Vanligt: 1.",
        "senders": "Antal olika konton som kontot har tagit emot pengar från. Vanligt: 2.",
        "cycle": "Antal steg innan pengarna kom tillbaka till kontot. Färre steg är en tydligare kedja.",
    },
    "download_label": "Ladda ner urvalet (CSV)",
    "download_file": "flaggade_konton.csv",
    # ---------- Account detail ----------
    "no_match": "Inga konton matchar filtren.",
    "select_account": "Välj konto (hög risk först)",
    "detail_metrics": ["Risknivå", "Bank", "Typ", "Innehavare"],
    "reasons_header": "Därför flaggades kontot",
    "reason_what": "Vad hände",
    "reason_normal": "Vad är normalt",
    "reason_why": "Varför är det misstänkt",
    "transactions_header": "Kontots transaktioner",
    "transactions_caption": "{n} transaktioner. Motparternas kontonummer är maskade.",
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
    "entity_cols": ["Typ i datan", "Svensk motsvarighet", "Förklaring"],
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
        ("**De flesta flaggade konton är inte penningtvätt.** Ungefär 3–12 av 100 flaggade konton är inblandade. "
        "Det låter lite, men eftersom bara 1 av 80 konton är inblandat totalt är reglerna ändå 3–10 gånger "
        "bättre än att välja konton på måfå."),
        "**Börja med Hög risk.** Där slår två regler till samtidigt, och då är träffsäkerheten nästan dubbelt så hög.",
        ("**Konton med väldigt många motparter** kan vara stora företag med många kunder eller leverantörer. "
        "De flaggas ofta utan att vara misstänkta."),
        "**En flaggning är en signal att granska kontot, inte ett bevis på brott.** Beslutet tas alltid av en utredare.",
    ],
    "limitations_header": "Begränsningar",
    "limitations": [
        "Datan är simulerad. Mönstren liknar verklig penningtvätt men är inte hämtade från en riktig bank.",
        "Belopp i olika valutor räknas inte om till en gemensam valuta, eftersom datan saknar växelkurser.",
        ("Regeln *Pengar går runt* letar efter kedjor med 2–3 steg. I datan finns kedjor med upp till 10 steg, "
        "så längre kedjor missas."),
        "Perioden är bara 18 dagar. Beteenden som utvecklas under längre tid går inte att se.",
        "Reglerna ser bara på antal motparter och kedjor, inte på beloppens storlek.",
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
            "Source: Swedish Economic Crime Authority, via the Swedish Police. About SEK 185 billion is criminal profit.",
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
    "sources_header": "Sources",
    "cta_text": "See which accounts have been flagged and why.",
    "cta_button": "Go to the overview",
    # ---------- Overview ----------
    "levels_expander": "How do I read the risk levels?",
    "levels_text": "**High risk** means that two of the rules are triggered at the same time. Such accounts "
    "are almost twice as often involved in money laundering and should be reviewed first.\n\n"
    "**Medium risk** means that one rule is triggered.\n\n"
    "A flag is a signal to review the account, not proof of a crime.",
    "looking_for": "What are we looking for?",
    "why_suspicious": "Why is it suspicious?",
    "status_header": "Current status",
    "metric_flagged": "Flagged accounts",
    "metric_high": "High risk, review first",
    "metric_medium": "Medium risk",
    "per_rule_header": "Why are accounts flagged?",
    "col_reason": "Reason",
    "col_accounts": "Number of accounts",
    "eval_header": "How often are the rules right?",
    "eval_caption": "Evaluated against known cases of money laundering in the data. "
    "About 1 in 80 accounts is involved in money laundering.",
    "eval_cols": ["Reason", "Flagged accounts", "Involved in laundering",
                  "Finds of the known cases", "Better than guessing"],
    # ---------- Flagged accounts ----------
    "accounts_summary": ["Accounts in selection", "High risk", "Medium risk"],
    "accounts_hint": "High risk is shown first. Click a row to review the account.",
    "accounts_cols": {
        "risk_level": "Risk level",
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
        "receivers": "Number of different accounts this account has sent money to. Typical: 1.",
        "senders": "Number of different accounts this account has received money from. Typical: 2.",
        "cycle": "Number of steps before the money came back to the account. Fewer steps is a clearer chain.",
    },
    "download_label": "Download the selection (CSV)",
    "download_file": "flagged_accounts.csv",
    # ---------- Account detail ----------
    "no_match": "No accounts match the filters.",
    "select_account": "Choose an account (high risk first)",
    "detail_metrics": ["Risk level", "Bank", "Type", "Holder"],
    "reasons_header": "Why the account was flagged",
    "reason_what": "What happened",
    "reason_normal": "What is normal",
    "reason_why": "Why it is suspicious",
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
        ("**Most flagged accounts are not money laundering.** About 3–12 in 100 flagged accounts are "
        "involved. That sounds low, but since only 1 in 80 accounts is involved overall, the rules are "
        "still 3–10 times better than picking accounts at random."),
        "**Start with High risk.** There, two rules are triggered at once, and the hit rate is almost twice as high.",
        ("**Accounts with very many counterparties** can be large companies with many customers or "
        "suppliers. They are often flagged without being suspicious."),
        "**A flag is a signal to review the account, not proof of a crime.** The decision is always made by an investigator.",
    ],
    "limitations_header": "Limitations",
    "limitations": [
        "The data is simulated. The patterns resemble real money laundering but do not come from a real bank.",
        "Amounts in different currencies are not converted to a common currency, since the data has no exchange rates.",
        ("The rule *Money goes in circles* looks for chains of 2–3 steps. The data contains chains of up to "
        "10 steps, so longer chains are missed."),
        "The period is only 18 days. Behaviour that develops over a longer time cannot be seen.",
        "The rules only look at the number of counterparties and chains, not at the size of the amounts.",
    ],
}

CONTENT = {"sv": SV, "en": EN}
