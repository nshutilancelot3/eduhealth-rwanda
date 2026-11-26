"""The four One Health modules EduHealth ships with (SRS 1.4).

This is the v1.0 starting package: four competency-based modules delivered as
audio-narrated micro-learning units, each with a pre-test, a post-test at an
RBC-agreed pass mark, a practical skills checklist, a job aid and — where the
topic calls for it — signal-reporting practice scenarios.

Two things about this file matter more than its size:

* It is *seed* content, not approved content. Every unit here is loaded with
  status 'draft'. Nothing reaches a CHW until the RBC One Health TWG approves
  that exact version through the Content Studio (FR 10.2, Business Rules), and
  the publish button stays locked until they do. The technical content must be
  checked against the national One Health Strategic Plan, the IDSR guidelines
  and the current disease SOPs before any pilot.
* The Kinyarwanda is a first draft. NFR 5 requires Kinyarwanda for every
  learner-facing screen with an English script for review, which is the shape
  this file has — but a fluent speaker and the TWG must review it before CHWs
  see it.

Structure: MODULES is a list of module dicts. Each holds units (a unit is a run
of narrated screens, some carrying an in-unit question), a pre-test, a
post-test, checklist items, a job aid and practice scenarios.
"""

# Illustration keys. The unit player draws a flat SVG for each one rather than
# shipping bitmaps — it keeps the package inside the per-unit size budget
# (NFR 3) and it renders identically with no connection.
ART = (
    "village", "animals", "report", "phone", "handwash", "gloves", "water",
    "alert", "people", "market", "clinic", "bat", "burial", "meeting",
)


MODULES = [
    # ------------------------------------------------------------------ M1
    {
        "code": "M1",
        "title_en": "One Health community-based surveillance",
        "title_rw": "Gukurikirana indwara mu baturage muri One Health",
        "summary_en": (
            "Recognise unusual health events in people, animals and the environment, "
            "and report them through the national channels."
        ),
        "summary_rw": (
            "Kumenya ibimenyetso bidasanzwe mu bantu, mu matungo no mu bidukikije, "
            "no kubimenyesha mu nzira za Leta."
        ),
        "pass_mark": 80,
        "units": [
            {
                "title_en": "What One Health means in your village",
                "title_rw": "Icyo One Health isobanura mu mudugudu wawe",
                "duration_min": 7,
                "screens": [
                    {
                        "art": "village",
                        "text_en": (
                            "People, animals and the environment share one health. "
                            "A disease in a goat today can be a disease in a person tomorrow."
                        ),
                        "text_rw": (
                            "Abantu, amatungo n'ibidukikije bisangiye ubuzima bumwe. "
                            "Indwara iri mu ihene uyu munsi ishobora kuba mu muntu ejo."
                        ),
                        "narration_en": (
                            "Welcome. In this unit you will learn what One Health means "
                            "where you work. People, animals and the environment share one health."
                        ),
                    },
                    {
                        "art": "animals",
                        "text_en": (
                            "Most new dangerous diseases come from animals. Ebola, Marburg "
                            "and Rift Valley fever all reached people from animals."
                        ),
                        "text_rw": (
                            "Indwara nshya nyinshi zikomeye ziva mu matungo. Ebola, Marburg "
                            "na Rift Valley fever zose zagereye ku bantu ziturutse mu matungo."
                        ),
                        "narration_en": (
                            "Most new dangerous diseases come from animals. That is why we "
                            "watch animals as closely as we watch people."
                        ),
                    },
                    {
                        "art": "alert",
                        "text_en": (
                            "Outbreaks often appear in animals before people. If you notice "
                            "the animal signal early, you can stop an outbreak in people."
                        ),
                        "text_rw": (
                            "Ibyorezo akenshi bigaragara mu matungo mbere y'abantu. Iyo ubonye "
                            "ikimenyetso mu matungo hakiri kare, ushobora guhagarika icyorezo mu bantu."
                        ),
                        "narration_en": (
                            "Outbreaks often appear in animals first. Noticing the animal "
                            "signal early is how you stop an outbreak in people."
                        ),
                        "question": {
                            "prompt_en": "Why do we watch animal deaths closely?",
                            "prompt_rw": "Kuki dukurikirana urupfu rw'amatungo twitonze?",
                            "options_en": [
                                "Because animals are worth money",
                                "Because many dangerous diseases reach people from animals",
                                "Because it is the veterinarian's job only",
                                "Because animals cannot be treated",
                            ],
                            "options_rw": [
                                "Kuko amatungo afite agaciro mu mafaranga",
                                "Kuko indwara nyinshi zikomeye zigera ku bantu ziturutse mu matungo",
                                "Kuko ari akazi k'umuganga w'amatungo gusa",
                                "Kuko amatungo adashobora kuvurwa",
                            ],
                            "correct": "b",
                            "feedback_en": (
                                "Correct. Many dangerous diseases move from animals to people, "
                                "so an animal signal is an early warning for your village."
                            ),
                            "feedback_rw": (
                                "Ni byo. Indwara nyinshi zikomeye ziva mu matungo zikagera ku bantu, "
                                "bityo ikimenyetso mu matungo ni umuburo wa hakiri kare ku mudugudu wawe."
                            ),
                        },
                    },
                    {
                        "art": "people",
                        "text_en": (
                            "You are the first to see these signals. You live in the village, "
                            "you visit households, and you are often the first contact with care."
                        ),
                        "text_rw": (
                            "Ni wowe ubanza kubona ibi bimenyetso. Utuye mu mudugudu, "
                            "usura ingo, kandi akenshi ni wowe wa mbere uhurira n'ubuvuzi."
                        ),
                        "narration_en": (
                            "You are the first to see these signals, because you live in the "
                            "village and you visit households every week."
                        ),
                    },
                ],
            },
            {
                "title_en": "The signals you must notice",
                "title_rw": "Ibimenyetso ugomba kwitondera",
                "duration_min": 9,
                "screens": [
                    {
                        "art": "people",
                        "text_en": (
                            "In people: two or more people in one area with fever and bleeding. "
                            "A sudden death with no clear cause. Many people ill with the same signs."
                        ),
                        "text_rw": (
                            "Mu bantu: abantu babiri cyangwa barenga ahantu hamwe bafite umuriro "
                            "no kuva amaraso. Urupfu rutunguranye rutazwi impamvu. Abantu benshi "
                            "barwaye ibimenyetso bimwe."
                        ),
                        "narration_en": (
                            "In people, watch for two or more people in one area with fever and "
                            "bleeding, a sudden death with no clear cause, or many people ill "
                            "with the same signs."
                        ),
                    },
                    {
                        "art": "animals",
                        "text_en": (
                            "In animals: a cluster of sudden livestock deaths. Many abortions in "
                            "a herd. A dog or other animal biting without provocation. Dead bats "
                            "or dead wild animals."
                        ),
                        "text_rw": (
                            "Mu matungo: amatungo menshi apfa giturumbuka. Inda nyinshi zivamo mu "
                            "mukumbi. Imbwa cyangwa irindi tungo riruma nta mpamvu. Udusimba "
                            "cyangwa inyamaswa zo mu gasozi zipfuye."
                        ),
                        "narration_en": (
                            "In animals, watch for a cluster of sudden livestock deaths, many "
                            "abortions in a herd, an animal biting without provocation, or dead "
                            "bats and wild animals."
                        ),
                        "question": {
                            "prompt_en": (
                                "A farmer tells you six goats died in two days with no known cause. "
                                "What is this?"
                            ),
                            "prompt_rw": (
                                "Umuhinzi akubwira ko ihene esheshatu zapfuye mu minsi ibiri "
                                "nta mpamvu izwi. Ibi ni iki?"
                            ),
                            "options_en": [
                                "A normal loss, nothing to do",
                                "A signal to report through the national channel",
                                "A matter for the owner to solve alone",
                                "A reason to buy the meat cheaply",
                            ],
                            "options_rw": [
                                "Igihombo gisanzwe, nta cyo gukora",
                                "Ikimenyetso cyo kumenyesha mu nzira ya Leta",
                                "Ikibazo nyir'amatungo yikemurira wenyine",
                                "Impamvu yo kugura inyama ku giciro gito",
                            ],
                            "correct": "b",
                            "feedback_en": (
                                "Correct. A cluster of sudden livestock deaths is a reportable "
                                "One Health signal. Report it — and never eat or butcher the meat."
                            ),
                            "feedback_rw": (
                                "Ni byo. Amatungo menshi apfa giturumbuka ni ikimenyetso cya One "
                                "Health kigomba kumenyeshwa. Kimenyeshe — kandi ntukarye cyangwa "
                                "ngo ubage izo nyama."
                            ),
                        },
                    },
                    {
                        "art": "water",
                        "text_en": (
                            "In the environment: many dead fish, water that changes colour or "
                            "smell, or a sudden change where animals and people drink."
                        ),
                        "text_rw": (
                            "Mu bidukikije: amafi menshi apfuye, amazi ahindura ibara cyangwa "
                            "impumuro, cyangwa impinduka itunguranye aho amatungo n'abantu banywera."
                        ),
                        "narration_en": (
                            "In the environment, watch for many dead fish, or water that suddenly "
                            "changes colour or smell where people and animals drink."
                        ),
                    },
                    {
                        "art": "alert",
                        "text_en": (
                            "Rwanda names six priority zoonotic diseases: rabies, Rift Valley "
                            "fever, trypanosomiasis, viral haemorrhagic fevers, brucellosis and "
                            "avian influenza."
                        ),
                        "text_rw": (
                            "U Rwanda rwashyize imbere indwara esheshatu ziva mu matungo: "
                            "ibisazi, Rift Valley fever, trypanosomiasis, indwara ziva amaraso, "
                            "brucellosis na grippe y'inkoko."
                        ),
                        "narration_en": (
                            "Rwanda names six priority zoonotic diseases for surveillance: rabies, "
                            "Rift Valley fever, trypanosomiasis, viral haemorrhagic fevers, "
                            "brucellosis and avian influenza."
                        ),
                    },
                ],
            },
            {
                "title_en": "Reporting through the right channel",
                "title_rw": "Kumenyesha unyuze mu nzira ikwiye",
                "duration_min": 8,
                "screens": [
                    {
                        "art": "phone",
                        "text_en": (
                            "Report immediately. Do not wait for the next meeting, and do not "
                            "wait to be sure. A signal is a suspicion, not a diagnosis."
                        ),
                        "text_rw": (
                            "Menyesha ako kanya. Ntutegereze inama ikurikira, kandi ntutegereze "
                            "kugira ngo wemeze. Ikimenyetso ni ugukeka, si ukwemeza indwara."
                        ),
                        "narration_en": (
                            "Report immediately. Do not wait for the next meeting and do not wait "
                            "until you are sure. A signal is a suspicion, not a diagnosis."
                        ),
                    },
                    {
                        "art": "report",
                        "text_en": (
                            "Say five things: who or what is affected, how many, where exactly, "
                            "when it started, and what you saw."
                        ),
                        "text_rw": (
                            "Vuga ibintu bitanu: ninde cyangwa ikihe kintu cyagizweho ingaruka, "
                            "bangahe, aho biri neza, byatangiye ryari, n'icyo wabonye."
                        ),
                        "narration_en": (
                            "Your report says five things: who or what is affected, how many, "
                            "where exactly, when it started, and what you saw."
                        ),
                        "question": {
                            "prompt_en": "Which of these belongs in your report?",
                            "prompt_rw": "Ni ikihe muri ibi kigomba kuba mu butumwa bwawe?",
                            "options_en": [
                                "The name of the disease you think it is",
                                "The exact place, the number affected and when it started",
                                "Your opinion about the family",
                                "Nothing until the health centre asks you",
                            ],
                            "options_rw": [
                                "Izina ry'indwara utekereza ko ari yo",
                                "Ahantu nyaho, umubare w'abagizweho ingaruka n'igihe byatangiriye",
                                "Icyo utekereza ku muryango",
                                "Nta kintu kugeza ikigo nderabuzima kikubajije",
                            ],
                            "correct": "b",
                            "feedback_en": (
                                "Correct. Report what you observed — place, number and time. "
                                "Naming the disease is not your job and can mislead the response."
                            ),
                            "feedback_rw": (
                                "Ni byo. Menyesha ibyo wabonye — ahantu, umubare n'igihe. "
                                "Kuvuga izina ry'indwara si akazi kawe kandi bishobora kuyobya."
                            ),
                        },
                    },
                    {
                        "art": "clinic",
                        "text_en": (
                            "Use the national channels: the SMS event report, your health centre "
                            "supervisor, and the sector animal resources officer for animal signals."
                        ),
                        "text_rw": (
                            "Koresha inzira za Leta: ubutumwa bugufi, umugenzuzi w'ikigo "
                            "nderabuzima, n'umukozi w'umurenge ushinzwe amatungo ku bimenyetso "
                            "by'amatungo."
                        ),
                        "narration_en": (
                            "Use the national channels: the S M S event report, your health centre "
                            "supervisor, and the sector animal resources officer for animal signals."
                        ),
                    },
                ],
            },
        ],
        "pretest": [
            {
                "prompt_en": "One Health links which three?",
                "prompt_rw": "One Health ihuza ibihe bintu bitatu?",
                "options_en": [
                    "Hospitals, schools and markets",
                    "People, animals and the environment",
                    "Doctors, nurses and CHWs",
                    "Districts, sectors and cells",
                ],
                "options_rw": [
                    "Ibitaro, amashuri n'amasoko",
                    "Abantu, amatungo n'ibidukikije",
                    "Abaganga, abaforomo n'abajyanama b'ubuzima",
                    "Uturere, imirenge n'utugari",
                ],
                "correct": "b",
            },
            {
                "prompt_en": "When should a One Health signal be reported?",
                "prompt_rw": "Ni ryari ikimenyetso cya One Health kigomba kumenyeshwa?",
                "options_en": [
                    "Immediately",
                    "At the monthly meeting",
                    "Only once the disease is confirmed",
                    "Only if more than ten people are ill",
                ],
                "options_rw": [
                    "Ako kanya",
                    "Mu nama y'ukwezi",
                    "Ari uko indwara yemejwe gusa",
                    "Ari uko abantu barenga icumi barwaye gusa",
                ],
                "correct": "a",
            },
            {
                "prompt_en": "Which is a reportable animal signal?",
                "prompt_rw": "Ni ikihe kimenyetso cy'amatungo kigomba kumenyeshwa?",
                "options_en": [
                    "One old cow dies of age",
                    "A cluster of sudden livestock deaths",
                    "A goat gives birth to twins",
                    "A dog barks at night",
                ],
                "options_rw": [
                    "Inka imwe ishaje ipfa azize izabukuru",
                    "Amatungo menshi apfa giturumbuka",
                    "Ihene ibyara impanga",
                    "Imbwa ivuga nijoro",
                ],
                "correct": "b",
            },
            {
                "prompt_en": "How many priority zoonotic diseases does Rwanda name?",
                "prompt_rw": "Ni indwara zingahe ziva mu matungo u Rwanda rwashyize imbere?",
                "options_en": ["Two", "Four", "Six", "Ten"],
                "options_rw": ["Ebyiri", "Enye", "Esheshatu", "Icumi"],
                "correct": "c",
            },
        ],
        "posttest": [
            {
                "prompt_en": "A CHW sees four people in one village with fever and bleeding gums. What is the first action?",
                "prompt_rw": "Umujyanama abona abantu bane mu mudugudu umwe bafite umuriro n'amafupa y'amenyo ava amaraso. Igikorwa cya mbere ni ikihe?",
                "options_en": [
                    "Treat them at home",
                    "Report immediately through the national channel without touching them",
                    "Wait to see if more people fall ill",
                    "Take them to the market for transport",
                ],
                "options_rw": [
                    "Kubavurira mu rugo",
                    "Kumenyesha ako kanya mu nzira ya Leta utabakozeho",
                    "Gutegereza kureba niba abandi barwara",
                    "Kubajyana ku isoko kugira ngo babone imodoka",
                ],
                "correct": "b",
            },
            {
                "prompt_en": "Which detail does NOT belong in an event report?",
                "prompt_rw": "Ni ikihe kintu KITAGOMBA kuba mu butumwa bwo kumenyesha?",
                "options_en": [
                    "The number of people or animals affected",
                    "The exact village and cell",
                    "The name of the disease you believe it is",
                    "The date the signs started",
                ],
                "options_rw": [
                    "Umubare w'abantu cyangwa amatungo byagizweho ingaruka",
                    "Umudugudu n'akagari nyako",
                    "Izina ry'indwara wizera ko ari yo",
                    "Itariki ibimenyetso byatangiriye",
                ],
                "correct": "c",
            },
            {
                "prompt_en": "Dead fish appear across a lake shore where cattle drink. Is this reportable?",
                "prompt_rw": "Amafi apfuye agaragara ku nkombe y'ikiyaga aho inka zinywera. Ibi bigomba kumenyeshwa?",
                "options_en": [
                    "No, fish are not people",
                    "No, unless someone falls ill",
                    "Yes, it is an environmental signal",
                    "Only if the fish are large",
                ],
                "options_rw": [
                    "Oya, amafi si abantu",
                    "Oya, keretse hagize urwara",
                    "Yego, ni ikimenyetso cy'ibidukikije",
                    "Ari uko amafi ari manini gusa",
                ],
                "correct": "c",
            },
            {
                "prompt_en": "Who should receive an animal signal first?",
                "prompt_rw": "Ninde ugomba kubanza kumenyeshwa ikimenyetso cy'amatungo?",
                "options_en": [
                    "The district hospital director",
                    "The sector animal resources officer and your supervisor",
                    "The owner's family only",
                    "Nobody, animals are not part of surveillance",
                ],
                "options_rw": [
                    "Umuyobozi w'ibitaro by'akarere",
                    "Umukozi w'umurenge ushinzwe amatungo n'umugenzuzi wawe",
                    "Umuryango wa nyir'amatungo gusa",
                    "Nta muntu, amatungo ntaho ahuriye no gukurikirana indwara",
                ],
                "correct": "b",
            },
            {
                "prompt_en": "A signal means:",
                "prompt_rw": "Ikimenyetso bisobanura:",
                "options_en": [
                    "A confirmed diagnosis",
                    "Something unusual that must be checked",
                    "A rumour to ignore",
                    "A laboratory result",
                ],
                "options_rw": [
                    "Indwara yemejwe",
                    "Ikintu kidasanzwe kigomba gusuzumwa",
                    "Urusaku rwo kwirengagiza",
                    "Igisubizo cya laboratwari",
                ],
                "correct": "b",
            },
        ],
        "checklist": [
            ("Lists at least four One Health signals without prompting",
             "Avuga nibura ibimenyetso bine bya One Health atabwirijwe"),
            ("States the five parts of an event report",
             "Avuga ibice bitanu by'ubutumwa bwo kumenyesha"),
            ("Names the correct channel for a human signal",
             "Avuga inzira ikwiye y'ikimenyetso cy'umuntu"),
            ("Names the correct channel for an animal signal",
             "Avuga inzira ikwiye y'ikimenyetso cy'amatungo"),
            ("Reports immediately rather than waiting for confirmation",
             "Amenyesha ako kanya aho gutegereza ko byemezwa"),
        ],
        "job_aid": {
            "title_en": "One Health signal list and reporting steps",
            "title_rw": "Urutonde rw'ibimenyetso bya One Health n'intambwe zo kumenyesha",
            "body_en": (
                "SIGNALS IN PEOPLE\n"
                "- Two or more people in one area with fever and bleeding\n"
                "- A sudden death with no clear cause\n"
                "- Many people ill with the same signs at the same time\n"
                "\n"
                "SIGNALS IN ANIMALS\n"
                "- A cluster of sudden livestock deaths\n"
                "- Many abortions in one herd\n"
                "- An animal biting without provocation\n"
                "- Dead bats or dead wild animals\n"
                "\n"
                "SIGNALS IN THE ENVIRONMENT\n"
                "- Many dead fish\n"
                "- Water changing colour or smell where people or animals drink\n"
                "\n"
                "REPORT IMMEDIATELY. SAY FIVE THINGS\n"
                "1. Who or what is affected\n"
                "2. How many\n"
                "3. Where exactly (village and cell)\n"
                "4. When it started\n"
                "5. What you saw\n"
                "\n"
                "DO NOT TOUCH a sick or dead person or animal you suspect.\n"
                "DO NOT name the disease. Report what you saw."
            ),
            "body_rw": (
                "IBIMENYETSO MU BANTU\n"
                "- Abantu babiri cyangwa barenga ahantu hamwe bafite umuriro no kuva amaraso\n"
                "- Urupfu rutunguranye rutazwi impamvu\n"
                "- Abantu benshi barwaye ibimenyetso bimwe icyarimwe\n"
                "\n"
                "IBIMENYETSO MU MATUNGO\n"
                "- Amatungo menshi apfa giturumbuka\n"
                "- Inda nyinshi zivamo mu mukumbi umwe\n"
                "- Itungo riruma nta mpamvu\n"
                "- Udusimba cyangwa inyamaswa zo mu gasozi zipfuye\n"
                "\n"
                "IBIMENYETSO MU BIDUKIKIJE\n"
                "- Amafi menshi apfuye\n"
                "- Amazi ahindura ibara cyangwa impumuro aho abantu cyangwa amatungo banywera\n"
                "\n"
                "MENYESHA AKO KANYA. VUGA IBINTU BITANU\n"
                "1. Ninde cyangwa ikihe kintu cyagizweho ingaruka\n"
                "2. Bangahe\n"
                "3. Aho biri neza (umudugudu n'akagari)\n"
                "4. Byatangiye ryari\n"
                "5. Icyo wabonye\n"
                "\n"
                "NTUKAKORE ku muntu cyangwa itungo rirwaye cyangwa ryapfuye ukeka.\n"
                "NTUKAVUGE izina ry'indwara. Menyesha ibyo wabonye."
            ),
        },
        "scenarios": [
            {
                "title_en": "Six goats dead in two days",
                "title_rw": "Ihene esheshatu zapfuye mu minsi ibiri",
                "signal_en": (
                    "A farmer in your cell tells you six of his goats died within two days. "
                    "He has already started skinning one to save the meat."
                ),
                "signal_rw": (
                    "Umuhinzi wo mu kagari kawe akubwira ko ihene esheshatu ze zapfuye mu minsi "
                    "ibiri. Yatangiye kubaga imwe kugira ngo arokore inyama."
                ),
                "should_report": True,
                "channel": "animal",
                "feedback_en": (
                    "Report this. A cluster of sudden livestock deaths goes to the sector animal "
                    "resources officer and your supervisor. Tell the farmer to stop skinning the "
                    "animal and not to eat or sell the meat."
                ),
                "feedback_rw": (
                    "Bimenyeshe. Amatungo menshi apfa giturumbuka bimenyeshwa umukozi w'umurenge "
                    "ushinzwe amatungo n'umugenzuzi wawe. Bwira umuhinzi guhagarika kubaga no "
                    "kutarya cyangwa kugurisha izo nyama."
                ),
            },
            {
                "title_en": "A child with malaria",
                "title_rw": "Umwana urwaye malariya",
                "signal_en": (
                    "A mother brings a child with fever. A rapid test is positive for malaria. "
                    "No one else in the household is ill and there are no animal deaths."
                ),
                "signal_rw": (
                    "Umubyeyi azana umwana ufite umuriro. Ikizamini cyihuse kigaragaza malariya. "
                    "Nta wundi mu rugo urwaye kandi nta matungo yapfuye."
                ),
                "should_report": False,
                "channel": "routine",
                "feedback_en": (
                    "This is routine care, not an event-based surveillance signal. Treat or refer "
                    "under the malaria protocol and record it in your normal monthly report."
                ),
                "feedback_rw": (
                    "Ubu ni ubuvuzi busanzwe, si ikimenyetso cyo gukurikirana ibyabaye. Vura "
                    "cyangwa wohereze ukurikije amabwiriza ya malariya, ubyandike muri raporo "
                    "yawe isanzwe y'ukwezi."
                ),
            },
            {
                "title_en": "A neighbour died suddenly",
                "title_rw": "Umuturanyi yapfuye giturumbuka",
                "signal_en": (
                    "A trader who returned from a border market three days ago has died at home "
                    "after fever and vomiting. The family is preparing the body for burial."
                ),
                "signal_rw": (
                    "Umucuruzi wavuye ku isoko ry'imipaka hashize iminsi itatu yapfuye mu rugo "
                    "nyuma y'umuriro no kuruka. Umuryango uri gutegura umurambo kuwushyingura."
                ),
                "should_report": True,
                "channel": "human",
                "feedback_en": (
                    "Report immediately. A sudden death after fever in someone who travelled is a "
                    "priority signal. Apply the no-touch rule and tell the family to stop preparing "
                    "the body until the health centre responds."
                ),
                "feedback_rw": (
                    "Menyesha ako kanya. Urupfu rutunguranye nyuma y'umuriro ku muntu wagendeye "
                    "ni ikimenyetso cy'ibanze. Kurikiza itegeko ryo kutagira icyo ukora kandi "
                    "ubwire umuryango guhagarika gutegura umurambo kugeza ikigo nderabuzima kije."
                ),
            },
        ],
    },

    # ------------------------------------------------------------------ M2
    {
        "code": "M2",
        "title_en": "Viral haemorrhagic fevers and the no-touch rule",
        "title_rw": "Indwara ziva amaraso n'itegeko ryo kutagira icyo ukora",
        "summary_en": (
            "Recognise viral haemorrhagic fevers and other zoonoses, apply the no-touch "
            "rule, and refer safely without becoming a case yourself."
        ),
        "summary_rw": (
            "Kumenya indwara ziva amaraso n'izindi ziva mu matungo, gukurikiza itegeko "
            "ryo kutagira icyo ukora, no kohereza umurwayi neza utabaye umurwayi."
        ),
        "pass_mark": 85,
        "units": [
            {
                "title_en": "What a viral haemorrhagic fever looks like",
                "title_rw": "Uko indwara iva amaraso igaragara",
                "duration_min": 8,
                "screens": [
                    {
                        "art": "alert",
                        "text_en": (
                            "Viral haemorrhagic fevers include Ebola and Marburg. They start like "
                            "many other illnesses: sudden fever, weakness, headache, muscle pain."
                        ),
                        "text_rw": (
                            "Indwara ziva amaraso zirimo Ebola na Marburg. Zitangira nk'izindi "
                            "ndwara nyinshi: umuriro utunguranye, intege nke, kubabara umutwe, "
                            "kubabara imitsi."
                        ),
                        "narration_en": (
                            "Viral haemorrhagic fevers include Ebola and Marburg. They begin like "
                            "many other illnesses, with sudden fever, weakness and body pain."
                        ),
                    },
                    {
                        "art": "clinic",
                        "text_en": (
                            "Later signs: vomiting, diarrhoea, and bleeding from the gums, nose, "
                            "eyes or in stool. Bleeding is a danger sign, but it does not always appear."
                        ),
                        "text_rw": (
                            "Ibimenyetso bikurikira: kuruka, impiswi, no kuva amaraso mu menyo, "
                            "mu mazuru, mu maso cyangwa mu musarane. Kuva amaraso ni ikimenyetso "
                            "cy'akaga, ariko ntibigaragara buri gihe."
                        ),
                        "narration_en": (
                            "Later there is vomiting, diarrhoea, and bleeding from the gums, nose, "
                            "eyes or stool. Bleeding is a danger sign but it does not always appear."
                        ),
                        "question": {
                            "prompt_en": "Can a viral haemorrhagic fever be present without visible bleeding?",
                            "prompt_rw": "Indwara iva amaraso ishobora kubaho nta kuva amaraso kugaragara?",
                            "options_en": [
                                "No, bleeding is always present",
                                "Yes — early cases often show only fever and weakness",
                                "Only in children",
                                "Only after two weeks",
                            ],
                            "options_rw": [
                                "Oya, kuva amaraso guhari buri gihe",
                                "Yego — abarwayi ba mbere akenshi bagaragaza umuriro n'intege nke gusa",
                                "Ku bana gusa",
                                "Nyuma y'ibyumweru bibiri gusa",
                            ],
                            "correct": "b",
                            "feedback_en": (
                                "Correct. Waiting for bleeding before you act is dangerous. Fever "
                                "plus a link to travel, a funeral or a sick animal is enough to report."
                            ),
                            "feedback_rw": (
                                "Ni byo. Gutegereza ko haza kuva amaraso mbere yo gukora ni akaga. "
                                "Umuriro hamwe n'urugendo, ishyingura cyangwa itungo rirwaye birahagije "
                                "kugira ngo umenyeshe."
                            ),
                        },
                    },
                    {
                        "art": "bat",
                        "text_en": (
                            "Marburg is carried by fruit bats. Rwanda's first Marburg outbreak ran "
                            "from September to December 2024, with 66 confirmed cases and 15 deaths."
                        ),
                        "text_rw": (
                            "Marburg itwarwa n'udusimba twa fruit bats. Icyorezo cya mbere cya "
                            "Marburg mu Rwanda cyabaye kuva Nzeri kugeza Ukuboza 2024, hemezwa "
                            "abarwayi 66 n'abapfuye 15."
                        ),
                        "narration_en": (
                            "Marburg is carried by fruit bats. Rwanda's first Marburg outbreak ran "
                            "from September to December twenty twenty four, with sixty six confirmed "
                            "cases and fifteen deaths."
                        ),
                    },
                    {
                        "art": "people",
                        "text_en": (
                            "Health workers made up almost 80% of those cases. The people closest "
                            "to care are the most exposed — and that includes you."
                        ),
                        "text_rw": (
                            "Abakozi b'ubuzima bangana na hafi 80% by'abo barwayi. Abantu bari "
                            "hafi y'ubuvuzi ni bo bahura n'akaga kenshi — na wowe urimo."
                        ),
                        "narration_en": (
                            "Health workers were almost eighty percent of those cases. The people "
                            "closest to care are the most exposed, and that includes you."
                        ),
                    },
                ],
            },
            {
                "title_en": "The no-touch rule",
                "title_rw": "Itegeko ryo kutagira icyo ukora",
                "duration_min": 7,
                "screens": [
                    {
                        "art": "alert",
                        "text_en": (
                            "THE NO-TOUCH RULE: do not touch a sick or dead person or animal you "
                            "suspect of a dangerous disease. Report instead."
                        ),
                        "text_rw": (
                            "ITEGEKO RYO KUTAGIRA ICYO UKORA: ntukakore ku muntu cyangwa itungo "
                            "rirwaye cyangwa ryapfuye ukeka ko rifite indwara ikomeye. Menyesha."
                        ),
                        "narration_en": (
                            "This is the most important rule in this module. Do not touch a sick or "
                            "dead person or animal you suspect of a dangerous disease. Report instead."
                        ),
                    },
                    {
                        "art": "gloves",
                        "text_en": (
                            "No touching means: no carrying, no washing, no helping them walk, no "
                            "handling their vomit, blood, stool or bedding."
                        ),
                        "text_rw": (
                            "Kutagira icyo ukora bivuga: ntukamutware, ntukamwoge, ntukamufashe "
                            "kugenda, ntukakore ku birukiwe, amaraso, umusarane cyangwa ibitanda bye."
                        ),
                        "narration_en": (
                            "No touching means no carrying, no washing, no helping them walk, and "
                            "no handling vomit, blood, stool or bedding."
                        ),
                        "question": {
                            "prompt_en": (
                                "A suspected case cannot walk. The family asks you to help carry him "
                                "to the road. What do you do?"
                            ),
                            "prompt_rw": (
                                "Umurwayi ukekwaho indwara ntashobora kugenda. Umuryango ugusaba "
                                "kumufasha kumutwara ku muhanda. Ukora iki?"
                            ),
                            "options_en": [
                                "Help carry him, it is urgent",
                                "Keep your distance, report immediately and ask for a safe transfer",
                                "Tell the family to carry him alone",
                                "Wash your hands first, then carry him",
                            ],
                            "options_rw": [
                                "Mufashe kumutwara, ni ibyihutirwa",
                                "Guma kure, menyesha ako kanya usabe ko yoherezwa neza",
                                "Bwira umuryango kumutwara wenyine",
                                "Banza woze intoki, hanyuma umutware",
                            ],
                            "correct": "b",
                            "feedback_en": (
                                "Correct. Carrying him would expose you and spread the disease. Keep "
                                "your distance, report immediately, and let the health centre arrange "
                                "a protected transfer. Tell the family to keep their distance too."
                            ),
                            "feedback_rw": (
                                "Ni byo. Kumutwara byagushyira mu kaga kandi bigakwirakwiza indwara. "
                                "Guma kure, menyesha ako kanya, ureke ikigo nderabuzima gitegure "
                                "uburyo bwo kumwimura neza. Bwira n'umuryango kuguma kure."
                            ),
                        },
                    },
                    {
                        "art": "burial",
                        "text_en": (
                            "Burials are high risk. A body can still transmit disease. Tell the "
                            "family to stop preparing the body and wait for the safe burial team."
                        ),
                        "text_rw": (
                            "Ishyingura rifite akaga kenshi. Umurambo ushobora gukwirakwiza "
                            "indwara. Bwira umuryango guhagarika gutegura umurambo bategereze "
                            "itsinda rishinzwe gushyingura neza."
                        ),
                        "narration_en": (
                            "Burials are high risk. A body can still transmit disease. Tell the "
                            "family to stop preparing the body and wait for the safe burial team."
                        ),
                    },
                ],
            },
            {
                "title_en": "Referring safely",
                "title_rw": "Kohereza umurwayi neza",
                "duration_min": 6,
                "screens": [
                    {
                        "art": "phone",
                        "text_en": (
                            "Call before you move anyone. The health centre must know a suspected "
                            "case is coming so they can prepare and protect their staff."
                        ),
                        "text_rw": (
                            "Hamagara mbere yo kwimura umuntu. Ikigo nderabuzima kigomba kumenya "
                            "ko umurwayi ukekwaho indwara aje kugira ngo citegure kandi kirinde abakozi."
                        ),
                        "narration_en": (
                            "Call before you move anyone. The health centre must know a suspected "
                            "case is coming so they can prepare and protect their staff."
                        ),
                    },
                    {
                        "art": "people",
                        "text_en": (
                            "Keep the person apart from others, at least two metres. Keep children "
                            "and visitors away. Note everyone who has touched them."
                        ),
                        "text_rw": (
                            "Shyira uwo muntu ukwe ku bandi, nibura metero ebyiri. Kuraho abana "
                            "n'abashyitsi. Andika abamukozeho bose."
                        ),
                        "narration_en": (
                            "Keep the person apart from others, at least two metres. Keep children "
                            "and visitors away, and note everyone who has touched them."
                        ),
                        "question": {
                            "prompt_en": "Why do you note everyone who touched a suspected case?",
                            "prompt_rw": "Kuki wandika abakoze ku murwayi ukekwaho indwara?",
                            "options_en": [
                                "To blame them",
                                "So the response team can follow them for 21 days",
                                "To charge them a fee",
                                "There is no reason",
                            ],
                            "options_rw": [
                                "Kugira ngo ubashinje",
                                "Kugira ngo itsinda rishinzwe kugira icyo rikora ribakurikirane iminsi 21",
                                "Kugira ngo ubishyuze",
                                "Nta mpamvu ibaho",
                            ],
                            "correct": "b",
                            "feedback_en": (
                                "Correct. Contact tracing is how an outbreak is stopped. Your list "
                                "of contacts lets the response team follow them and catch new cases early."
                            ),
                            "feedback_rw": (
                                "Ni byo. Gukurikirana abahuye n'umurwayi ni bwo buryo icyorezo "
                                "gihagarikwa. Urutonde rwawe rutuma itsinda ribakurikirana rikabona "
                                "abarwayi bashya hakiri kare."
                            ),
                        },
                    },
                ],
            },
        ],
        "pretest": [
            {
                "prompt_en": "The no-touch rule says:",
                "prompt_rw": "Itegeko ryo kutagira icyo ukora rivuga:",
                "options_en": [
                    "Touch only with clean hands",
                    "Do not touch a suspected sick or dead person or animal — report instead",
                    "Touch only if you are wearing gloves",
                    "Touch only adults",
                ],
                "options_rw": [
                    "Gukoraho n'intoki zisukuye gusa",
                    "Ntukakore ku muntu cyangwa itungo ukeka rirwaye cyangwa ryapfuye — menyesha",
                    "Gukoraho ari uko wambaye uturindantoki",
                    "Gukora ku bakuru gusa",
                ],
                "correct": "b",
            },
            {
                "prompt_en": "Which animal carries Marburg virus?",
                "prompt_rw": "Ni iyihe nyamaswa itwara virusi ya Marburg?",
                "options_en": ["Cattle", "Fruit bats", "Chickens", "Fish"],
                "options_rw": ["Inka", "Udusimba twa fruit bats", "Inkoko", "Amafi"],
                "correct": "b",
            },
            {
                "prompt_en": "Is bleeding always present in a viral haemorrhagic fever?",
                "prompt_rw": "Kuva amaraso guhari buri gihe mu ndwara iva amaraso?",
                "options_en": ["Yes, always", "No, early cases may show only fever", "Only in adults", "Only at night"],
                "options_rw": ["Yego, buri gihe", "Oya, abarwayi ba mbere bashobora kugaragaza umuriro gusa", "Ku bakuru gusa", "Nijoro gusa"],
                "correct": "b",
            },
            {
                "prompt_en": "Burials of suspected cases should be:",
                "prompt_rw": "Ishyingura ry'abakekwaho indwara rigomba:",
                "options_en": [
                    "Done quickly by the family",
                    "Done by the trained safe burial team",
                    "Done at night",
                    "Delayed for one week",
                ],
                "options_rw": [
                    "Gukorwa vuba n'umuryango",
                    "Gukorwa n'itsinda ryahuguwe rishinzwe gushyingura neza",
                    "Gukorwa nijoro",
                    "Gutinzwa icyumweru kimwe",
                ],
                "correct": "b",
            },
        ],
        "posttest": [
            {
                "prompt_en": "A man has fever and returned from a funeral last week. There is no bleeding. What do you do?",
                "prompt_rw": "Umugabo afite umuriro kandi yavuye mu ishyingura icyumweru gishize. Nta kuva amaraso. Ukora iki?",
                "options_en": [
                    "Wait for bleeding before reporting",
                    "Report now — fever with a funeral link is enough",
                    "Give him paracetamol and close the case",
                    "Send him to the market for transport",
                ],
                "options_rw": [
                    "Gutegereza ko haza kuva amaraso mbere yo kumenyesha",
                    "Menyesha ubu — umuriro hamwe n'ishyingura birahagije",
                    "Kumuha parasetamoli ugafunga dosiye",
                    "Kumwohereza ku isoko gushaka imodoka",
                ],
                "correct": "b",
            },
            {
                "prompt_en": "Which of these breaks the no-touch rule?",
                "prompt_rw": "Ni ikihe muri ibi kirenga itegeko ryo kutagira icyo ukora?",
                "options_en": [
                    "Standing two metres away and asking questions",
                    "Helping a suspected case to walk to the road",
                    "Calling the health centre",
                    "Writing down the names of contacts",
                ],
                "options_rw": [
                    "Guhagarara metero ebyiri kure ukabaza ibibazo",
                    "Gufasha umurwayi ukekwaho indwara kugenda agana ku muhanda",
                    "Guhamagara ikigo nderabuzima",
                    "Kwandika amazina y'abahuye na we",
                ],
                "correct": "b",
            },
            {
                "prompt_en": "Why are health workers at high risk in a VHF outbreak?",
                "prompt_rw": "Kuki abakozi b'ubuzima bari mu kaga kenshi mu cyorezo cy'indwara iva amaraso?",
                "options_en": [
                    "They are weaker",
                    "They are closest to sick people and their fluids",
                    "They travel more",
                    "They are not at higher risk",
                ],
                "options_rw": [
                    "Bafite intege nke",
                    "Ni bo bari hafi y'abarwayi n'amazi yo mu mibiri yabo",
                    "Bagenda cyane",
                    "Nta kaga kenshi bafite",
                ],
                "correct": "b",
            },
            {
                "prompt_en": "Before moving a suspected case you must first:",
                "prompt_rw": "Mbere yo kwimura umurwayi ukekwaho indwara ugomba kubanza:",
                "options_en": [
                    "Call the health centre so they can prepare",
                    "Ask the family for money",
                    "Wash the person",
                    "Wait until morning",
                ],
                "options_rw": [
                    "Guhamagara ikigo nderabuzima kugira ngo citegure",
                    "Gusaba umuryango amafaranga",
                    "Koga uwo muntu",
                    "Gutegereza mu gitondo",
                ],
                "correct": "a",
            },
            {
                "prompt_en": "A family is washing the body of someone who died after fever and vomiting. You should:",
                "prompt_rw": "Umuryango uri koza umurambo w'uwapfuye nyuma y'umuriro no kuruka. Ugomba:",
                "options_en": [
                    "Help them finish quickly",
                    "Tell them to stop, keep everyone away, and report immediately",
                    "Leave without saying anything",
                    "Take a photograph",
                ],
                "options_rw": [
                    "Kubafasha kurangiza vuba",
                    "Kubabwira guhagarara, kuraho buri wese, no kumenyesha ako kanya",
                    "Kugenda utavuze",
                    "Gufata ifoto",
                ],
                "correct": "b",
            },
        ],
        "checklist": [
            ("States the no-touch rule correctly and without hesitation",
             "Avuga itegeko ryo kutagira icyo ukora neza kandi adatindiganya"),
            ("Keeps at least two metres from a simulated suspected case",
             "Agumana nibura metero ebyiri n'umurwayi w'igerageza ukekwaho indwara"),
            ("Calls the health centre before arranging any movement",
             "Ahamagara ikigo nderabuzima mbere yo gutegura ukwimuka"),
            ("Lists contacts who touched the case",
             "Yandika abahuye n'umurwayi bamukozeho"),
            ("Advises the family to stop preparing a body for burial",
             "Agira umuryango inama yo guhagarika gutegura umurambo"),
            ("Names at least three early signs of a viral haemorrhagic fever",
             "Avuga nibura ibimenyetso bitatu bya mbere by'indwara iva amaraso"),
        ],
        "job_aid": {
            "title_en": "The no-touch rule and safe referral",
            "title_rw": "Itegeko ryo kutagira icyo ukora no kohereza neza",
            "body_en": (
                "THE NO-TOUCH RULE\n"
                "Do not touch a sick or dead person or animal you suspect\n"
                "of a dangerous disease. REPORT INSTEAD.\n"
                "\n"
                "NO TOUCHING MEANS\n"
                "- No carrying, no washing, no helping them walk\n"
                "- No handling vomit, blood, stool or bedding\n"
                "- No preparing a body for burial\n"
                "\n"
                "EARLY SIGNS — DO NOT WAIT FOR BLEEDING\n"
                "- Sudden fever, weakness, headache, muscle pain\n"
                "- Then vomiting and diarrhoea\n"
                "- Bleeding may come late, or not at all\n"
                "\n"
                "ASK ABOUT LINKS\n"
                "- Travel in the last 21 days\n"
                "- Attendance at a funeral\n"
                "- Contact with a sick or dead animal, or with bats\n"
                "- Contact with another ill person\n"
                "\n"
                "SAFE REFERRAL — IN ORDER\n"
                "1. Keep your distance (two metres or more)\n"
                "2. Call the health centre BEFORE anyone moves\n"
                "3. Keep the person apart; keep children and visitors away\n"
                "4. Write down everyone who has touched them\n"
                "5. Wash your hands with soap or chlorine solution\n"
                "\n"
                "REPORT REAL SIGNALS THROUGH THE OFFICIAL CHANNEL IMMEDIATELY."
            ),
            "body_rw": (
                "ITEGEKO RYO KUTAGIRA ICYO UKORA\n"
                "Ntukakore ku muntu cyangwa itungo rirwaye cyangwa ryapfuye\n"
                "ukeka ko rifite indwara ikomeye. MENYESHA.\n"
                "\n"
                "KUTAGIRA ICYO UKORA BIVUGA\n"
                "- Ntukamutware, ntukamwoge, ntukamufashe kugenda\n"
                "- Ntukakore ku birukiwe, amaraso, umusarane cyangwa ibitanda\n"
                "- Ntukategure umurambo kuwushyingura\n"
                "\n"
                "IBIMENYETSO BYA MBERE — NTUTEGEREZE KO HAVA AMARASO\n"
                "- Umuriro utunguranye, intege nke, kubabara umutwe n'imitsi\n"
                "- Hanyuma kuruka n'impiswi\n"
                "- Kuva amaraso gushobora kuza nyuma, cyangwa ntikuze\n"
                "\n"
                "BAZA KU BYAHUJE\n"
                "- Urugendo mu minsi 21 ishize\n"
                "- Kujya mu ishyingura\n"
                "- Guhura n'itungo rirwaye cyangwa ryapfuye, cyangwa n'udusimba\n"
                "- Guhura n'undi muntu urwaye\n"
                "\n"
                "KOHEREZA NEZA — KU MURONGO\n"
                "1. Guma kure (metero ebyiri cyangwa zirenga)\n"
                "2. Hamagara ikigo nderabuzima MBERE y'uko hagira wimuka\n"
                "3. Shyira uwo muntu ukwe; kuraho abana n'abashyitsi\n"
                "4. Andika buri wese wamukozeho\n"
                "5. Karaba intoki n'isabune cyangwa umuti wa shimi\n"
                "\n"
                "MENYESHA IBIMENYETSO NYAKURI MU NZIRA YA LETA AKO KANYA."
            ),
        },
        "scenarios": [
            {
                "title_en": "A hunter with fever",
                "title_rw": "Umuhigi ufite umuriro",
                "signal_en": (
                    "A young man who hunts in a cave area has had fever and weakness for two days. "
                    "He has no bleeding. His brother is also starting to feel hot."
                ),
                "signal_rw": (
                    "Umusore uhiga ahari ubuvumo amaze iminsi ibiri afite umuriro n'intege nke. "
                    "Nta maraso ava. Na musaza we atangiye kumva ashyuha."
                ),
                "should_report": True,
                "channel": "human",
                "feedback_en": (
                    "Report. Fever plus cave or bat exposure plus a second person falling ill is a "
                    "priority signal. Do not touch either of them. Report and keep them apart from others."
                ),
                "feedback_rw": (
                    "Menyesha. Umuriro hamwe no guhura n'ubuvumo cyangwa udusimba, hiyongeraho "
                    "undi muntu urwaye, ni ikimenyetso cy'ibanze. Ntukabakoreho. Menyesha kandi "
                    "ubashyire ukwabo."
                ),
            },
            {
                "title_en": "A broken leg",
                "title_rw": "Ukuguru kuvunitse",
                "signal_en": (
                    "A boy fell from a tree and broke his leg. He is in pain but has no fever and "
                    "no one else is ill."
                ),
                "signal_rw": (
                    "Umuhungu yaguye ku giti avuna ukuguru. Ararwaye ariko nta muriro afite "
                    "kandi nta wundi urwaye."
                ),
                "should_report": False,
                "channel": "routine",
                "feedback_en": (
                    "This is an injury, not a surveillance signal. Refer him for care in the normal "
                    "way. The no-touch rule does not apply — there is no suspected dangerous disease."
                ),
                "feedback_rw": (
                    "Iki ni igikomere, si ikimenyetso cyo gukurikirana indwara. Mwohereze kwivuza "
                    "mu buryo busanzwe. Itegeko ryo kutagira icyo ukora ntirikurikizwa — nta "
                    "ndwara ikomeye ikekwa."
                ),
            },
        ],
    },

    # ------------------------------------------------------------------ M3
    {
        "code": "M3",
        "title_en": "Infection prevention and control across people and animals",
        "title_rw": "Kwirinda no kurwanya ubwandu mu bantu no mu matungo",
        "summary_en": (
            "Protect yourself, the household and the herd: hand hygiene, chlorine "
            "solution, safe distance and safe handling of animals."
        ),
        "summary_rw": (
            "Kwirinda, kurinda urugo n'umukumbi: isuku y'intoki, umuti wa shimi, "
            "intera ikwiye no gufata amatungo neza."
        ),
        "pass_mark": 80,
        "units": [
            {
                "title_en": "Hand hygiene that actually works",
                "title_rw": "Isuku y'intoki ikora koko",
                "duration_min": 6,
                "screens": [
                    {
                        "art": "handwash",
                        "text_en": (
                            "Wash with soap and running water for at least 20 seconds. Cover palms, "
                            "backs, between the fingers, thumbs and nails."
                        ),
                        "text_rw": (
                            "Karaba n'isabune n'amazi atemba nibura amasegonda 20. Koraho mu "
                            "biganza, inyuma yabyo, hagati y'intoki, ku bikumwe no ku nzara."
                        ),
                        "narration_en": (
                            "Wash with soap and running water for at least twenty seconds. Cover "
                            "palms, backs, between the fingers, thumbs and nails."
                        ),
                    },
                    {
                        "art": "water",
                        "text_en": (
                            "Running water means poured from a jerrycan or tap — never a shared "
                            "basin. A shared basin spreads what you are trying to remove."
                        ),
                        "text_rw": (
                            "Amazi atemba bivuga ayavuye mu bidomoro cyangwa mu mazi ya robine — "
                            "ntabwo ari mu kibumbiro gisangiwe. Ikibumbiro gisangiwe gikwirakwiza "
                            "ibyo ushaka gukuraho."
                        ),
                        "narration_en": (
                            "Running water means poured from a jerrycan or a tap, never a shared "
                            "basin. A shared basin spreads exactly what you are trying to remove."
                        ),
                        "question": {
                            "prompt_en": "Four people need to wash their hands and there is one basin. What is correct?",
                            "prompt_rw": "Abantu bane bagomba gukaraba kandi hari ikibumbiro kimwe. Ni iki gikwiye?",
                            "options_en": [
                                "All four wash in the same basin",
                                "Pour water over each person's hands so it runs away",
                                "Only the first person washes",
                                "Wipe hands on a shared cloth",
                            ],
                            "options_rw": [
                                "Bose bane bakarabira mu kibumbiro kimwe",
                                "Gusuka amazi ku ntoki za buri wese kugira ngo atembe",
                                "Uwa mbere gusa ni we ukaraba",
                                "Guhanagura intoki ku gitambaro gisangiwe",
                            ],
                            "correct": "b",
                            "feedback_en": (
                                "Correct. Water must run off and away. Air-dry or use a clean "
                                "single-use cloth — never a shared towel."
                            ),
                            "feedback_rw": (
                                "Ni byo. Amazi agomba gutemba akagenda. Reka intoki zumye ku "
                                "mwuka cyangwa ukoreshe igitambaro gisukuye cyo gukoresha rimwe — "
                                "ntukoreshe igitambaro gisangiwe."
                            ),
                        },
                    },
                    {
                        "art": "handwash",
                        "text_en": (
                            "Wash before and after every household visit, after touching any animal, "
                            "and before eating. Not once a day — every time."
                        ),
                        "text_rw": (
                            "Karaba mbere na nyuma ya buri rugo usuye, nyuma yo gukora ku itungo "
                            "iryo ari ryo ryose, na mbere yo kurya. Ntabwo ari rimwe ku munsi — "
                            "ni buri gihe."
                        ),
                        "narration_en": (
                            "Wash before and after every household visit, after touching any animal, "
                            "and before eating. Not once a day — every time."
                        ),
                    },
                ],
            },
            {
                "title_en": "Chlorine solution and safe distance",
                "title_rw": "Umuti wa shimi n'intera ikwiye",
                "duration_min": 7,
                "screens": [
                    {
                        "art": "water",
                        "text_en": (
                            "0.05% chlorine is for hands and skin. 0.5% chlorine is for surfaces, "
                            "spills and bodies. Never swap them."
                        ),
                        "text_rw": (
                            "Shimi ya 0.05% ni iy'intoki n'uruhu. Shimi ya 0.5% ni iy'ahantu, "
                            "ibimeneka n'imirambo. Ntukazisimbuze."
                        ),
                        "narration_en": (
                            "Zero point zero five percent chlorine is for hands and skin. Zero point "
                            "five percent chlorine is for surfaces, spills and bodies. Never swap them."
                        ),
                        "question": {
                            "prompt_en": "Which strength of chlorine cleans vomit on a floor?",
                            "prompt_rw": "Ni iyihe shimi isukura ibirukiwe ku butaka?",
                            "options_en": ["0.05%", "0.5%", "Plain water", "Any strength"],
                            "options_rw": ["0.05%", "0.5%", "Amazi gusa", "Iyo ari yo yose"],
                            "correct": "b",
                            "feedback_en": (
                                "Correct. 0.5% for surfaces and spills. Using the weak 0.05% solution "
                                "on a spill leaves the surface infectious."
                            ),
                            "feedback_rw": (
                                "Ni byo. 0.5% ku hantu no ku bimeneka. Gukoresha 0.05% idakomeye ku "
                                "kimeneka bisiga ahantu hariho ubwandu."
                            ),
                        },
                    },
                    {
                        "art": "gloves",
                        "text_en": (
                            "Use gloves when you have them, but gloves are not a substitute for "
                            "distance. Remove them without touching the outside, then wash your hands."
                        ),
                        "text_rw": (
                            "Koresha uturindantoki iyo ufite, ariko ntabwo dusimbura intera. "
                            "Dukureho utakoze hanze yatwo, hanyuma ukarabe intoki."
                        ),
                        "narration_en": (
                            "Use gloves when you have them, but gloves do not replace distance. "
                            "Remove them without touching the outside, then wash your hands."
                        ),
                    },
                    {
                        "art": "people",
                        "text_en": (
                            "Two metres is the working distance for any suspected case. Sit outside, "
                            "in the open air, with the person facing away from you if they cough."
                        ),
                        "text_rw": (
                            "Metero ebyiri ni yo ntera ikwiye ku murwayi wese ukekwaho indwara. "
                            "Icara hanze, mu mwuka mwiza, uwo muntu ahanze mu kindi cyerekezo "
                            "niba akorora."
                        ),
                        "narration_en": (
                            "Two metres is the working distance for any suspected case. Sit outside "
                            "in open air, with the person facing away from you if they cough."
                        ),
                    },
                ],
            },
            {
                "title_en": "Handling animals and animal products safely",
                "title_rw": "Gufata amatungo n'ibiyakomokaho neza",
                "duration_min": 7,
                "screens": [
                    {
                        "art": "animals",
                        "text_en": (
                            "Never butcher or eat an animal that died of unknown causes. Never "
                            "handle an aborted foetus or afterbirth with bare hands."
                        ),
                        "text_rw": (
                            "Ntukabage cyangwa ngo urye itungo ryapfuye impamvu itazwi. Ntukafate "
                            "inda yavuyemo cyangwa ingobyi n'intoki zambaye ubusa."
                        ),
                        "narration_en": (
                            "Never butcher or eat an animal that died of unknown causes. Never handle "
                            "an aborted foetus or afterbirth with bare hands."
                        ),
                        "question": {
                            "prompt_en": "A cow aborts. The herder asks you to help remove the afterbirth. You should:",
                            "prompt_rw": "Inka ivamo inda. Umworozi agusaba kumufasha gukuraho ingobyi. Ugomba:",
                            "options_en": [
                                "Help with bare hands, it is quick",
                                "Refuse bare-handed contact, advise gloves and report the abortion",
                                "Tell him it is normal",
                                "Bury it yourself",
                            ],
                            "options_rw": [
                                "Gufasha n'intoki zambaye ubusa, ni byihuse",
                                "Kwanga gukoraho n'intoki zambaye ubusa, ugire inama yo kwambara "
                                "uturindantoki unamenyeshe ko inda yavuyemo",
                                "Kumubwira ko ari ibisanzwe",
                                "Kuyishyingura ubwawe",
                            ],
                            "correct": "b",
                            "feedback_en": (
                                "Correct. Afterbirth and aborted material carry brucellosis and Rift "
                                "Valley fever. Never bare-handed — and a herd abortion is itself a "
                                "reportable animal signal."
                            ),
                            "feedback_rw": (
                                "Ni byo. Ingobyi n'inda yavuyemo bitwara brucellosis na Rift Valley "
                                "fever. Ntukigere ukoresha intoki zambaye ubusa — kandi inda ivamo "
                                "mu mukumbi ni ikimenyetso kigomba kumenyeshwa."
                            ),
                        },
                    },
                    {
                        "art": "market",
                        "text_en": (
                            "Boil milk before drinking. Cook meat thoroughly. Keep sick animals "
                            "away from healthy ones and away from the house."
                        ),
                        "text_rw": (
                            "Teka amata mbere yo kuyanywa. Teka inyama neza. Shyira amatungo "
                            "arwaye kure y'ayafite ubuzima bwiza no kure y'inzu."
                        ),
                        "narration_en": (
                            "Boil milk before drinking. Cook meat thoroughly. Keep sick animals away "
                            "from healthy ones and away from the house."
                        ),
                    },
                ],
            },
        ],
        "pretest": [
            {
                "prompt_en": "How long should hand washing take?",
                "prompt_rw": "Gukaraba intoki bigomba gufata igihe kingana iki?",
                "options_en": ["2 seconds", "At least 20 seconds", "One minute", "It does not matter"],
                "options_rw": ["Amasegonda 2", "Nibura amasegonda 20", "Umunota umwe", "Nta cyo bitwaye"],
                "correct": "b",
            },
            {
                "prompt_en": "Which chlorine strength is used on surfaces and spills?",
                "prompt_rw": "Ni iyihe shimi ikoreshwa ahantu no ku bimeneka?",
                "options_en": ["0.05%", "0.5%", "5%", "Any"],
                "options_rw": ["0.05%", "0.5%", "5%", "Iyo ari yo yose"],
                "correct": "b",
            },
            {
                "prompt_en": "Can you eat an animal that died of an unknown cause if you cook it well?",
                "prompt_rw": "Ushobora kurya itungo ryapfuye impamvu itazwi niba uritetse neza?",
                "options_en": ["Yes, cooking makes it safe", "No, never", "Yes if it died today", "Yes if it is a goat"],
                "options_rw": ["Yego, guteka bituma ridateza ingaruka", "Oya, na rimwe", "Yego niba ryapfuye uyu munsi", "Yego niba ari ihene"],
                "correct": "b",
            },
            {
                "prompt_en": "Gloves mean you no longer need distance. True or false?",
                "prompt_rw": "Uturindantoki bivuga ko utagikeneye intera. Ni byo cyangwa si byo?",
                "options_en": ["True", "False", "True if they are new", "True for animals only"],
                "options_rw": ["Ni byo", "Si byo", "Ni byo niba ari dushya", "Ni byo ku matungo gusa"],
                "correct": "b",
            },
        ],
        "posttest": [
            {
                "prompt_en": "You have just left a household with a suspected case. What do you do first?",
                "prompt_rw": "Uhereye kuva mu rugo rufite umurwayi ukekwaho indwara. Ubanza gukora iki?",
                "options_en": [
                    "Go straight to the next household",
                    "Wash your hands with soap and running water or 0.05% chlorine",
                    "Eat your lunch",
                    "Shake hands with the neighbours",
                ],
                "options_rw": [
                    "Kujya mu rundi rugo ako kanya",
                    "Gukaraba intoki n'isabune n'amazi atemba cyangwa shimi ya 0.05%",
                    "Kurya ifunguro rya saa sita",
                    "Gusuhuzanya n'abaturanyi",
                ],
                "correct": "b",
            },
            {
                "prompt_en": "Why is a shared basin a problem?",
                "prompt_rw": "Kuki ikibumbiro gisangiwe ari ikibazo?",
                "options_en": [
                    "It wastes soap",
                    "The water holds and spreads what you washed off",
                    "It is too heavy",
                    "It is not a problem",
                ],
                "options_rw": [
                    "Gipfusha ubusa isabune",
                    "Amazi abika agakwirakwiza ibyo wakuyeho",
                    "Kiraremereye cyane",
                    "Si ikibazo",
                ],
                "correct": "b",
            },
            {
                "prompt_en": "A herder reports three abortions in his cattle this month. This is:",
                "prompt_rw": "Umworozi amenyesha ko inka ze zavuyemo inda eshatu uku kwezi. Ibi ni:",
                "options_en": [
                    "Normal for cattle",
                    "A reportable animal signal and a brucellosis or RVF risk",
                    "Only a problem if a cow dies",
                    "A matter for the market",
                ],
                "options_rw": [
                    "Ibisanzwe ku nka",
                    "Ikimenyetso cy'amatungo kigomba kumenyeshwa n'akaga ka brucellosis cyangwa RVF",
                    "Ikibazo gusa iyo inka ipfuye",
                    "Ikibazo cy'isoko",
                ],
                "correct": "b",
            },
            {
                "prompt_en": "0.05% chlorine is used for:",
                "prompt_rw": "Shimi ya 0.05% ikoreshwa ku:",
                "options_en": ["Floors and spills", "Hands and skin", "Drinking", "Dead bodies"],
                "options_rw": ["Hasi no ku bimeneka", "Intoki n'uruhu", "Kunywa", "Imirambo"],
                "correct": "b",
            },
            {
                "prompt_en": "The safe working distance from a suspected case is:",
                "prompt_rw": "Intera ikwiye ku murwayi ukekwaho indwara ni:",
                "options_en": ["Half a metre", "One metre", "Two metres or more", "Any distance indoors"],
                "options_rw": ["Igice cya metero", "Metero imwe", "Metero ebyiri cyangwa zirenga", "Intera iyo ari yo yose mu nzu"],
                "correct": "c",
            },
        ],
        "checklist": [
            ("Demonstrates 20-second hand washing covering all surfaces",
             "Yerekana gukaraba amasegonda 20 akoraho hose"),
            ("Uses poured running water, not a shared basin",
             "Akoresha amazi asutswe atemba, atari ikibumbiro gisangiwe"),
            ("States the difference between 0.05% and 0.5% chlorine",
             "Avuga itandukaniro riri hagati ya shimi 0.05% na 0.5%"),
            ("Removes gloves without touching the outside surface",
             "Akuramo uturindantoki atakoze hanze yatwo"),
            ("Keeps two metres from a simulated suspected case",
             "Agumana metero ebyiri n'umurwayi w'igerageza ukekwaho indwara"),
            ("States that an animal dead of unknown cause is never butchered or eaten",
             "Avuga ko itungo ryapfuye impamvu itazwi ritabagwa kandi ritariwa"),
        ],
        "job_aid": {
            "title_en": "Infection prevention at the household",
            "title_rw": "Kwirinda ubwandu mu rugo",
            "body_en": (
                "HAND WASHING — EVERY TIME\n"
                "- Soap and POURED running water, at least 20 seconds\n"
                "- Palms, backs, between fingers, thumbs, nails\n"
                "- Never a shared basin. Never a shared towel\n"
                "- Before and after EVERY household visit\n"
                "- After touching ANY animal, before eating\n"
                "\n"
                "CHLORINE — DO NOT SWAP THESE\n"
                "- 0.05% : hands and skin\n"
                "- 0.5%  : surfaces, spills, bodies\n"
                "\n"
                "DISTANCE\n"
                "- Two metres from any suspected case\n"
                "- Sit outside in open air\n"
                "- Gloves do NOT replace distance\n"
                "- Remove gloves without touching the outside, then wash\n"
                "\n"
                "ANIMALS\n"
                "- NEVER butcher or eat an animal dead of unknown cause\n"
                "- NEVER handle afterbirth or aborted material bare-handed\n"
                "- Boil milk. Cook meat thoroughly\n"
                "- Keep sick animals from healthy animals and from the house\n"
                "- A herd abortion is a REPORTABLE signal\n"
                "\n"
                "REPORT REAL SIGNALS THROUGH THE OFFICIAL CHANNEL IMMEDIATELY."
            ),
            "body_rw": (
                "GUKARABA INTOKI — BURI GIHE\n"
                "- Isabune n'amazi ASUTSWE atemba, nibura amasegonda 20\n"
                "- Ibiganza, inyuma, hagati y'intoki, ibikumwe, inzara\n"
                "- Ntukoreshe ikibumbiro gisangiwe. Ntukoreshe igitambaro gisangiwe\n"
                "- Mbere na nyuma ya BURI rugo usuye\n"
                "- Nyuma yo gukora ku itungo IRYO ARI RYO RYOSE, mbere yo kurya\n"
                "\n"
                "SHIMI — NTUKAZISIMBUZE\n"
                "- 0.05% : intoki n'uruhu\n"
                "- 0.5%  : ahantu, ibimeneka, imirambo\n"
                "\n"
                "INTERA\n"
                "- Metero ebyiri ku murwayi wese ukekwaho indwara\n"
                "- Icara hanze mu mwuka mwiza\n"
                "- Uturindantoki NTIDUSIMBURA intera\n"
                "- Kuramo uturindantoki utakoze hanze, hanyuma ukarabe\n"
                "\n"
                "AMATUNGO\n"
                "- NTUKABAGE cyangwa ngo urye itungo ryapfuye impamvu itazwi\n"
                "- NTUKAFATE ingobyi cyangwa inda yavuyemo n'intoki zambaye ubusa\n"
                "- Teka amata. Teka inyama neza\n"
                "- Shyira amatungo arwaye kure y'ameze neza no kure y'inzu\n"
                "- Inda ivamo mu mukumbi ni ikimenyetso KIGOMBA KUMENYESHWA\n"
                "\n"
                "MENYESHA IBIMENYETSO NYAKURI MU NZIRA YA LETA AKO KANYA."
            ),
        },
        "scenarios": [],
    },

    # ------------------------------------------------------------------ M4
    {
        "code": "M4",
        "title_en": "Risk communication and community engagement",
        "title_rw": "Itumanaho ku kaga no gukorana n'abaturage",
        "summary_en": (
            "Explain risk without causing panic, answer rumours with facts, and keep "
            "the community's trust during an outbreak."
        ),
        "summary_rw": (
            "Gusobanura akaga utateje ubwoba, gusubiza ibihuha ukoresheje ukuri, no "
            "kugumana icyizere cy'abaturage mu gihe cy'icyorezo."
        ),
        "pass_mark": 75,
        "units": [
            {
                "title_en": "Talking about risk without causing panic",
                "title_rw": "Kuvuga ku kaga utateje ubwoba",
                "duration_min": 7,
                "screens": [
                    {
                        "art": "meeting",
                        "text_en": (
                            "Say what you know, say what you do not know, and say what you are "
                            "doing about it. Those three sentences build trust."
                        ),
                        "text_rw": (
                            "Vuga icyo uzi, uvuge icyo utazi, hanyuma uvuge icyo uri gukora. "
                            "Izo nteruro eshatu zubaka icyizere."
                        ),
                        "narration_en": (
                            "Say what you know, say what you do not know, and say what you are doing "
                            "about it. Those three sentences build trust."
                        ),
                    },
                    {
                        "art": "people",
                        "text_en": (
                            "Never promise what you cannot deliver, and never hide a risk. People "
                            "who feel deceived stop reporting."
                        ),
                        "text_rw": (
                            "Ntukigere usezeranya ibyo udashobora gutanga, kandi ntukigere uhisha "
                            "akaga. Abantu bumva bashutswe bareka kumenyesha."
                        ),
                        "narration_en": (
                            "Never promise what you cannot deliver, and never hide a risk. People "
                            "who feel deceived stop reporting."
                        ),
                        "question": {
                            "prompt_en": "A man asks if the illness in the village is Marburg. You do not know. You say:",
                            "prompt_rw": "Umugabo akubaza niba indwara iri mu mudugudu ari Marburg. Ntubizi. Uvuga uti:",
                            "options_en": [
                                "Yes, it is Marburg",
                                "No, it is nothing, do not worry",
                                "I do not know yet. Samples have been taken and we will tell you the result",
                                "Nothing, and walk away",
                            ],
                            "options_rw": [
                                "Yego, ni Marburg",
                                "Oya, nta kintu, ntugire ubwoba",
                                "Sinarabimenya. Hafashwe ibizamini kandi tuzakumenyesha ibisubizo",
                                "Nta cyo, hanyuma ukagenda",
                            ],
                            "correct": "c",
                            "feedback_en": (
                                "Correct. Admitting what you do not know, while saying what is being "
                                "done, keeps trust. Guessing a disease name can start a panic or a "
                                "false reassurance."
                            ),
                            "feedback_rw": (
                                "Ni byo. Kwemera ibyo utazi, mu gihe uvuga ibiri gukorwa, bigumisha "
                                "icyizere. Gukeka izina ry'indwara bishobora gutera ubwoba cyangwa "
                                "guhumuriza nabi."
                            ),
                        },
                    },
                    {
                        "art": "village",
                        "text_en": (
                            "Speak in Kinyarwanda, in short sentences, about what people should do "
                            "today. Avoid technical words."
                        ),
                        "text_rw": (
                            "Vuga mu Kinyarwanda, mu nteruro ngufi, ku byo abantu bagomba gukora "
                            "uyu munsi. Irinde amagambo y'ubuhanga."
                        ),
                        "narration_en": (
                            "Speak in Kinyarwanda, in short sentences, about what people should do "
                            "today. Avoid technical words."
                        ),
                    },
                ],
            },
            {
                "title_en": "Answering rumours and resistance",
                "title_rw": "Gusubiza ibihuha no kwangwa",
                "duration_min": 7,
                "screens": [
                    {
                        "art": "meeting",
                        "text_en": (
                            "Listen first. A rumour usually hides a real fear — about money, about "
                            "burial, about being blamed."
                        ),
                        "text_rw": (
                            "Banza utege amatwi. Igihuha akenshi gihisha ubwoba nyakuri — ku "
                            "mafaranga, ku ishyingura, cyangwa ku gushinjwa."
                        ),
                        "narration_en": (
                            "Listen first. A rumour usually hides a real fear, about money, about "
                            "burial, or about being blamed."
                        ),
                    },
                    {
                        "art": "burial",
                        "text_en": (
                            "Safe burial is the hardest conversation. Explain that the family can "
                            "still take part, be present and be told every step."
                        ),
                        "text_rw": (
                            "Gushyingura neza ni ikiganiro kigoye cyane. Sobanura ko umuryango "
                            "ushobora kugira uruhare, kuhaba, no kumenyeshwa buri ntambwe."
                        ),
                        "narration_en": (
                            "Safe burial is the hardest conversation. Explain that the family can "
                            "still take part, be present, and be told every step."
                        ),
                        "question": {
                            "prompt_en": "A family refuses safe burial, saying tradition requires washing the body. The best response is:",
                            "prompt_rw": "Umuryango wanga gushyingura neza, uvuga ko umuco usaba koza umurambo. Igisubizo cyiza ni:",
                            "options_en": [
                                "Tell them they are breaking the law",
                                "Agree so they stay calm",
                                "Acknowledge the tradition, explain the risk to them, and offer how they can take part safely",
                                "Leave and report the family",
                            ],
                            "options_rw": [
                                "Kubabwira ko barenga amategeko",
                                "Kubemerera kugira ngo batuze",
                                "Kwemera umuco, gusobanura akaga bafite, no kwerekana uko bagira "
                                "uruhare mu buryo butagira ingaruka",
                                "Kugenda ugashinja umuryango",
                            ],
                            "correct": "c",
                            "feedback_en": (
                                "Correct. Respect plus a clear explanation of their own risk, plus a "
                                "way to take part, changes more minds than an order does."
                            ),
                            "feedback_rw": (
                                "Ni byo. Kubaha, hamwe no gusobanura neza akaga bafite, n'uburyo "
                                "bagira uruhare, bihindura imitekerereze kurusha itegeko."
                            ),
                        },
                    },
                    {
                        "art": "report",
                        "text_en": (
                            "Report rumours too. A strong rumour spreading in a village is itself "
                            "information the response team needs."
                        ),
                        "text_rw": (
                            "Menyesha n'ibihuha. Igihuha gikomeye gikwirakwira mu mudugudu na cyo "
                            "ni amakuru itsinda rishinzwe gukora rikeneye."
                        ),
                        "narration_en": (
                            "Report rumours too. A strong rumour spreading in a village is itself "
                            "information the response team needs."
                        ),
                    },
                ],
            },
        ],
        "pretest": [
            {
                "prompt_en": "When you do not know the answer to a community question, you should:",
                "prompt_rw": "Iyo utazi igisubizo cy'ikibazo cy'abaturage, ugomba:",
                "options_en": [
                    "Guess so you look informed",
                    "Say you do not know and say what is being done",
                    "Change the subject",
                    "Say there is no risk",
                ],
                "options_rw": [
                    "Gukeka kugira ngo ugaragare ko uzi",
                    "Kuvuga ko utazi hanyuma ukavuga ibiri gukorwa",
                    "Guhindura ikiganiro",
                    "Kuvuga ko nta kaga kahari",
                ],
                "correct": "b",
            },
            {
                "prompt_en": "A rumour in the village is:",
                "prompt_rw": "Igihuha mu mudugudu ni:",
                "options_en": [
                    "Something to ignore",
                    "Information worth reporting",
                    "Always true",
                    "A police matter",
                ],
                "options_rw": [
                    "Ikintu cyo kwirengagiza",
                    "Amakuru akwiye kumenyeshwa",
                    "Ukuri buri gihe",
                    "Ikibazo cya polisi",
                ],
                "correct": "b",
            },
            {
                "prompt_en": "The best language for community messages is:",
                "prompt_rw": "Ururimi rwiza rw'ubutumwa bw'abaturage ni:",
                "options_en": [
                    "Technical English",
                    "Short sentences in Kinyarwanda about what to do today",
                    "Latin disease names",
                    "Whatever the poster says",
                ],
                "options_rw": [
                    "Icyongereza cy'ubuhanga",
                    "Interuro ngufi mu Kinyarwanda ku byo gukora uyu munsi",
                    "Amazina y'indwara mu kilatini",
                    "Icyo ikibaho kivuga cyose",
                ],
                "correct": "b",
            },
        ],
        "posttest": [
            {
                "prompt_en": "Which three things build trust in a risk message?",
                "prompt_rw": "Ni ibihe bintu bitatu byubaka icyizere mu butumwa bw'akaga?",
                "options_en": [
                    "What you know, what you do not know, what you are doing",
                    "The disease name, the death count, the hospital name",
                    "Promises, reassurance, silence",
                    "Statistics, English words, long explanations",
                ],
                "options_rw": [
                    "Icyo uzi, icyo utazi, n'icyo uri gukora",
                    "Izina ry'indwara, umubare w'abapfuye, izina ry'ibitaro",
                    "Amasezerano, guhumuriza, guceceka",
                    "Imibare, amagambo y'icyongereza, ibisobanuro birebire",
                ],
                "correct": "a",
            },
            {
                "prompt_en": "A family resists safe burial. Your first step is to:",
                "prompt_rw": "Umuryango wanga gushyingura neza. Intambwe yawe ya mbere ni:",
                "options_en": [
                    "Listen and acknowledge the tradition behind the refusal",
                    "Call the police",
                    "Agree to a traditional washing",
                    "Walk away",
                ],
                "options_rw": [
                    "Gutega amatwi no kwemera umuco uri inyuma yo kwanga",
                    "Guhamagara polisi",
                    "Kwemera ko bakoza umurambo mu buryo gakondo",
                    "Kugenda",
                ],
                "correct": "a",
            },
            {
                "prompt_en": "Hiding a risk from the community usually leads to:",
                "prompt_rw": "Guhisha akaga ku baturage akenshi bitera:",
                "options_en": [
                    "Calm that lasts",
                    "People stopping reporting once they learn the truth",
                    "Faster response",
                    "Better trust",
                ],
                "options_rw": [
                    "Amahoro arambye",
                    "Abantu bakareka kumenyesha iyo bamenye ukuri",
                    "Gukora byihuse",
                    "Icyizere cyiza",
                ],
                "correct": "b",
            },
            {
                "prompt_en": "You hear a strong rumour that the health centre is causing the deaths. You should:",
                "prompt_rw": "Wumvise igihuha gikomeye ko ikigo nderabuzima ari cyo gitera impfu. Ugomba:",
                "options_en": [
                    "Ignore it, rumours fade",
                    "Report it as information and address the fear behind it",
                    "Argue publicly with whoever said it",
                    "Repeat it to find out more",
                ],
                "options_rw": [
                    "Kwirengagiza, ibihuha birashira",
                    "Kukimenyesha nk'amakuru kandi ugakemura ubwoba buri inyuma yacyo",
                    "Gushyamirana mu ruhame n'uwakivuze",
                    "Kugisubiramo kugira ngo umenye byinshi",
                ],
                "correct": "b",
            },
        ],
        "checklist": [
            ("Delivers a risk message using what I know / do not know / am doing",
             "Atanga ubutumwa bw'akaga akoresheje icyo nzi / ntazi / ndimo gukora"),
            ("Speaks in plain Kinyarwanda with no technical words",
             "Avuga mu Kinyarwanda cyoroshye nta magambo y'ubuhanga"),
            ("Listens to a rumour before correcting it",
             "Atega amatwi igihuha mbere yo kugikosora"),
            ("Explains safe burial while respecting the family's tradition",
             "Asobanura gushyingura neza yubaha umuco w'umuryango"),
            ("States that rumours are themselves reportable",
             "Avuga ko ibihuha na byo bigomba kumenyeshwa"),
        ],
        "job_aid": {
            "title_en": "Talking to the community during an outbreak",
            "title_rw": "Kuvugana n'abaturage mu gihe cy'icyorezo",
            "body_en": (
                "THE THREE SENTENCES\n"
                "1. This is what we know\n"
                "2. This is what we do not know yet\n"
                "3. This is what we are doing about it\n"
                "\n"
                "ALWAYS\n"
                "- Short sentences, in Kinyarwanda\n"
                "- Say what people should DO today\n"
                "- Name actions, not diseases\n"
                "\n"
                "NEVER\n"
                "- Never promise what you cannot deliver\n"
                "- Never hide a risk\n"
                "- Never guess a disease name\n"
                "- Never argue publicly with a frightened person\n"
                "\n"
                "WHEN YOU MEET A RUMOUR\n"
                "1. Listen to the whole thing\n"
                "2. Find the fear behind it (money, burial, blame)\n"
                "3. Answer the fear, then the fact\n"
                "4. REPORT the rumour — it is information\n"
                "\n"
                "SAFE BURIAL CONVERSATION\n"
                "- Acknowledge the tradition first\n"
                "- Explain the risk to THEM, not to the system\n"
                "- Offer how the family can be present and take part\n"
                "- Never order; never threaten\n"
                "\n"
                "REPORT REAL SIGNALS THROUGH THE OFFICIAL CHANNEL IMMEDIATELY."
            ),
            "body_rw": (
                "INTERURO ESHATU\n"
                "1. Ibi ni byo tuzi\n"
                "2. Ibi ni byo tutaramenya\n"
                "3. Ibi ni byo turi gukora\n"
                "\n"
                "BURI GIHE\n"
                "- Interuro ngufi, mu Kinyarwanda\n"
                "- Vuga icyo abantu bagomba GUKORA uyu munsi\n"
                "- Vuga ibikorwa, atari amazina y'indwara\n"
                "\n"
                "NTA NA RIMWE\n"
                "- Ntukasezeranye ibyo udashobora gutanga\n"
                "- Ntukahishe akaga\n"
                "- Ntukakeke izina ry'indwara\n"
                "- Ntugashyamirane mu ruhame n'umuntu ufite ubwoba\n"
                "\n"
                "IYO UHURIYE N'IGIHUHA\n"
                "1. Tega amatwi byose\n"
                "2. Shaka ubwoba buri inyuma (amafaranga, ishyingura, gushinjwa)\n"
                "3. Subiza ubwoba, hanyuma ukuri\n"
                "4. MENYESHA igihuha — ni amakuru\n"
                "\n"
                "IKIGANIRO KU GUSHYINGURA NEZA\n"
                "- Banza wemere umuco\n"
                "- Sobanura akaga BAFITE, atari ak'urwego\n"
                "- Erekana uko umuryango wahaba ukagira uruhare\n"
                "- Ntutegeke; ntugatere ubwoba\n"
                "\n"
                "MENYESHA IBIMENYETSO NYAKURI MU NZIRA YA LETA AKO KANYA."
            ),
        },
        "scenarios": [
            {
                "title_en": "The village says the clinic brings death",
                "title_rw": "Abaturage bavuga ko ivuriro rizana urupfu",
                "signal_en": (
                    "Families are refusing to bring sick relatives to the health centre because "
                    "three people who went there died. People are hiding patients at home."
                ),
                "signal_rw": (
                    "Imiryango yanga kujyana abarwayi ku kigo nderabuzima kuko abantu batatu "
                    "bahajyanywe bapfuye. Abantu bahisha abarwayi mu ngo."
                ),
                "should_report": True,
                "channel": "human",
                "feedback_en": (
                    "Report this. Hidden patients are undetected cases, and this rumour is itself "
                    "surveillance information. Answer the fear — explain that people arrived very "
                    "late — then explain that coming early is what saves lives."
                ),
                "feedback_rw": (
                    "Bimenyeshe. Abarwayi bahishwe ni abarwayi batamenyekanye, kandi iki gihuha "
                    "ubwacyo ni amakuru yo gukurikirana. Subiza ubwoba — sobanura ko abantu "
                    "bageze kare cyane batinze — hanyuma usobanure ko kuza kare ari byo bikiza."
                ),
            },
        ],
    },
]
