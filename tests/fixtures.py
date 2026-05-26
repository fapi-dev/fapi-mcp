"""Trimmed-down snapshots of real FAPI API responses (from probe data).

Source: /tmp/fapi_probe_results.json captured 2026-05-26 against
fapi.iisis.ru/fapi/v2. Trimmed to a few items per list for test brevity.
"""

ANALOG_LIST_RESPONSE = {
    "manufacturerList": {
        "mf": [
            {"i": 0, "ds": "MANN-FILTER", "da": "MANNFILTER", "dbi": 11617},
            {"i": 1, "ds": "ALCO", "da": "ALCO", "dbi": 12093},
            {"i": 2, "ds": "BOSCH", "da": "BOSCH", "dbi": 11837},
        ]
    },
    "productList": {
        "p": [
            {
                "i": 0, "mfi": 0, "ns": "w753", "n": "W 75/3",
                "d": "Oil filter", "sr": 12, "dbi": 16443296,
                "upd": 1738702800000,
            },
            {
                "i": 1, "mfi": 1, "ns": "sp1039", "n": "SP-1039",
                "d": "Oil filter", "sr": 5, "dbi": 16443297,
                "upd": 1738702800000,
            },
        ]
    },
    "analogList": {
        "a": [
            {
                "i": 277843256, "pri": 0, "si": 5, "di": 636,
                "_int": -1, "rm": 0, "rp": 3,
                "pi": 0, "mfi": 0, "ns": "w753",
                "pai": 1, "mfai": 1, "nsa": "sp1039",
            },
            {
                "i": 277843257, "pri": 0, "si": 4, "di": 600,
                "_int": -1, "rm": 1, "rp": 0,
                "pi": 0, "mfi": 0, "ns": "w753",
                "pai": 2, "mfai": 2, "nsa": "0451103333",
            },
        ]
    },
    "messageList": {"m": []},
}

MANUFACTURER_LIST_RESPONSE = {
    "mf": [
        {"i": 0, "ds": "MANN-FILTER", "da": "MANNFILTER", "dbi": 11617},
        {"i": 1, "ds": "BOSCH", "da": "BOSCH", "dbi": 11837},
    ],
    "al": [
        {"mfi": 0, "da": "MANN"},
        {"mfi": 0, "da": "MANN FILTER"},
    ],
}

PARAMETER_LIST_RESPONSE = {
    "p": [
        {"key": "Weight, g", "value": "200"},
        {"key": "Height, mm", "value": "100"},
    ]
}

APPLICABILITY_RESPONSE = {
    "manufacturerList": {
        "mf": [{"i": 0, "ds": "TOYOTA", "da": "TOYOTA", "dbi": 111}]
    },
    "modelList": {
        "m": [{"i": 0, "mfi": 0, "d": "CAMRY"}]
    },
    "modificationList": {
        "m": [
            {"i": 0, "mfi": 0, "mdi": 0, "d": "2.4i V6", "cb": 1325376000000},
        ]
    },
}

PRODUCT_NUMBER_LIST_RESPONSE = ["w753", "W753", "w 75/3", "w-753"]
