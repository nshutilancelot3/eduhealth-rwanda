"""Kinyarwanda and English interface text (FR 1.4, NFR 5).

Kinyarwanda is the default: a CHW should never have to change a setting to read
their own language. English exists because the SRS requires an English source
script for every learner-facing string so the TWG can review it.

The Kinyarwanda here is a first draft. It needs review by a fluent speaker and
sign-off from the RBC One Health TWG before the pilot.
"""

STRINGS = {
    "app_name": {"en": "EduHealth Rwanda", "rw": "EduHealth Rwanda"},
    "tagline": {"en": "One Health training that works with no connection",
                "rw": "Amahugurwa ya One Health akora nta murandasi"},

    # sign in
    "username": {"en": "Username", "rw": "Izina ukoresha"},
    "password": {"en": "Password", "rw": "Ijambo ry'ibanga"},
    "pin": {"en": "PIN", "rw": "PIN"},
    "sign_in": {"en": "Sign in", "rw": "Injira"},
    "sign_out": {"en": "Sign out", "rw": "Sohoka"},
    "sign_in_pin": {"en": "Sign in with PIN", "rw": "Injira ukoresheje PIN"},
    "login_failed": {"en": "Wrong username or password.",
                     "rw": "Izina cyangwa ijambo ry'ibanga si byo."},
    "pin_failed": {"en": "That PIN is not correct.", "rw": "Iyo PIN si yo."},
    "account_off": {"en": "This account is switched off. Ask your administrator.",
                    "rw": "Iyi konti yarahagaritswe. Baza umuyobozi."},
    "no_self_register": {"en": "Accounts are created by RBC. There is no sign-up.",
                         "rw": "Konti zishyirwaho na RBC. Nta kwiyandikisha."},

    # navigation
    "hello": {"en": "Hello", "rw": "Muraho"},
    "learn": {"en": "Learn", "rw": "Kwiga"},
    "job_aids": {"en": "Job aids", "rw": "Inyoborabikorwa"},
    "practice": {"en": "Practice", "rw": "Kwitoza"},
    "me": {"en": "Me", "rw": "Jye"},
    "back": {"en": "Back", "rw": "Subira inyuma"},
    "next": {"en": "Next", "rw": "Komeza"},
    "finish": {"en": "Finish", "rw": "Soza"},
    "language": {"en": "Kinyarwanda", "rw": "English"},

    # modules and units
    "modules": {"en": "Modules", "rw": "Amasomo"},
    "module": {"en": "Module", "rw": "Isomo"},
    "units": {"en": "Units", "rw": "Ibice"},
    "minutes": {"en": "min", "rw": "iminota"},
    "start": {"en": "Start", "rw": "Tangira"},
    "continue_": {"en": "Continue", "rw": "Komeza"},
    "review": {"en": "Review", "rw": "Ongera urebe"},
    "not_started": {"en": "Not started", "rw": "Ntiratangira"},
    "in_progress": {"en": "In progress", "rw": "Biracyakorwa"},
    "done": {"en": "Done", "rw": "Byarangiye"},
    "locked_pretest": {"en": "Take the pre-test first.", "rw": "Banza ukore ikizamini cya mbere."},
    "download": {"en": "Download", "rw": "Kuramo"},
    "downloaded": {"en": "On this phone", "rw": "Iri kuri iyi telefone"},
    "download_size": {"en": "Download size", "rw": "Ingano yo kuramo"},
    "low_storage": {"en": "Your phone is low on space. Free some space before downloading.",
                    "rw": "Telefone yawe ifite umwanya muke. Kuraho bimwe mbere yo kuramo."},

    # unit player
    "play": {"en": "Play", "rw": "Umva"},
    "pause": {"en": "Pause", "rw": "Hagarika"},
    "replay": {"en": "Replay", "rw": "Ongera wumve"},
    "show_text": {"en": "Show text", "rw": "Erekana inyandiko"},
    "hide_text": {"en": "Hide text", "rw": "Hisha inyandiko"},
    "screen_of": {"en": "Screen", "rw": "Urupapuro"},
    "of": {"en": "of", "rw": "kuri"},
    "check_answer": {"en": "Check my answer", "rw": "Reba igisubizo cyanjye"},
    "correct": {"en": "Correct", "rw": "Ni byo"},
    "not_correct": {"en": "Not correct", "rw": "Si byo"},
    "right_answer": {"en": "Right answer", "rw": "Igisubizo nyacyo"},
    "unit_done": {"en": "You finished this unit.", "rw": "Warangije iki gice."},

    # assessment
    "pretest": {"en": "Pre-test", "rw": "Ikizamini cya mbere"},
    "posttest": {"en": "Post-test", "rw": "Ikizamini cya nyuma"},
    "submit": {"en": "Submit answers", "rw": "Ohereza ibisubizo"},
    "answer_all": {"en": "Please answer every question.", "rw": "Subiza ibibazo byose."},
    "your_score": {"en": "Your score", "rw": "Amanota yawe"},
    "pass_mark": {"en": "Pass mark", "rw": "Amanota yo gutsinda"},
    "passed": {"en": "Passed", "rw": "Watsinze"},
    "not_passed": {"en": "Not yet passed", "rw": "Ntiwatsinze"},
    "retake": {"en": "Retake the post-test", "rw": "Ongera ukore ikizamini cya nyuma"},
    "review_first": {"en": "Review the flagged units, then try again.",
                     "rw": "Banza wongere urebe ibice byagaragajwe, hanyuma wongere ugerageze."},
    "no_attempts_left": {"en": "No attempts left. Ask your supervisor.",
                         "rw": "Nta mahirwe asigaye. Baza umugenzuzi wawe."},
    "pretest_done": {"en": "Pre-test recorded. Now start the units.",
                     "rw": "Ikizamini cya mbere cyanditswe. Ubu tangira ibice."},
    "attempt": {"en": "Attempt", "rw": "Igerageza"},

    # certificate
    "certificate": {"en": "Certificate", "rw": "Impamyabushobozi"},
    "certificates": {"en": "Certificates", "rw": "Impamyabushobozi"},
    "cert_pending_checklist": {
        "en": "Your score is enough. The certificate is issued once your supervisor "
              "records your skills checklist.",
        "rw": "Amanota yawe arahagije. Impamyabushobozi itangwa igihe umugenzuzi wawe "
              "yanditse urutonde rw'ubumenyi bwawe.",
    },
    "cert_issued": {"en": "Certificate issued", "rw": "Impamyabushobozi yatanzwe"},
    "cert_confirmed": {"en": "Confirmed on e-Ubumenyi", "rw": "Byemejwe kuri e-Ubumenyi"},
    "cert_awaiting": {"en": "Waiting for e-Ubumenyi confirmation",
                      "rw": "Gutegereza kwemezwa na e-Ubumenyi"},

    # practice simulator
    "practice_title": {"en": "Signal-reporting practice", "rw": "Kwitoza kumenyesha ibimenyetso"},
    "practice_banner": {
        "en": "PRACTICE ONLY — nothing here is sent to any real reporting channel.",
        "rw": "KWITOZA GUSA — nta kintu cyoherezwa mu nzira nyayo yo kumenyesha.",
    },
    "would_you_report": {"en": "Would you report this?", "rw": "Wabimenyesha?"},
    "yes_report": {"en": "Yes, report it", "rw": "Yego, bimenyeshe"},
    "no_report": {"en": "No, this is routine", "rw": "Oya, ibi ni ibisanzwe"},
    "compose_practice": {"en": "Write your practice report", "rw": "Andika ubutumwa bwo kwitoza"},
    "practice_sent": {"en": "Practice report saved. Nothing was transmitted.",
                      "rw": "Ubutumwa bwo kwitoza bwarabitswe. Nta cyoherejwe."},
    "real_signal_note": {
        "en": "Report real signals through the official channel immediately.",
        "rw": "Menyesha ibimenyetso nyakuri mu nzira ya Leta ako kanya.",
    },

    # progress and sync
    "my_progress": {"en": "My progress", "rw": "Aho ngeze"},
    "modules_done": {"en": "Modules done", "rw": "Amasomo yarangiye"},
    "average": {"en": "Average post-test", "rw": "Impuzandengo y'ikizamini cya nyuma"},
    "waiting_to_sync": {"en": "Waiting to sync", "rw": "Bitegereje kohererezwa"},
    "last_sync": {"en": "Last sync", "rw": "Igihe cya nyuma cyoherejwe"},
    "never": {"en": "Never", "rw": "Nta na rimwe"},
    "sync_now": {"en": "Sync now", "rw": "Ohereza ubu"},
    "online": {"en": "Online", "rw": "Kuri interineti"},
    "offline": {"en": "Offline", "rw": "Nta nterineti"},
    "syncing": {"en": "Syncing…", "rw": "Birimo kohererezwa…"},
    "wifi_only": {"en": "Download on Wi-Fi only", "rw": "Kuramo kuri Wi-Fi gusa"},
    "saved_on_phone": {
        "en": "Saved on this phone. It reaches e-Ubumenyi automatically when you have a connection.",
        "rw": "Byabitswe kuri iyi telefone. Bigera kuri e-Ubumenyi ubwabyo igihe ufite interineti.",
    },

    # feedback
    "how_was_unit": {"en": "How was this unit?", "rw": "Iki gice cyari gite?"},
    "feedback_comment": {"en": "Anything to tell RBC? (optional)",
                         "rw": "Hari icyo wabwira RBC? (si itegeko)"},
    "send_feedback": {"en": "Send", "rw": "Ohereza"},
    "feedback_thanks": {"en": "Thank you. Your comment goes to RBC.",
                        "rw": "Murakoze. Igitekerezo cyawe kigera kuri RBC."},
    "skip": {"en": "Skip", "rw": "Simbuka"},

    # empty / error states
    "nothing_yet": {"en": "Nothing here yet.", "rw": "Nta kintu kiraba."},
    "not_on_phone": {"en": "That is not saved on this phone yet.",
                     "rw": "Ibyo ntibirabikwa kuri iyi telefone."},
    "needs_connection": {"en": "That screen needs a connection.",
                         "rw": "Urwo rupapuro rukeneye interineti."},
}

SUPPORTED = ("rw", "en")
DEFAULT_LANG = "rw"


def translate(key, lang):
    entry = STRINGS.get(key)
    if entry is None:
        return key
    return entry.get(lang) or entry["en"]
