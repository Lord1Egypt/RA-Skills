"""Data tables for profile_pii.py (moved out to keep the script small; edit them here)."""
import re

FIRST = set("""james john robert michael william david richard joseph thomas charles christopher daniel matthew anthony mark donald
steven paul andrew joshua kenneth kevin brian george timothy ronald jason edward jeffrey ryan jacob gary nicholas eric jonathan
stephen larry justin scott brandon benjamin samuel gregory alexander patrick frank raymond jack dennis jerry tyler aaron jose adam
nathan henry zachary douglas peter kyle noah ethan jeremy walter christian keith roger terry austin sean gerald carl harold dylan
arthur lawrence jordan jesse bryan billy bruce gabriel joe logan alan juan albert willie elijah wayne randy vincent mason roy ralph
bobby russell bradley philip eugene mary patricia jennifer linda elizabeth barbara susan jessica sarah karen lisa nancy betty
sandra margaret ashley kimberly emily donna michelle carol amanda melissa deborah stephanie dorothy rebecca sharon laura cynthia
amy kathleen angela shirley brenda emma anna pamela nicole samantha katherine christine helen debra rachel carolyn janet maria
catherine heather diane olivia julie joyce victoria ruth virginia lauren kelly christina joan evelyn judith andrea hannah megan
cheryl jacqueline martha madison teresa gloria sara janice ann kathryn abigail sophia frances jean alice judy isabella julia grace
amber denise danielle marilyn beverly charlotte natalie theresa diana brittany doris kayla alexis lori marie priya raj wei li
mohammed fatima aisha omar yusuf ahmed ali hassan chen ming jin sofia lucia carlos luis ana jorge miguel diego elena ivan olga
oliver harry george amelia isla ava mia freya poppy liam lucy chloe ella sienna ruby""".split())

LAST = set("""smith johnson williams brown jones garcia miller davis rodriguez martinez hernandez lopez gonzalez wilson anderson thomas
taylor moore jackson martin lee perez thompson white harris sanchez clark ramirez lewis robinson walker young allen king wright scott
torres nguyen hill flores green adams nelson baker hall rivera campbell mitchell carter roberts gomez phillips evans turner diaz
parker cruz edwards collins reyes stewart morris morales murphy cook rogers gutierrez ortiz morgan cooper peterson bailey reed kelly
howard ramos kim cox ward richardson watson brooks chavez wood james bennett gray mendoza ruiz hughes price alvarez castillo sanders
patel myers long ross foster jimenez powell jenkins perry russell sullivan bell coleman butler henderson barnes gonzales fisher
vasquez simmons romero jordan patterson alexander hamilton graham reynolds griffin wallace moreno west cole hayes bryant herrera
gibson ellis tran medina aguilar stevens murray ford castro marshall owens harrison fernandez mcdonald woods washington kennedy
wells vargas henry chen freeman webb tucker guzman burns crawford olson simpson porter hunter gordon mendez silva shaw snyder mason
dixon munoz hunt hicks holmes palmer wagner black robertson boyd rose stone salazar fox warren mills meyer rice schmidt garza daniels
ferguson nichols stephens soto weaver ryan gardner payne grant dunn kelley spencer hawkins arnold pierce hansen peters santos hart
bradley knight elliott cunningham duncan armstrong hudson carroll lane riley andrews alvarado ray delgado berry perkins hoffman
singh khan ali ahmed shah wang li zhang liu yang huang zhao wu zhou xu sun ma zhu hu guo lin he gao luo okafor adeyemi""".split())

RX = {
    "email": re.compile(r"\b[\w.+'-]+@[\w-]+(?:\.[\w-]+)+\b"),
    "us_ssn": re.compile(r"\b(?!000|666|9\d\d)\d{3}-(?!00)\d{2}-(?!0000)\d{4}\b"),
    "uk_nino": re.compile(r"\b(?!BG|GB|NK|KN|TN|NT|ZZ)[A-CEGHJ-PR-TW-Z][A-CEGHJ-NPR-TW-Z] ?\d{2} ?\d{2} ?\d{2} ?[A-D]\b", re.I),
    "card_number": re.compile(r"\b(?:\d[ -]?){12,18}\d\b"),
    "iban": re.compile(r"\b[A-Z]{2}\d{2}(?: ?[A-Z0-9]{4}){2,7}(?: ?[A-Z0-9]{1,4})?\b"),
    "phone": re.compile(r"(?:(?<!\w)(?<!\d\.)(?:\+?\d{1,3}[ .-]?)?(?:\(\d{2,5}\)[ .-]?)?\d{2,5}[ .-]?\d{3,6}(?:[ .-]?\d{3,4})?(?!\w|\.\d)|(?<![\w.])(?:\+\d{1,3}[ .]?(?:\(0\)[ .]?)?|0)\d{1,4}(?:[ .]\d{2,4}){2,5}(?![\w.]|\.\d))"),
    "ip_address": re.compile(r"\b(?:\d{1,3}\.){3}\d{1,3}\b"),
    "uk_sort_code": re.compile(r"^\d{2}-\d{2}-\d{2}$"),
    "bank_details": re.compile(r"^\d{2}-\d{2}-\d{2}[ /]+\d{8}$"),
    "vehicle_id": re.compile(r"^(?:[A-Z]{2}\d{2} ?[A-Z]{3}|[A-HJ-NPR-Z0-9]{17})$"),
    "postcode": re.compile(r"^(?:[A-Z]{1,2}\d[A-Z\d]? ?\d[A-Z]{2}|\d{5}(?:-\d{4})?)$", re.I),
    "street_address": re.compile(r"\b\d{1,5}[A-Za-z]? [A-Za-z0-9 .'-]{2,40} (?:st|street|rd|road|ave|avenue|ln|lane|dr|drive|ct|court|blvd|way|pl|place|close|crescent|terrace|gardens|sq|square)\b\.?", re.I),
    "date": re.compile(r"^(?:\d{4}-\d{1,2}-\d{1,2}|\d{1,2}[/.-]\d{1,2}[/.-]\d{2,4})(?:[ T]\d{1,2}:\d{2}(?::\d{2})?)?$"),
}

NAMEHINT = [
    ("email", r"e-?mail|courriel|correo"), ("phone", r"phone|mobile|\btel\b|cell|contact_?no|telefon|telefono|handy|movil|portable|cellulare|mobiel"), ("us_ssn", r"\bssn\b|social_?sec|\btin\b"), ("national_id", r"steuer_?id|steuernummer|sozialvers|\bnir\b|securite_?sociale|\bdni\b|\bnif\b|\bnie\b|codice_?fiscale|\bbsn\b|national_?id|passport|reisepass|pasaporte"),
    ("uk_nino", r"\bnin?o?\b|ni_?(?:no|num)|national_?ins"), ("card_number", r"card_?(?:no|num|number)?\b|\bpan\b|cc_?num"),
    ("iban", r"iban"), ("uk_sort_code", r"sort_?code"), ("account_number", r"acc(?:oun)?t_?(?:no|num|number)\b|\bacct\b"),
    ("ip_address", r"\bip\b|ip_?addr"), ("date_of_birth", r"\bdob\b|birth|born|geburt|naissance|nacimiento|nascita|geboorte"), ("first_name", r"first_?n(?:a)?me|name_first|given|forename|fname|vorname|prenom|voornaam|^nombre$|^nome$"),
    ("last_name", r"last_?n(?:a)?me|name_last|surname|family_?name|lname|nachname|familienname|^nom$|nom_de_famille|apellidos?|cognome|achternaam"), ("full_name", r"(?:^|_)(?:full_?)?n(?:a)?me$|holder|claimant|customer_?n(?:a)?me|cardholder|beneficiary|insured|party|driver|payee|employee_?n|patient_?n|member_?n(?:a)?me|nombre_completo|nom_complet|nome_completo|kunde|titulaire|display_?name"),
    ("vehicle_id", r"\bvrm\b|\bvin\b|reg(?:istration)?_?(?:no|num|mark)?$|number_?plate|\bplate\b"),
    ("street_address", r"addr|street|line_?1|line_?2|adresse|anschrift|strasse|direccion|indirizzo|\brue\b|calle"), ("postcode", r"post_?code|zip|postal|\bplz\b|postleitzahl|code_?postal|\bcap\b|\bcp\b"), ("city", r"\bcity\b|town|\bort\b|wohnort|stadt|ville|ciudad|citta|localidad"),
    ("gender", r"gender|\bsex\b|geschlecht|sexe|sexo|genere"),
    ("sensitive", r"smok|health|medical|diagnos|injur|illness|disab|condition|religio|ethnic|\brace\b|union|criminal|convict|sexual|biometric"),
    ("occupation", r"occupation|\bjob\b|job_?title|profession|employer"), ("free_text", r"note|comment|memo|description|message|remark|narrative|text|summary|body|notiz|bemerkung|kommentar|nachricht|remarque|commentaire|nota|observaciones|mensaje|opmerking"),
]

ACTIONS = {"sensitive": "redact", "occupation": "generalise_rare", "vehicle_id": "fake_digits", "national_id": "fake_id_auto", "email": "fake_email", "phone": "fake_phone", "us_ssn": "fake_ssn", "uk_nino": "fake_nino", "card_number": "fake_card",
           "iban": "fake_iban", "uk_sort_code": "fake_digits", "account_number": "fake_digits", "ip_address": "fake_ip",
           "date_of_birth": "shift_date", "date": "keep", "first_name": "fake_first_name", "last_name": "fake_last_name",
           "full_name": "fake_full_name", "street_address": "fake_address", "postcode": "generalise_postcode", "city": "keep",
           "gender": "keep", "free_text": "scrub_text", "identifier": "pseudonymise", "other": "keep"}
