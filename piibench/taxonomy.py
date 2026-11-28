"""Unified PII taxonomy shared by every dataset, prompt and metric."""
from __future__ import annotations

import re
import unicodedata

LABELS = {
    "PERSON": "Full or partial name of a natural person",
    "EMAIL": "E-mail address of a person",
    "PHONE": "Personal phone / mobile number",
    "ADDRESS": "Postal address of a person (street, number, district, city, postcode)",
    "BIRTH_DATE": "Date of birth of a person (not other dates)",
    "GOV_ID": "Government-issued personal identifier (CPF, RG, CNH, SSN, passport, voter ID...)",
    "FINANCIAL": "Personal financial identifier (credit-card number, bank account, IBAN, PIX key)",
    "CREDENTIAL": "Username, password or other login secret",
    "OTHER_ID": "Other personal identifier (licence plate, medical record number, IP address...)",
}

# Loose aliases that models (and source datasets) tend to emit -> unified label.
_ALIASES = {
    "PERSON": ["name", "person", "per", "full_name", "fullname", "first_name", "firstname",
               "last_name", "lastname", "surname", "given_name", "givenname", "middlename",
               "nome", "pessoa", "patient", "name_student"],
    "EMAIL": ["email", "e-mail", "email_address", "mail"],
    "PHONE": ["phone", "phone_number", "phonenumber", "telephone", "telephonenum", "tel",
              "mobile", "cellphone", "telefone", "celular", "phone_num", "fax"],
    "ADDRESS": ["address", "street", "street_address", "streetaddress", "location", "city",
                "state", "zip", "zipcode", "postcode", "cep", "endereco", "endereço",
                "buildingnum", "buildingnumber", "secondaryaddress", "county"],
    "BIRTH_DATE": ["birth_date", "birthdate", "dob", "date_of_birth", "dateofbirth",
                   "data_nascimento", "nascimento", "birthday"],
    "GOV_ID": ["gov_id", "id", "id_number", "idcard", "idcardnum", "national_id", "ssn",
               "socialnum", "social_security_number", "cpf", "rg", "cnh", "passport",
               "passportnum", "passport_number", "driver_license", "driverlicense",
               "driverlicensenum", "taxnum", "tax_id", "id_num", "titulo_eleitor", "pis",
               "document_number"],
    "FINANCIAL": ["financial", "credit_card", "creditcard", "creditcardnumber", "card_number",
                  "cardnumber", "iban", "bank_account", "account", "accountnumber", "accountnum",
                  "account_number", "pix", "bic", "swift", "cvv", "creditcardcvv", "routing_number"],
    "CREDENTIAL": ["credential", "username", "user_name", "password", "login", "senha", "pin",
                   "api_key", "secret"],
    "OTHER_ID": ["other_id", "license_plate", "licenseplate", "plate", "placa", "ip", "ip_address",
                 "ipv4", "ipv6", "mac", "medical_record", "mrn", "vehicle", "vehiclevin",
                 "vehiclevrm", "url", "url_personal", "imei"],
}
_LOOKUP = {a: lab for lab, aliases in _ALIASES.items() for a in aliases}
_LOOKUP.update({lab.lower(): lab for lab in LABELS})


def canon_label(raw: str | None) -> str:
    """Map a free-form label to the unified taxonomy ('OTHER_ID' when unknown)."""
    if not raw:
        return "OTHER_ID"
    key = re.sub(r"[^a-z0-9]+", "_", strip_accents(str(raw)).lower()).strip("_")
    key = re.sub(r"^[bi]_", "", key)  # BIO prefixes
    if key in _LOOKUP:
        return _LOOKUP[key]
    for alias, lab in sorted(_LOOKUP.items(), key=lambda kv: -len(kv[0])):
        if len(alias) >= 4 and alias in key:
            return lab
    return "OTHER_ID"


def strip_accents(s: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFKD", s) if not unicodedata.combining(c))


def norm_value(s: str) -> str:
    """Comparison key for PII values: accent-less, case-less, alphanumerics only."""
    return re.sub(r"[^a-z0-9]+", "", strip_accents(s).lower())
