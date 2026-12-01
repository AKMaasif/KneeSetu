"""Care-plan copy in English, Hindi, and Arabic.

The words are general movement and weight guidance for a doctor to approve.
They are written for homes where people sit on the floor, squat, and kneel
in prayer. They do not tell anyone to stop a religious practice, and they
do not recommend surgery or a specific diet prescription.
"""

from __future__ import annotations


def build_plan(
    language: str,
    grade: int,
    bmi: float | None,
    patient_name: str,
    doctor_name: str,
    doctor_note: str = "",
    kind: str = "exercise",
) -> dict:
    lang = language if language in _COPY else "en"
    copy = _COPY[lang]
    if kind == "referral":
        return {
            "language": lang,
            "kind": "referral",
            "title": copy["referral_title"],
            "summary": copy["referral_summary"].format(doctor=doctor_name),
            "exercises": [],
            "weight_guidance": "",
            "floor_sitting": "",
            "squatting": "",
            "prayer": "",
            "safety": copy["safety"],
            "disclaimer": copy["disclaimer"],
            "doctor_note": doctor_note.strip(),
            "doctor_grade": grade,
            "doctor_name": doctor_name,
            "patient_name": patient_name,
        }

    band = "severe" if grade >= 3 else "moderate" if grade == 2 else "mild"
    exercises = [dict(item) for item in copy["exercises"]]
    if grade >= 3:
        exercises = [item for item in exercises if item["id"] != "wall_squat"]
        for item in exercises:
            if item["id"] in copy["gentler_dose"]:
                item["dose"] = copy["gentler_dose"][item["id"]]

    return {
        "language": lang,
        "kind": "exercise",
        "title": copy["title"],
        "summary": copy["summary"][band].format(name=patient_name, doctor=doctor_name, grade=grade),
        "exercises": exercises,
        "weight_guidance": _weight_text(copy, bmi),
        "floor_sitting": copy["floor_sitting"],
        "squatting": copy["squatting"],
        "prayer": copy["prayer"],
        "safety": copy["safety"],
        "disclaimer": copy["disclaimer"],
        "doctor_note": doctor_note.strip(),
        "doctor_grade": grade,
        "doctor_name": doctor_name,
        "patient_name": patient_name,
    }


def _weight_text(copy: dict, bmi: float | None) -> str:
    if bmi is None:
        return copy["weight"]["unknown"]
    if bmi < 18.5:
        return copy["weight"]["low"]
    if bmi < 25:
        return copy["weight"]["steady"]
    if bmi < 30:
        return copy["weight"]["over"]
    return copy["weight"]["obese"]


_EX_EN = [
    {
        "id": "sit_to_stand",
        "name": "Sit to stand",
        "detail": "Use a firm chair. Stand up fully, then sit back down with control. Use your hands only if you need them for balance.",
        "dose": "2 sets of 6 to 8, most days.",
    },
    {
        "id": "leg_raise",
        "name": "Straight leg raise on a mat",
        "detail": "Lie on your back on a mat. Tighten the thigh, lift the straight leg a short way, then lower it slowly. This can be done on the floor at home.",
        "dose": "2 sets of 8 on each leg.",
    },
    {
        "id": "knee_press",
        "name": "Seated knee press",
        "detail": "Sit with the leg out in front of you, on a chair or on the mat. Gently press the back of the knee downward and hold.",
        "dose": "Hold for 5 seconds, 8 times each leg.",
    },
    {
        "id": "wall_squat",
        "name": "Small wall squat",
        "detail": "Stand with your back lightly against a wall. Slide down only a short way, stop before the pain sharpens, then come back up. Skip this if the knee is hot or very swollen.",
        "dose": "2 sets of 6.",
    },
    {
        "id": "walk",
        "name": "Short walks and ankle pumps",
        "detail": "Point and flex the feet, then walk for a length of time that does not leave the knee worse the next day. A walk to the lane is enough to start.",
        "dose": "Most days, at a pace you can talk through.",
    },
]

_COPY = {
    "en": {
        "title": "Knee care plan",
        "summary": {
            "mild": (
                "{name}, Dr {doctor} approved this plan after reviewing your check. "
                "The recorded grade is Kellgren–Lawrence {grade}. "
                "The aim is to keep the knee moving and the thigh strong, and to ease load on the joint."
            ),
            "moderate": (
                "{name}, Dr {doctor} approved this plan. The recorded grade is Kellgren–Lawrence {grade}. "
                "Strength around the knee and small changes to floor sitting, squatting, and kneeling matter as much as the picture on the X-ray."
            ),
            "severe": (
                "{name}, Dr {doctor} approved a gentler plan. The recorded grade is Kellgren–Lawrence {grade}. "
                "Keep the movements small, stop if pain sharpens, and use the referral if your doctor has asked you to be seen in clinic."
            ),
        },
        "exercises": _EX_EN,
        "gentler_dose": {
            "sit_to_stand": "1 set of 5, and only on a day the knee is settled.",
            "leg_raise": "1 set of 6 on each leg.",
            "knee_press": "Hold for 5 seconds, 5 times each leg.",
            "walk": "A few minutes at a time, more than once in the day if that feels better than one long walk.",
        },
        "weight": {
            "low": "Your recorded BMI is under 18.5. Do not try to lose weight. Eat regular meals, and ask your doctor if poor appetite is part of the problem.",
            "steady": "Your weight is in a steady range for your height. The useful work is strength and regular walking, not a weight-loss diet.",
            "over": "A modest reduction in weight can take load off a painful knee. Practical steps: a smaller portion of fried snacks, more vegetables and dal or beans, and a short walk after meals. This is general guidance, not a personal diet.",
            "obese": "Extra body weight adds load across the knee with every step. Even a small loss can make stairs and standing easier. Start with portion size, fewer sugary drinks, and the walks in this plan. Ask your doctor before any strong diet. This is general guidance, not a personal diet.",
            "unknown": "Weight advice needs a height and weight on the screening form. Your doctor can add a note.",
        },
        "floor_sitting": "If you cook or eat on the floor, use a low stool or a firm cushion so the knee is not held in a deep bend for the whole meal. Stand up and stretch the knee every so often.",
        "squatting": "A deep squat, including over a squatting toilet, bends the painful knee a long way. A raised seat or a grab bar lets you avoid the deepest part. Do not force a squat when the knee is swollen. Habitual deep squatting is something to change a little, not a rule to be frightened by.",
        "prayer": "If you kneel or bow in prayer and the knee hurts, you can pray seated on a chair or the edge of the bed. Many people do this when a joint is painful. This is movement advice, not religious instruction. Follow what you, and a teacher you trust, are comfortable with.",
        "safety": "Stop a movement if the pain becomes sharp, the knee locks, or you feel dizzy. An ache that settles within a day is different from pain that is still worse the next morning. Skip the exercises and seek care the same day if the knee is hot, you have a fever, or you cannot take weight on the leg.",
        "disclaimer": "This plan was approved by a doctor inside KneeSetu. It is general guidance for knee osteoarthritis care. It is not a cure, not a reason to stop other treatment, and not a surgical opinion.",
        "referral_title": "Your doctor has asked for a clinic review",
        "referral_summary": "Dr {doctor} has reviewed your KneeSetu check and wants you seen in clinic rather than managed with a home plan alone. Please follow the appointment path your clinic gave you. If the knee is hot, you have a fever, or you cannot take weight, go to urgent care.",
    },
    "hi": {
        "title": "घुटने की देखभाल योजना",
        "summary": {
            "mild": (
                "{name}, डॉक्टर {doctor} ने आपकी जाँच देखने के बाद यह योजना मंज़ूर की है। "
                "दर्ज ग्रेड केलग्रेन–लॉरेंस {grade} है। "
                "मकसद घुटने को चलाते रहना, जाँघ को मज़बूत रखना, और जोड़ पर भार थोड़ा कम करना है।"
            ),
            "moderate": (
                "{name}, डॉक्टर {doctor} ने यह योजना मंज़ूर की है। दर्ज ग्रेड केलग्रेन–लॉरेंस {grade} है। "
                "एक्स-रे के साथ-साथ घुटने के आसपास की ताकत, और फर्श पर बैठने, उकड़ूँ बैठने और घुटने टेकने के छोटे बदलाव भी ज़रूरी हैं।"
            ),
            "severe": (
                "{name}, डॉक्टर {doctor} ने एक हल्की योजना मंज़ूर की है। दर्ज ग्रेड केलग्रेन–लॉरेंस {grade} है। "
                "हरकतें छोटी रखें। दर्द तेज़ हो तो रुक जाएँ। अगर डॉक्टर ने क्लिनिक बुलाया है तो वह मुलाकात रखें।"
            ),
        },
        "exercises": [
            {
                "id": "sit_to_stand",
                "name": "कुर्सी से उठना-बैठना",
                "detail": "मज़बूत कुर्सी लें। पूरा खड़े हों, फिर काबू के साथ बैठें। संतुलन के लिए हाथ तभी लगाएँ जब ज़रूरत हो।",
                "dose": "ज़्यादातर दिनों में 6 से 8 बार के 2 दौर।",
            },
            {
                "id": "leg_raise",
                "name": "चटाई पर सीधी टाँग उठाना",
                "detail": "पीठ के बल चटाई पर लेटें। जाँघ कसी रखें, सीधी टाँग थोड़ी ऊपर उठाएँ, फिर धीरे नीचे लाएँ। यह घर में फर्श पर हो सकता है।",
                "dose": "हर टाँग पर 8 बार के 2 दौर।",
            },
            {
                "id": "knee_press",
                "name": "बैठकर घुटना दबाना",
                "detail": "कुर्सी या चटाई पर टाँग आगे रखकर बैठें। घुटने के पिछले हिस्से को धीरे नीचे दबाएँ और रोककर रखें।",
                "dose": "5 सेकंड रोककर, हर टाँग पर 8 बार।",
            },
            {
                "id": "wall_squat",
                "name": "दीवार के सहारे छोटा स्क्वाट",
                "detail": "पीठ हल्की दीवार से लगाकर खड़े हों। बहुत कम नीचे जाएँ, दर्द तेज़ होने से पहले रुकें, फिर ऊपर आएँ। घुटना गर्म या बहुत सूजा हो तो यह न करें।",
                "dose": "6 बार के 2 दौर।",
            },
            {
                "id": "walk",
                "name": "छोटी चाल और टखने की हरकत",
                "detail": "पैर आगे-पीछे मोड़ें, फिर इतनी देर चलें कि अगले दिन घुटना ज़्यादा खराब न हो। गली तक की चाल से शुरुआत काफी है।",
                "dose": "ज़्यादातर दिन, ऐसी चाल जिसमें बात कर सकें।",
            },
        ],
        "gentler_dose": {
            "sit_to_stand": "5 बार का 1 दौर, और उसी दिन जब घुटना शांत हो।",
            "leg_raise": "हर टाँग पर 6 बार का 1 दौर।",
            "knee_press": "5 सेकंड रोककर, हर टाँग पर 5 बार।",
            "walk": "कुछ मिनट, दिन में एक से अधिक बार, अगर एक लंबी चाल से यह बेहतर लगे।",
        },
        "weight": {
            "low": "आपका बीएमआई 18.5 से कम है। वज़न घटाने की कोशिश न करें। समय पर भोजन करें। भूख कम है तो डॉक्टर से कहें।",
            "steady": "कद के हिसाब से वज़न स्थिर दायरे में है। काम ताकत और नियमित चाल का है, वज़न घटाने की सख्त डाइट का नहीं।",
            "over": "थोड़ा वज़न कम होने से दर्द वाले घुटने पर भार घट सकता है। व्यावहारिक बातें: तले नाश्ते की मात्रा थोड़ी कम, सब्ज़ी और दाल ज़्यादा, भोजन के बाद छोटी चाल। यह सामान्य सलाह है, निजी डाइट नहीं।",
            "obese": "अतिरिक्त वज़न हर कदम पर घुटने पर भार बढ़ाता है। थोड़ी कमी भी सीढ़ियों और खड़े होने को आसान कर सकती है। थाली की मात्रा, मीठे पेय कम करना, और इस योजना की चाल से शुरू करें। सख्त डाइट से पहले डॉक्टर से पूछें। यह सामान्य सलाह है, निजी डाइट नहीं।",
            "unknown": "वज़न की सलाह के लिए जाँच फॉर्म पर कद और वज़न चाहिए। डॉक्टर एक नोट जोड़ सकते हैं।",
        },
        "floor_sitting": "अगर आप फर्श पर बैठकर खाना बनाते या खाते हैं, तो नीची स्टूल या मज़बूत गद्दी लें ताकि घुटना पूरे समय बहुत मुड़ा न रहे। बीच-बीच में उठकर घुटने को सीधा करें।",
        "squatting": "गहरा उकड़ूँ, जिसमें स्क्वाट शौचालय भी आता है, दर्द वाले घुटने को बहुत मोड़ता है। ऊँची सीट या सहारे की छड़ सबसे गहरे मोड़ से बचाती है। सूजन हो तो ज़बरदस्ती न बैठें। रोज़ के गहरे स्क्वाट को थोड़ा बदलना है, डरने का नियम नहीं।",
        "prayer": "अगर पूजा या नमाज़ में घुटना टेकने या झुकने से दर्द होता है, तो कुर्सी या चारपाई के किनारे बैठकर प्रार्थना कर सकते हैं। जोड़ दुखने पर बहुत लोग ऐसा करते हैं। यह हरकत की सलाह है, धर्म की आज्ञा नहीं। जो आपको और आपके विश्वसनीय गुरु या इमाम को ठीक लगे, वही करें।",
        "safety": "दर्द तेज़ हो, घुटना अटक जाए, या चक्कर आए तो हरकत रोक दें। जो दर्द एक दिन में शांत हो जाए, वह अगली सुबह तक बढ़े दर्द से अलग है। घुटना गर्म हो, बुखार हो, या पैर पर भार न ले सकें तो व्यायाम छोड़कर उसी दिन देखभाल लें।",
        "disclaimer": "यह योजना KneeSetu में एक डॉक्टर ने मंज़ूर की है। यह घुटने के ऑस्टियोआर्थराइटिस की सामान्य सलाह है। यह इलाज का वादा नहीं, दूसरी दवा बंद करने का कारण नहीं, और सर्जरी की राय नहीं है।",
        "referral_title": "डॉक्टर ने क्लिनिक में दिखाने को कहा है",
        "referral_summary": "डॉक्टर {doctor} ने आपकी KneeSetu जाँच देख ली है और चाहते हैं कि आप केवल घर की योजना पर न रहें, क्लिनिक में दिखें। अपने क्लिनिक का रास्ता अपनाएँ। घुटना गर्म हो, बुखार हो, या पैर पर भार न ले सकें तो तुरंत देखभाल लें।",
    },
    "ar": {
        "title": "خطة العناية بالركبة",
        "summary": {
            "mild": (
                "{name}، وافق الدكتور {doctor} على هذه الخطة بعد مراجعة الفحص. "
                "الدرجة المسجّلة هي كيلغرين–لورنس {grade}. "
                "الهدف أن تبقى الركبة متحركة وعضلة الفخذ قوية، مع تخفيف الحمل على المفصل."
            ),
            "moderate": (
                "{name}، وافق الدكتور {doctor} على هذه الخطة. الدرجة المسجّلة هي كيلغرين–لورنس {grade}. "
                "تقوية ما حول الركبة، وتعديل الجلوس على الأرض والقرفصاء والركوع، لا تقل أهمية عن صورة الأشعة."
            ),
            "severe": (
                "{name}، وافق الدكتور {doctor} على خطة ألطف. الدرجة المسجّلة هي كيلغرين–لورنس {grade}. "
                "اجعل الحركة قصيرة، وتوقف إذا اشتد الألم، والتزم بموعد العيادة إذا طلب الطبيب ذلك."
            ),
        },
        "exercises": [
            {
                "id": "sit_to_stand",
                "name": "القيام من الكرسي والجلوس",
                "detail": "استخدم كرسيًا ثابتًا. قف وقوفًا كاملًا ثم اجلس بتحكم. لا تستخدم يديك إلا إذا احتجت إليهما للتوازن.",
                "dose": "مجموعتان من 6 إلى 8 تكرارات، في أغلب الأيام.",
            },
            {
                "id": "leg_raise",
                "name": "رفع الساق ممدودة على الحصيرة",
                "detail": "استلقِ على ظهرك على حصيرة. شد عضلة الفخذ، ارفع الساق ممدودة قليلًا، ثم أنزلها ببطء. يمكن أداء هذا على الأرض في البيت.",
                "dose": "مجموعتان من 8 لكل ساق.",
            },
            {
                "id": "knee_press",
                "name": "ضغط الركبة وأنت جالس",
                "detail": "اجلس والساق ممدودة أمامك على كرسي أو على الحصيرة. اضغط مؤخرة الركبة بلطف إلى الأسفل واثبت.",
                "dose": "اثبت 5 ثوانٍ، 8 مرات لكل ساق.",
            },
            {
                "id": "wall_squat",
                "name": "قرفصاء صغير بالاستناد إلى الجدار",
                "detail": "قف وظهرك يلامس الجدار بلطف. انزل مسافة قصيرة فقط، وتوقف قبل أن يشتد الألم، ثم اصعد. تجاوز هذا التمرين إذا كانت الركبة ساخنة أو متورمة كثيرًا.",
                "dose": "مجموعتان من 6.",
            },
            {
                "id": "walk",
                "name": "مشي قصير وتحريك الكاحل",
                "detail": "حرّك القدم إلى الأعلى والأسفل، ثم امشِ مدة لا تجعل الركبة أسوأ في اليوم التالي. المشي حتى طرف الحارة بداية كافية.",
                "dose": "في أغلب الأيام، بخطى تستطيع معها الكلام.",
            },
        ],
        "gentler_dose": {
            "sit_to_stand": "مجموعة واحدة من 5، وفي يوم تكون فيه الركبة هادئة فقط.",
            "leg_raise": "مجموعة واحدة من 6 لكل ساق.",
            "knee_press": "اثبت 5 ثوانٍ، 5 مرات لكل ساق.",
            "walk": "بضع دقائق في المرة، وأكثر من مرة في اليوم إذا كان ذلك أهون من مشي طويل واحد.",
        },
        "weight": {
            "low": "مؤشر كتلة الجسم أقل من 18.5. لا تحاول إنقاص الوزن. تناول وجبات منتظمة، وأخبر الطبيب إذا كانت الشهية ضعيفة.",
            "steady": "وزنك في مدى مستقر مقارنة بطولك. العمل المفيد هو التقوية والمشي المنتظم، لا حمية قاسية لإنقاص الوزن.",
            "over": "خفض متواضع في الوزن قد يخفف الحمل على الركبة المؤلمة. خطوات عملية: كمية أقل من المقليات، وخضار وبقول أكثر، ومشية قصيرة بعد الوجبات. هذه إرشادات عامة وليست حمية خاصة بك.",
            "obese": "الوزن الزائد يزيد الحمل على الركبة مع كل خطوة. حتى نقص بسيط قد يسهّل الدرج والوقوف. ابدأ بحجم الطبق وتقليل المشروبات السكرية والمشي المذكور هنا. اسأل الطبيب قبل أي حمية شديدة. هذه إرشادات عامة وليست حمية خاصة بك.",
            "unknown": "نصيحة الوزن تحتاج إلى الطول والوزن في استمارة الفحص. يستطيع الطبيب إضافة ملاحظة.",
        },
        "floor_sitting": "إذا كنت تطبخ أو تأكل على الأرض، فاستخدم مقعدًا منخفضًا أو وسادة ثابتة حتى لا تبقى الركبة مثنية بشدة طوال الوقت. قف ومدّ الركبة بين الحين والآخر.",
        "squatting": "القرفصاء العميق، ومنه استخدام مرحاض القرفصاء، يثني الركبة المؤلمة كثيرًا. مقعد مرتفع أو مقبض يساعدك على تجنب أعمق جزء. لا تجبر الركبة على القرفصاء وهي متورمة. الاعتياد على القرفصاء العميق شيء يُعدَّل بهدوء، لا قاعدة للخوف.",
        "prayer": "إذا كان الركوع أو السجود يؤلم الركبة، فيمكن أداء الصلاة جالسًا على كرسي أو على طرف السرير. كثير من الناس يفعلون ذلك عندما يؤلم المفصل. هذه نصيحة في الحركة وليست فتوى. اتبع ما ترتاح إليه أنت ومن تثق به من أهل العلم.",
        "safety": "أوقف الحركة إذا أصبح الألم حادًا، أو انقفلت الركبة، أو شعرت بدوار. الألم الذي يهدأ خلال يوم يختلف عن ألم يبقى أسوأ في صباح اليوم التالي. إذا سخنت الركبة أو أصبت بحمى أو عجزت عن تحميل وزنك على الساق، فاترك التمارين واطلب الرعاية في اليوم نفسه.",
        "disclaimer": "وافق طبيب على هذه الخطة داخل KneeSetu. هي إرشاد عام للعناية بخشونة الركبة. ليست وعدًا بالشفاء، ولا سببًا لإيقاف علاج آخر، ولا رأيًا جراحيًا.",
        "referral_title": "طلب طبيبك مراجعة في العيادة",
        "referral_summary": "راجع الدكتور {doctor} فحص KneeSetu ويفضّل أن تُرى في العيادة بدل الاعتماد على خطة منزلية وحدها. اتبع طريق الموعد الذي أعطته لك عيادتك. إذا سخنت الركبة أو أصبت بحمى أو عجزت عن تحميل وزنك، فاذهب إلى رعاية عاجلة.",
    },
}
