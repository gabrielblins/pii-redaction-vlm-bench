"""Synthetic documents with inline PII markup.

Templates return a list of lines. PII is written as [[LABEL:subtype|value]].
Line prefixes pick the visual style:  "# " title, "## " heading, "| " monospace,
"> " chat bubble (left), "< " chat bubble (right), "" body; "" alone = blank line.

Every template also plants *hard negatives* that look like PII but are not
(company tax IDs, order numbers, issue dates, business phones) so that
over-redaction is measurable.
"""
from __future__ import annotations

import random

from faker import Faker

from ..taxonomy import strip_accents


def _cpf(r: random.Random) -> str:
    d = [r.randint(0, 9) for _ in range(9)]
    for n in (10, 11):
        s = sum(v * (n - i) for i, v in enumerate(d))
        d.append((s * 10 % 11) % 10)
    s = "".join(map(str, d))
    return f"{s[:3]}.{s[3:6]}.{s[6:9]}-{s[9:]}" if r.random() < 0.8 else s


def _digits(r: random.Random, pattern: str) -> str:
    return "".join(str(r.randint(0, 9)) if c == "#" else c for c in pattern)


def _letters(r: random.Random, n: int) -> str:
    return "".join(r.choice("ABCDEFGHJKLMNPQRSTUVWXYZ") for _ in range(n))


class Persona:
    """One fake person plus the non-personal context around them."""

    def __init__(self, lang: str, r: random.Random, fk: Faker):
        self.lang, br = lang, lang == "pt"
        self.first, self.last = fk.first_name(), fk.last_name()
        self.name = f"{self.first} {self.last}" + (f" {fk.last_name()}" if br and r.random() < 0.6 else "")
        # first+last instead of fk.name(): Faker sometimes prepends "Dr."/"Sra.", and a title is not PII
        self.other = f"{fk.first_name()} {fk.last_name()}"  # a second person (relative, friend)
        self.doctor = f"{fk.first_name()} {fk.last_name()}"
        self.place = r.choice(['São Paulo', 'Fortaleza', 'Recife', 'Curitiba', 'Belo Horizonte'] if br
                              else ['Chicago', 'Austin', 'Denver', 'Seattle', 'Boston'])  # sender's city, not personal
        slug = strip_accents(f"{self.first}.{self.last}").lower().replace(" ", "")
        self.email = f"{slug}{r.randint(1, 99)}@{r.choice(['gmail.com', 'outlook.com', 'yahoo.com', 'uol.com.br' if br else 'icloud.com'])}"
        self.user = f"{slug.replace('.', '_')}{r.randint(10, 999)}"
        self.password = fk.password(length=r.randint(9, 12))
        self.card = _digits(r, "#### #### #### ####")
        y, m, d = r.randint(1950, 2006), r.randint(1, 12), r.randint(1, 28)
        if br:
            self.phone = _digits(r, r.choice(["(##) 9####-####", "+55 ## 9####-####", "## 9####-####"]))
            self.gov, self.gov_name = _cpf(r), "CPF"
            self.gov2, self.gov2_name = _digits(r, "##.###.###-#"), "RG"
            self.birth = f"{d:02d}/{m:02d}/{y}"
            self.street = f"{fk.street_name()}, {fk.building_number()}"
            self.city = f"{fk.bairro()}, {fk.city()} - {fk.estado_sigla()}"
            self.zip = _digits(r, "#####-###")
            self.account = _digits(r, "#####-#")
            self.plate = f"{_letters(r, 3)}{r.randint(0, 9)}{_letters(r, 1)}{r.randint(10, 99)}"
            self.company_id = _digits(r, "##.###.###/0001-##")  # CNPJ: not personal
            self.company_phone = _digits(r, "0800 ### ####")
            self.money = f"R$ {r.randint(40, 4999)},{r.randint(0, 99):02d}"
            self.issue = f"{r.randint(1, 28):02d}/{r.randint(1, 12):02d}/2026"
        else:
            self.phone = _digits(r, r.choice(["(###) ###-####", "+1 ###-###-####", "###-###-####"]))
            self.gov, self.gov_name = _digits(r, "###-##-####"), "SSN"
            self.gov2, self.gov2_name = f"{_letters(r, 1)}{_digits(r, '###-####-####')}", "Driver License"
            self.birth = f"{m:02d}/{d:02d}/{y}"
            self.street = fk.street_address()
            self.city = f"{fk.city()}, {fk.state_abbr()}"
            self.zip = fk.postcode()
            self.account = _digits(r, "#########")
            self.plate = f"{_letters(r, 3)}-{_digits(r, '####')}"
            self.company_id = _digits(r, "##-#######")  # EIN: not personal
            self.company_phone = _digits(r, "1-800-###-####")
            self.money = f"$ {r.randint(40, 4999)}.{r.randint(0, 99):02d}"
            self.issue = f"{r.randint(1, 12):02d}/{r.randint(1, 28):02d}/2026"
        # Company names avoid person-like surnames (Faker's "Santos", "Freitas Brito - EI"), which would
        # make a PERSON prediction on the letterhead arguably right and the negative unfair.
        self.company = (f"{r.choice(['Horizonte', 'Atlântica', 'Aurora', 'Vale Verde', 'Pioneira', 'Nova Era', 'Litoral', 'Planalto'])} "
                        f"{r.choice(['Serviços', 'Telecom', 'Seguros', 'Energia', 'Saúde', 'Logística'])} "
                        f"{r.choice(['Ltda.', 'S.A.'])}" if br else
                        f"{r.choice(['Northwind', 'Bluepeak', 'Evergreen', 'Summit', 'Harbor', 'Redwood', 'Lakeside', 'Pinnacle'])} "
                        f"{r.choice(['Services', 'Telecom', 'Insurance', 'Energy', 'Health', 'Logistics'])} "
                        f"{r.choice(['Inc.', 'LLC'])}")
        self.order = _digits(r, "####-######")
        self.mrn = _digits(r, "PR-#######")


def P(label: str, value: str, sub: str = "") -> str:
    return f"[[{label}{':' + sub if sub else ''}|{value}]]"


# --------------------------------------------------------------------- pt-BR
def form_pt(p: Persona, r: random.Random) -> list[str]:
    out = [f"# {p.company}", f"CNPJ {p.company_id}  |  SAC {p.company_phone}", "",
           "## FICHA CADASTRAL DE CLIENTE", f"Protocolo: {p.order}        Data de emissão: {p.issue}", "",
           f"Nome completo: {P('PERSON', p.name)}",
           f"Data de nascimento: {P('BIRTH_DATE', p.birth)}",
           f"CPF: {P('GOV_ID', p.gov, 'cpf')}        RG: {P('GOV_ID', p.gov2, 'rg')}",
           f"Nome da mãe: {P('PERSON', p.other)}",
           f"Endereço: {P('ADDRESS', p.street)}",
           f"Bairro/Cidade: {P('ADDRESS', p.city)}        CEP: {P('ADDRESS', p.zip)}",
           f"Telefone: {P('PHONE', p.phone)}",
           f"E-mail: {P('EMAIL', p.email)}"]
    if r.random() < 0.6:
        out += ["", "## DADOS BANCÁRIOS", f"Banco: 341   Agência: 0{r.randint(100, 999)}   Conta corrente: {P('FINANCIAL', p.account, 'account')}"]
    if r.random() < 0.5:
        out += [f"Veículo cadastrado: placa {P('OTHER_ID', p.plate, 'plate')}"]
    out += ["", "Declaro que as informações acima são verdadeiras e autorizo o tratamento dos meus dados "
                "pessoais nos termos da Lei nº 13.709/2018 (LGPD).", "", "",
            "______________________________", "Assinatura do titular"]
    return out


def letter_pt(p: Persona, r: random.Random) -> list[str]:
    return [f"# {p.company}", f"CNPJ {p.company_id}", "", f"{p.place}, {p.issue}", "",
            f"Ref.: Notificação nº {p.order}", "",
            f"Prezado(a) Sr(a). {P('PERSON', p.name)},", "",
            f"Informamos que identificamos uma divergência no cadastro vinculado ao CPF {P('GOV_ID', p.gov, 'cpf')}. "
            f"Em nossos registros consta o endereço {P('ADDRESS', p.street)}, {P('ADDRESS', p.city)}, "
            f"CEP {P('ADDRESS', p.zip)}, e o telefone de contato {P('PHONE', p.phone)}.", "",
            f"Solicitamos que confirme seus dados respondendo para o e-mail {P('EMAIL', p.email)} cadastrado "
            f"ou entrando em contato com nossa central pelo número {p.company_phone} em até 10 dias úteis. "
            f"Caso o titular não seja localizado, a correspondência será encaminhada a {P('PERSON', p.other)}, "
            "indicado(a) como contato de emergência.", "",
            f"O valor em aberto é de {p.money}, referente ao pedido {p.order}.", "",
            "Atenciosamente,", "", "Central de Relacionamento", p.company]


def invoice_pt(p: Persona, r: random.Random) -> list[str]:
    items = [(f"{_letters(r, 2)}-{r.randint(1000, 9999)}", r.choice(["Mensalidade", "Taxa de serviço", "Instalação", "Equipamento", "Frete"]),
              f"R$ {r.randint(20, 900)},{r.randint(0, 99):02d}") for _ in range(r.randint(2, 4))]
    out = [f"# {p.company}", f"CNPJ {p.company_id}  -  Atendimento {p.company_phone}", "",
           f"## RECIBO / NOTA DE SERVIÇO Nº {p.order}", f"Emissão: {p.issue}", "",
           "## TOMADOR", f"Cliente: {P('PERSON', p.name)}", f"CPF: {P('GOV_ID', p.gov, 'cpf')}",
           f"Endereço: {P('ADDRESS', p.street)} - {P('ADDRESS', p.city)} - CEP {P('ADDRESS', p.zip)}",
           f"Contato: {P('PHONE', p.phone)} / {P('EMAIL', p.email)}", "", "## ITENS"]
    out += [f"| {c:<9} {d:<18} {v:>12}" for c, d, v in items]
    out += ["", f"| TOTAL {p.money:>33}", "", "## PAGAMENTO",
            f"Cartão de crédito final {P('FINANCIAL', p.card, 'card')}" if r.random() < 0.5
            else f"Débito em conta corrente {P('FINANCIAL', p.account, 'account')}",
            "", "Documento emitido eletronicamente. Guarde este recibo."]
    return out


def medical_pt(p: Persona, r: random.Random) -> list[str]:
    drug = r.choice(["Losartana 50 mg", "Amoxicilina 500 mg", "Metformina 850 mg", "Omeprazol 20 mg"])
    return [f"# {p.company}", f"CNPJ {p.company_id}  -  Tel. {p.company_phone}", "",
            "## RECEITUÁRIO MÉDICO", f"Data: {p.issue}        Prontuário: {P('OTHER_ID', p.mrn, 'medical_record')}", "",
            f"Paciente: {P('PERSON', p.name)}",
            f"Nascimento: {P('BIRTH_DATE', p.birth)}        CPF: {P('GOV_ID', p.gov, 'cpf')}",
            f"Endereço: {P('ADDRESS', p.street)}, {P('ADDRESS', p.city)}",
            f"Telefone: {P('PHONE', p.phone)}", "",
            "## PRESCRIÇÃO", f"1. {drug} - tomar 1 comprimido a cada 12 horas por 30 dias.",
            "2. Retorno em 30 dias com exames de sangue (hemograma, glicemia de jejum).", "",
            f"Responsável/acompanhante: {P('PERSON', p.other)}", "", "",
            "______________________________", f"Dr(a). {P('PERSON', p.doctor)}", "Médico(a) responsável"]


def chat_pt(p: Persona, r: random.Random) -> list[str]:
    friend = p.other.split()[0]
    return [f"# {P('PERSON', p.other)}", "online", "",
            f"> Oi {P('PERSON', p.first)}, tudo bem? Preciso dos seus dados pra fechar a reserva",
            "< Oi! Claro, manda o que precisa",
            "> Nome completo, CPF e data de nascimento",
            f"< {P('PERSON', p.name)}",
            f"< cpf {P('GOV_ID', p.gov, 'cpf')}, nasci em {P('BIRTH_DATE', p.birth)}",
            "> Perfeito. E o endereço pra entrega do voucher?",
            f"< {P('ADDRESS', p.street)}, {P('ADDRESS', p.city)}. CEP {P('ADDRESS', p.zip)}",
            f"> Anotado. O total ficou {p.money}, reserva {p.order}",
            f"< Pode mandar a cobrança no meu email {P('EMAIL', p.email)}",
            f"< qualquer coisa me liga no {P('PHONE', p.phone)}",
            f"> Fechado! Ah, o login do portal é {P('CREDENTIAL', p.user, 'username')} e a senha provisória {P('CREDENTIAL', p.password, 'password')}",
            f"< Valeu {P('PERSON', friend)}!"]


# --------------------------------------------------------------------- en-US
def form_en(p: Persona, r: random.Random) -> list[str]:
    out = [f"# {p.company}", f"EIN {p.company_id}  |  Support {p.company_phone}", "",
           "## CUSTOMER REGISTRATION FORM", f"Reference: {p.order}        Issue date: {p.issue}", "",
           f"Full name: {P('PERSON', p.name)}",
           f"Date of birth: {P('BIRTH_DATE', p.birth)}",
           f"SSN: {P('GOV_ID', p.gov, 'ssn')}        Driver license: {P('GOV_ID', p.gov2, 'driver_license')}",
           f"Emergency contact: {P('PERSON', p.other)}",
           f"Address: {P('ADDRESS', p.street)}",
           f"City/State: {P('ADDRESS', p.city)}        ZIP: {P('ADDRESS', p.zip)}",
           f"Phone: {P('PHONE', p.phone)}",
           f"E-mail: {P('EMAIL', p.email)}"]
    if r.random() < 0.6:
        out += ["", "## BANK DETAILS", f"Routing: 0210000{r.randint(10, 99)}   Checking account: {P('FINANCIAL', p.account, 'account')}"]
    if r.random() < 0.5:
        out += [f"Registered vehicle: plate {P('OTHER_ID', p.plate, 'plate')}"]
    out += ["", "I certify that the information above is true and I consent to the processing of my "
                "personal data for the purposes described in the privacy notice.", "", "",
            "______________________________", "Signature"]
    return out


def letter_en(p: Persona, r: random.Random) -> list[str]:
    return [f"# {p.company}", f"EIN {p.company_id}", "", f"{p.place}, {p.issue}", "",
            f"Re: Notice no. {p.order}", "",
            f"Dear {P('PERSON', p.name)},", "",
            f"We have identified a discrepancy in the account linked to SSN {P('GOV_ID', p.gov, 'ssn')}. "
            f"Our records show the address {P('ADDRESS', p.street)}, {P('ADDRESS', p.city)} "
            f"{P('ADDRESS', p.zip)}, and the contact phone {P('PHONE', p.phone)}.", "",
            f"Please confirm your details by replying from your registered e-mail {P('EMAIL', p.email)} "
            f"or by calling our help desk at {p.company_phone} within 10 business days. "
            f"If you cannot be reached, this notice will be forwarded to {P('PERSON', p.other)}, "
            "listed as your emergency contact.", "",
            f"The outstanding balance is {p.money}, for order {p.order}.", "",
            "Sincerely,", "", "Customer Relations", p.company]


def invoice_en(p: Persona, r: random.Random) -> list[str]:
    items = [(f"{_letters(r, 2)}-{r.randint(1000, 9999)}", r.choice(["Monthly plan", "Service fee", "Installation", "Equipment", "Shipping"]),
              f"$ {r.randint(20, 900)}.{r.randint(0, 99):02d}") for _ in range(r.randint(2, 4))]
    out = [f"# {p.company}", f"EIN {p.company_id}  -  Support {p.company_phone}", "",
           f"## INVOICE No. {p.order}", f"Issued: {p.issue}", "",
           "## BILL TO", f"Customer: {P('PERSON', p.name)}", f"SSN: {P('GOV_ID', p.gov, 'ssn')}",
           f"Address: {P('ADDRESS', p.street)}, {P('ADDRESS', p.city)} {P('ADDRESS', p.zip)}",
           f"Contact: {P('PHONE', p.phone)} / {P('EMAIL', p.email)}", "", "## ITEMS"]
    out += [f"| {c:<9} {d:<18} {v:>12}" for c, d, v in items]
    out += ["", f"| TOTAL {p.money:>33}", "", "## PAYMENT",
            f"Credit card {P('FINANCIAL', p.card, 'card')}" if r.random() < 0.5
            else f"Direct debit from account {P('FINANCIAL', p.account, 'account')}",
            "", "This document was issued electronically. Keep it for your records."]
    return out


def medical_en(p: Persona, r: random.Random) -> list[str]:
    drug = r.choice(["Losartan 50 mg", "Amoxicillin 500 mg", "Metformin 850 mg", "Omeprazole 20 mg"])
    return [f"# {p.company}", f"EIN {p.company_id}  -  Phone {p.company_phone}", "",
            "## PRESCRIPTION", f"Date: {p.issue}        Record no.: {P('OTHER_ID', p.mrn, 'medical_record')}", "",
            f"Patient: {P('PERSON', p.name)}",
            f"DOB: {P('BIRTH_DATE', p.birth)}        SSN: {P('GOV_ID', p.gov, 'ssn')}",
            f"Address: {P('ADDRESS', p.street)}, {P('ADDRESS', p.city)}",
            f"Phone: {P('PHONE', p.phone)}", "",
            "## RX", f"1. {drug} - take 1 tablet every 12 hours for 30 days.",
            "2. Follow-up in 30 days with blood work (CBC, fasting glucose).", "",
            f"Guardian/companion: {P('PERSON', p.other)}", "", "",
            "______________________________", f"Dr. {P('PERSON', p.doctor)}", "Attending physician"]


def chat_en(p: Persona, r: random.Random) -> list[str]:
    friend = p.other.split()[0]
    return [f"# {P('PERSON', p.other)}", "online", "",
            f"> Hi {P('PERSON', p.first)}, how are you? I need your details to close the booking",
            "< Hey! Sure, what do you need",
            "> Full name, SSN and date of birth",
            f"< {P('PERSON', p.name)}",
            f"< ssn {P('GOV_ID', p.gov, 'ssn')}, born {P('BIRTH_DATE', p.birth)}",
            "> Perfect. And the address for the voucher?",
            f"< {P('ADDRESS', p.street)}, {P('ADDRESS', p.city)} {P('ADDRESS', p.zip)}",
            f"> Got it. The total is {p.money}, booking {p.order}",
            f"< You can send the bill to my email {P('EMAIL', p.email)}",
            f"< anything just call me at {P('PHONE', p.phone)}",
            f"> Done! Btw the portal login is {P('CREDENTIAL', p.user, 'username')} and the temp password is {P('CREDENTIAL', p.password, 'password')}",
            f"< Thanks {P('PERSON', friend)}!"]


TEMPLATES = {
    "pt": {"form": form_pt, "letter": letter_pt, "invoice": invoice_pt, "medical": medical_pt, "chat": chat_pt},
    "en": {"form": form_en, "letter": letter_en, "invoice": invoice_en, "medical": medical_en, "chat": chat_en},
}
