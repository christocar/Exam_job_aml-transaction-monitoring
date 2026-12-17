"""Pure formatting helpers for the AML dashboard.

No Streamlit or BigQuery imports, so every function can be unit tested
with pytest. All user-facing text exists in Swedish ("sv") and English
("en"); functions that return text take a ``lang`` argument.
"""

# Thresholds mirror the dbt vars in transform/dbt_project.yml.
FAN_OUT_THRESHOLD = 10
FAN_IN_THRESHOLD = 10
CYCLE_MAX_DAYS = 7

# Median counterparties per account in the full dataset (exploration, decision 012).
TYPICAL_RECEIVERS = 1
TYPICAL_SENDERS = 2

LANGUAGES = {"Svenska": "sv", "English": "en"}

RULES = {
    "is_fan_out": {"rule_name": "FAN-OUT", "label": {"sv": "Sprider pengar", "en": "Spreads money"}},
    "is_fan_in": {"rule_name": "FAN-IN", "label": {"sv": "Samlar in pengar", "en": "Collects money"}},
    "is_cycle": {"rule_name": "CYCLE", "label": {"sv": "Pengar går runt", "en": "Money goes in circles"}},
}

RISK_LEVEL_LABELS = {
    "sv": {"High": "Hög", "Medium": "Medel", "Low": "Låg", "Hub": "Navkonto"},
    "en": {"High": "High", "Medium": "Medium", "Low": "Low", "Hub": "Hub account"},
}

# Swedish names for the account holder types in the source data. Types
# without a documented meaning (Country, Direct) keep their source name.
ENTITY_TYPE_LABELS = {
    "sv": {
        "Corporation": "Aktiebolag",
        "Partnership": "Handelsbolag",
        "Sole Proprietorship": "Enskild firma",
        "Individual": "Privatperson",
    },
    "en": {},
}

DIRECTION_LABELS = {
    "sv": {"Utgående": "Utgående", "Inkommande": "Inkommande"},
    "en": {"Utgående": "Outgoing", "Inkommande": "Incoming"},
}

RULE_EXPLANATIONS = {
    "sv": [
        {
            "label": "Sprider pengar",
            "meaning": "Ett konto skickar pengar till väldigt många olika mottagare.",
            "example": "Konto A → B, C, D, E, F …",
            "why": "Att dela upp en stor summa i många små betalningar gör det svårare att se var pengarna kom ifrån.",
        },
        {
            "label": "Samlar in pengar",
            "meaning": "Ett konto tar emot pengar från väldigt många olika avsändare.",
            "example": "B, C, D, E, F … → Konto A",
            "why": "Små summor från många konton kan samlas ihop till en stor summa som sedan används eller flyttas vidare.",
        },
        {
            "label": "Pengar går runt",
            "meaning": "Pengar skickas i en kedja och kommer tillbaka till samma konto inom några dagar.",
            "example": "Konto A → B → C → A",
            "why": "Att låta pengar gå runt skapar transaktioner som ser verkliga ut men saknar ett riktigt syfte.",
        },
    ],
    "en": [
        {
            "label": "Spreads money",
            "meaning": "An account sends money to a very large number of different receivers.",
            "example": "Account A → B, C, D, E, F …",
            "why": "Splitting a large sum into many small payments makes it harder to see where the money came from.",
        },
        {
            "label": "Collects money",
            "meaning": "An account receives money from a very large number of different senders.",
            "example": "B, C, D, E, F … → Account A",
            "why": "Small sums from many accounts can be gathered into one large sum that is then spent or moved on.",
        },
        {
            "label": "Money goes in circles",
            "meaning": "Money is sent along a chain and returns to the same account within a few days.",
            "example": "Account A → B → C → A",
            "why": "Moving money in circles creates transactions that look real but have no genuine purpose.",
        },
    ],
}


def rule_label_by_name(rule_name: str, lang: str) -> str:
    """Return the plain-language label for a rule name such as 'FAN-IN'."""
    for rule in RULES.values():
        if rule["rule_name"] == rule_name:
            return rule["label"][lang]
    return rule_name


def fmt_int(value: int, lang: str = "sv") -> str:
    """Format an integer with a thousands separator: '5 078 345' (sv) or '5,078,345' (en)."""
    separator = " " if lang == "sv" else ","
    return f"{int(value):,}".replace(",", separator)


def fmt_per_hundred(share: float, lang: str = "sv") -> str:
    """Format a share between 0 and 1 as 'X av 100' (sv) or 'X in 100' (en)."""
    word = "av" if lang == "sv" else "in"
    return f"{round(share * 100)} {word} 100"


def fmt_times(value: float, lang: str = "sv") -> str:
    """Format a lift value as '8,4 gånger' (sv) or '8.4 times' (en)."""
    if lang == "sv":
        return f"{value:.1f}".replace(".", ",") + " gånger"
    return f"{value:.1f} times"


def rule_labels(row, lang: str = "sv") -> list[str]:
    """Return the labels of all rules that flagged the account."""
    return [rule["label"][lang] for col, rule in RULES.items() if row[col]]


def short_reason(row, lang: str = "sv") -> str:
    """One-line explanation of why the account was flagged."""
    parts = []
    if row["is_fan_out"]:
        n = fmt_int(row["fan_out_receivers"], lang)
        parts.append(
            f"Skickade till {n} olika mottagare (vanligt: {TYPICAL_RECEIVERS})"
            if lang == "sv"
            else f"Sent to {n} different receivers (typical: {TYPICAL_RECEIVERS})"
        )
    if row["is_fan_in"]:
        n = fmt_int(row["fan_in_senders"], lang)
        parts.append(
            f"Tog emot från {n} olika avsändare (vanligt: {TYPICAL_SENDERS})"
            if lang == "sv"
            else f"Received from {n} different senders (typical: {TYPICAL_SENDERS})"
        )
    if row["is_cycle"]:
        steps = int(row["shortest_cycle_length"])
        parts.append(
            f"Pengar kom tillbaka via {steps} steg inom {CYCLE_MAX_DAYS} dagar"
            if lang == "sv"
            else f"Money came back via {steps} steps within {CYCLE_MAX_DAYS} days"
        )
    return " · ".join(parts)


def detailed_reasons(row, lang: str = "sv") -> list[dict]:
    """Detailed explanations (title, what, normal, why), one per triggered rule."""
    reasons = []
    if row["is_fan_out"]:
        n = fmt_int(row["fan_out_receivers"], lang)
        if lang == "sv":
            reasons.append({
                "title": RULES["is_fan_out"]["label"]["sv"],
                "what": f"Kontot skickade pengar till {n} olika mottagare.",
                "normal": f"Ett vanligt konto skickar till {TYPICAL_RECEIVERS} mottagare. "
                f"Regeln slår till vid {FAN_OUT_THRESHOLD} eller fler.",
                "why": "Pengar som snabbt sprids till många konton kan vara ett sätt att dölja var de kommer ifrån.",
            })
        else:
            reasons.append({
                "title": RULES["is_fan_out"]["label"]["en"],
                "what": f"The account sent money to {n} different receivers.",
                "normal": f"A typical account sends to {TYPICAL_RECEIVERS} receiver. "
                f"The rule is triggered at {FAN_OUT_THRESHOLD} or more.",
                "why": "Money that is quickly spread across many accounts can be a way to hide where it came from.",
            })
    if row["is_fan_in"]:
        n = fmt_int(row["fan_in_senders"], lang)
        if lang == "sv":
            reasons.append({
                "title": RULES["is_fan_in"]["label"]["sv"],
                "what": f"Kontot tog emot pengar från {n} olika avsändare.",
                "normal": f"Ett vanligt konto tar emot från {TYPICAL_SENDERS} avsändare. "
                f"Regeln slår till vid {FAN_IN_THRESHOLD} eller fler.",
                "why": "Många små insättningar från olika konton kan vara pengar som samlas ihop efter att ha delats upp.",
            })
        else:
            reasons.append({
                "title": RULES["is_fan_in"]["label"]["en"],
                "what": f"The account received money from {n} different senders.",
                "normal": f"A typical account receives from {TYPICAL_SENDERS} senders. "
                f"The rule is triggered at {FAN_IN_THRESHOLD} or more.",
                "why": "Many small deposits from different accounts can be money being gathered after it was split up.",
            })
    if row["is_cycle"]:
        steps = int(row["shortest_cycle_length"])
        if lang == "sv":
            reasons.append({
                "title": RULES["is_cycle"]["label"]["sv"],
                "what": f"Pengar från kontot kom tillbaka via en kedja med {steps} steg.",
                "normal": f"Vanliga betalningar går åt ett håll. Regeln letar efter kedjor som sluter sig "
                f"inom {CYCLE_MAX_DAYS} dagar.",
                "why": "Pengar som går runt skapar transaktioner utan verkligt syfte och gör spåret svårare att följa.",
            })
        else:
            reasons.append({
                "title": RULES["is_cycle"]["label"]["en"],
                "what": f"Money from the account came back via a chain of {steps} steps.",
                "normal": f"Ordinary payments go in one direction. The rule looks for chains that close "
                f"within {CYCLE_MAX_DAYS} days.",
                "why": "Money moving in circles creates transactions with no real purpose and makes the trail harder to follow.",
            })
    return reasons


def fmt_amount(value: float, lang: str = "sv") -> str:
    """Format an amount rounded to whole units, with a thousands separator."""
    return fmt_int(round(value), lang)


def summarize_flag_amounts(per_currency) -> dict | None:
    """Summarize the transactions behind a flag.

    ``per_currency`` has one row per currency with the columns currency,
    transaction_count, amount, median_amount, largest_amount, first_at and
    last_at. Each transaction has one currency, so the counts add up to the
    number of distinct transactions. Amounts in different currencies are
    never added together; the main currency is the one with the largest
    amount. The median is the typical transaction, which a few huge
    transfers cannot distort the way they distort the sum.
    Returns None when there are no transactions.
    """
    if len(per_currency) == 0:
        return None
    ordered = per_currency.sort_values("amount", ascending=False)
    main = ordered.iloc[0]
    first_at = ordered["first_at"].min()
    last_at = ordered["last_at"].max()
    return {
        "transaction_count": int(ordered["transaction_count"].sum()),
        "main_currency": main["currency"],
        "main_amount": float(main["amount"]),
        "main_median": float(main["median_amount"]),
        "main_largest": float(main["largest_amount"]),
        "other_amounts": [(row["currency"], float(row["amount"])) for _, row in ordered.iloc[1:].iterrows()],
        "first_date": first_at.date(),
        "last_date": last_at.date(),
        "days": (last_at.date() - first_at.date()).days + 1,
    }


def entity_type_label(entity_type: str, lang: str = "sv") -> str:
    """Return the display name of an account holder type."""
    return ENTITY_TYPE_LABELS[lang].get(entity_type, entity_type)


def account_option_label(row, lang: str = "sv") -> str:
    """One-line description of an account for the account picker.

    Example: 'Hög · Privatperson · First Bank · Samlar in pengar · ACC-000CA1B2C3D4'.
    The picker can be searched by typing, so every part is searchable.
    """
    parts = [
        RISK_LEVEL_LABELS[lang][row["risk_level"]],
        entity_type_label(row["entity_type"], lang),
        row["bank_name"],
        ", ".join(rule_labels(row, lang)),
        row["account_ref"],
    ]
    return " · ".join(parts)


def combination_label(rule_combination: str, lang: str = "sv") -> str:
    """Plain-language label for a rule combination such as 'FAN-OUT+FAN-IN'."""
    return " + ".join(rule_label_by_name(name, lang) for name in rule_combination.split("+"))
    


def threshold_change(current, selected) -> dict:
    """Compare a chosen threshold with today's threshold for one rule.

    ``current`` and ``selected`` are rows of rule_threshold_sensitivity.
    ``accounts_per_case`` is how many extra accounts must be reviewed per
    extra laundering account found (or saved per case missed). It is None
    when the number of laundering accounts does not change.
    """
    extra_accounts = int(selected["flagged_accounts"]) - int(current["flagged_accounts"])
    extra_cases = int(selected["flagged_laundering_accounts"]) - int(current["flagged_laundering_accounts"])
    accounts_per_case = round(abs(extra_accounts / extra_cases)) if extra_cases else None
    return {
        "extra_accounts": extra_accounts,
        "extra_cases": extra_cases,
        "accounts_per_case": accounts_per_case,
    }
