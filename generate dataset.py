# -*- coding: utf-8 -*-
"""
Synthetic Saudi-Arabic SMS dataset generator (smishing vs. legitimate).

Method: hand-written message templates (Saudi dialect, modelled on the three scam
types warned about by CST: fake job offers, fake personal-data update requests,
fake prize notices + legitimate service / personal / promotional SMS), filled with
random slot values (names, banks, amounts, cities...), random URLs, and light
"human" noise (hamza/ta-marbuta variation, digit style, emojis, typos).
No real personal data and no real phone numbers/URLs of victims are used.
"""
import random, re, string, csv
from string import Formatter

random.seed(2026)

# ---------------------------------------------------------------- entities
BANKS = [("مصرف الراجحي","alrajhi","alrajhibank.com.sa"),("البنك الأهلي","alahli","alahli.com"),
         ("بنك الرياض","riyadbank","riyadbank.com"),("بنك ساب","sab","sab.com"),
         ("البنك السعودي الفرنسي","alfransi","alfransi.com.sa"),("بنك الإنماء","alinma","alinma.com"),
         ("بنك البلاد","bilad","bankalbilad.com"),("STC Pay","stcpay","stcpay.com.sa")]
TELCOS = [("stc","stc","stc.com.sa"),("موبايلي","mobily","mobily.com.sa"),("زين","zain","sa.zain.com")]
MERCHANTS = [("جرير","jarir","jarir.com"),("نون","noon","noon.com"),("أمازون","amazon","amazon.sa"),
             ("هنقرستيشن","hungerstation","hungerstation.com"),("جاهز","jahez","jahez.net"),
             ("ايكيا","ikea","ikea.com"),("اكسترا","extra","extra.com"),("نمشي","namshi","namshi.com")]
COURIERS = [("سمسا","smsa","smsaexpress.com"),("أرامكس","aramex","aramex.com"),
            ("البريد السعودي","spl","splonline.com.sa"),("ناقل","naqel","naqelexpress.com"),("DHL","dhl","dhl.com")]
GOV = {"absher":"absher.sa","nafath":"nafath.sa","najiz":"najiz.sa","zatca":"zatca.gov.sa",
       "jadarat":"jadarat.sa","qiwa":"qiwa.sa","moh":"moh.gov.sa","hrsd":"hrsd.gov.sa","uob":"ub.edu.sa"}
COMPANIES = ["أرامكو","سابك","نيوم","المراعي","الخطوط السعودية","شركة الكهرباء","مجموعة بن لادن","جرير","stc","الراجحي"]
BRANDS = [("زين","zain"),("موبايلي","mobily"),("stc","stc"),("جرير","jarir"),("نون","noon"),("أمازون","amazon"),
          ("البيك","albaik"),("هنقرستيشن","hungerstation"),("مصرف الراجحي","alrajhi"),("المراعي","almarai")]
NAMES = ["محمد","عبدالله","سارة","نورة","فهد","خالد","ريم","سلطان","منى","عبدالعزيز","تركي","لينا","ماجد","هدى","بندر"]
CITIES = ["الرياض","جدة","الدمام","أبها","بيشة","تبوك","المدينة المنورة","مكة","الخبر","حائل","نجران","جازان","القصيم"]
DAYS = ["السبت","الأحد","الاثنين","الثلاثاء","الأربعاء","الخميس","الجمعة"]
MONTHS = ["محرم","صفر","رجب","شعبان","رمضان","شوال","يناير","مارس","مايو","سبتمبر","نوفمبر"]
JOBS = ["موظف استقبال","خدمة عملاء","محاسب","مدخل بيانات","مندوب مبيعات","حارس أمن","فني صيانة","سكرتير","مشرف مبيعات"]
PRIZES = ["جوال آيفون 16","لابتوب ماك بوك","رحلة عمرة مجانية","قسيمة شرائية","سبيكة ذهب","جهاز بلايستيشن 5","ساعة ذكية"]
CARS = ["تويوتا لاند كروزر","هيونداي النترا","لكزس","نيسان باترول","جي إم سي يوكن"]
PKGS = ["انترنت مفتوح","جيجا بلس","سوا 200","باقة الشباب","باقة ٥٠٠ جيجا"]
SERVICES = ["الجوازات","المرور","الأحوال المدنية","المحكمة العامة"]
TLD_BAD = ["top","xyz","online","site","icu","cc","vip","info","click","live","shop","club"]
TLD_MID = ["com","net","org","co","me","app"]
WORDS = ["verify","update","secure","login","account","service","support","gift","prize","claim","offer","jobs","careers","portal","id","pay"]
SHORT = ["bit.ly","tinyurl.com","cutt.ly","rb.gy","is.gd","t.ly","shorturl.at","ow.ly"]

def rs(n, chars=string.ascii_letters+string.digits): return "".join(random.choice(chars) for _ in range(n))
def rd(n): return "".join(random.choice(string.digits) for _ in range(n))

# ---------------------------------------------------------------- URL builders
def _path():
    r = random.random()
    if r < .4: return ""
    if r < .7: return "/" + random.choice(WORDS) + random.choice(["","/"+rs(5)])
    return "/?id=" + rd(random.randint(4,8))

def _scheme(p_https=.5, p_http=.25):
    r = random.random()
    return "https://" if r < p_https else ("http://" if r < p_https+p_http else "")

def bad_url(slug):
    r = random.random(); w = random.choice(WORDS)
    if r < .38:
        return f"{_scheme(.6,.25)}{random.choice(SHORT)}/{rs(random.randint(5,7))}"
    if r < .68:
        d = random.choice([f"{slug}-{w}", f"{slug}{w}", f"{w}-{slug}", f"{slug}{rd(2)}-{w}"])
        return f"{_scheme()}{d}.{random.choice(TLD_BAD)}{_path()}"
    if r < .88:
        d = random.choice([f"{slug}-{w}", f"{w}-{slug}", f"{slug}-sa", f"{slug}{w}"])
        return f"{_scheme(.7,.2)}{d}.{random.choice(TLD_MID)}{_path()}"
    if r < .92:
        return f"http://{random.randint(11,223)}.{random.randint(0,255)}.{random.randint(0,255)}.{random.randint(1,254)}/{w}{_path()}"
    return f"{_scheme()}{slug}.sa.{w}-{rs(4,string.ascii_lowercase)}.{random.choice(TLD_BAD)}{_path()}"

def good_url(domain):
    if random.random() < .08:                       # legitimate senders also use shorteners sometimes
        return f"https://bit.ly/{rs(random.randint(6,7))}"
    www = "www." if (random.random() < .3 and domain.count(".") == 1) else ""
    p = random.choice(["", "", "/ar", "/ar/help", "/s/" + rs(5), "/track/" + rd(6)])
    return f"{'https://' if random.random()<.85 else ''}{www}{domain}{p}"

def meet_url():
    return random.choice([f"https://zoom.us/j/{rd(10)}", f"https://meet.google.com/{rs(3,string.ascii_lowercase)}-{rs(4,string.ascii_lowercase)}-{rs(3,string.ascii_lowercase)}",
                          f"https://teams.microsoft.com/l/meetup-join/{rs(8)}", f"https://maps.app.goo.gl/{rs(10)}"])

# ---------------------------------------------------------------- templates
# (template_id, label, category, text, url_spec)
# url_spec: None | ("bad", key) | ("good", key) | ("meet",)
# key: bank|telco|merchant|courier|brand|gov:<name>|generic
S, L = 1, 0
T = []
def add(tid, lab, cat, text, url=None): T.append((tid, lab, cat, text, url))

# ---- scam: fake job offers
add("S01",S,"job","وظائف شاغرة في {company} بدون خبرة والراتب {salary} ريال + سكن ومواصلات. سجل بياناتك الحين من هنا {url}",("bad","generic"))
add("S02",S,"job","تعلن شركة {company} عن حاجتها لموظفين وموظفات في {city} براتب {salary} ريال. للتواصل واتساب {phone}")
add("S03",S,"job","مبروك تم قبولك مبدئياً في وظيفة {job} لدى {company}. لتثبيت القبول سدد رسوم التسجيل {fee} ريال عبر {url}",("bad","generic"))
add("S04",S,"job","شغل من البيت يا {name}! دخل يومي {daily} ريال بس بجوالك وبدون خبرة. ما بتلقى فرصة مثلها، سجل {url}",("bad","generic"))
add("S05",S,"job","حياك الله، وظائف {company} رجال ونساء، الدوام جزئي والراتب {salary} ريال. ارسل اسمك ورقم هويتك على {phone} واتساب")
add("S06",S,"job","تم ترشيحك لوظيفة {job} في {company}، الراتب {salary}، لازم تسجل قبل لا تروح الفرصة {url}",("bad","generic"))
add("S07",S,"job","جدارة: تم قبولك في وظيفة حكومية براتب {salary} ريال. لتأكيد الحجز حدّث بياناتك البنكية {url}",("bad","jadarat"))
add("S08",S,"job","مطلوب موظفين استقبال وخدمة عملاء في {city} بدون شهادة، راتب {salary}. للتقديم {url}",("bad","generic"))
add("S09",S,"job","فرصة ذهبية! وظيفة {job} في {company} براتب {salary} + عمولات، المقاعد محدودة، سجل الان {url}",("bad","generic"))
# ---- scam: fake personal-data update / account suspension
add("D01",S,"data_update","عزيزي العميل، تم ايقاف حسابك في {bank} مؤقتاً لعدم تحديث بياناتك. حدث بياناتك الحين لتفادي الاغلاق النهائي {url}",("bad","bank"))
add("D02",S,"data_update","{bank}: لاحظنا نشاط مشبوه على بطاقتك، لازم تأكد بيانات البطاقة ورقم الجوال خلال ٢٤ ساعة {url}",("bad","bank"))
add("D03",S,"data_update","أبشر: تم تعليق خدماتك بسبب عدم تحديث رقم الهوية والجوال. حدّث بياناتك الحين عبر {url}",("bad","gov:absher"))
add("D04",S,"data_update","نفاذ: يرجى تحديث بياناتك الشخصية لتجنب ايقاف حسابك {url}",("bad","gov:nafath"))
add("D05",S,"data_update","تنبيه: شريحتك {telco} بتنقطع خلال ساعتين اذا ما وثقت بياناتك، وثقها من هنا {url}",("bad","telco"))
add("D06",S,"data_update","هيئة الزكاة: لديك مبلغ مسترد {amt} ريال، ادخل بياناتك البنكية لاستلامه {url}",("bad","gov:zatca"))
add("D07",S,"data_update","تم خصم {amt} ريال من حسابك عن عملية لم تقم بها لدى {merchant}، اذا ما كنت انت اضغط هنا لالغاء العملية {url}",("bad","bank"))
add("D08",S,"data_update","عاجل: حسابك في {bank} بيتجمد! ارسل رمز التحقق اللي وصلك على {phone} لتوثيق حسابك")
add("D09",S,"data_update","تم تحديث نظام {bank}، يرجى تسجيل الدخول وتأكيد بياناتك لضمان استمرار الخدمة {url}",("bad","bank"))
# ---- scam: fake prize notices
add("P01",S,"prize","مبروك! فزت بجائزة {prize} من {brand}. لاستلام جائزتك ادخل الرابط {url}",("bad","brand"))
add("P02",S,"prize","عزيزي المشترك تم اختيار رقمك للفوز بمبلغ {amt} ريال في سحب {brand}، سجل بياناتك {url}",("bad","brand"))
add("P03",S,"prize","الف مبروك يا {name}! ربحت {prize}، رسوم الشحن {fee} ريال فقط، استلمها من {url}",("bad","brand"))
add("P04",S,"prize","سحب رمضان: رقمك فاز بسيارة {car}! تواصل معنا واتساب {phone} قبل انتهاء المدة")
add("P05",S,"prize","هدية من {brand}: لف العجلة وفز بقسيمة شرائية بقيمة {amt} ريال {url}",("bad","brand"))
add("P06",S,"prize","يا هلا يا {name}، انت المحظوظ اليوم! تم اختيارك للفوز بـ{prize} ضمن حملة {brand}، اضغط {url} وخذ جايزتك قبل ما تنتهي",("bad","brand"))
add("P07",S,"prize","stc: تم اختيار رقمك ضمن سحب نقاط الولاء، ربحت {amt} ريال رصيد. فعّلها من {url}",("bad","telco"))
add("P08",S,"prize","برنامج {brand} للمكافآت: حصلت على {pts} نقطة مجانية، تنتهي اليوم! استبدلها {url}",("bad","brand"))
# ---- twins: identical wording, label decided by the URL (the hardest and most realistic case)
twins = [
 ("W1","data_update","تنبيه: تم تسجيل مخالفة مرورية على مركبتك بمبلغ {amt} ريال. لعرض المخالفة وسدادها قبل مضاعفة المبلغ: {url}","gov:absher"),
 ("W2","data_update","شحنتك رقم {track} معلقة بسبب نقص في العنوان. لإكمال التوصيل حدّث عنوانك خلال ٤٨ ساعة: {url}","courier"),
 ("W3","data_update","عميلنا العزيز، بطاقتك المنتهية بـ{card} قاربت على الانتهاء. لطلب بطاقة جديدة وتحديث بيانات التوصيل: {url}","bank"),
 ("W4","data_update","فاتورتك المستحقة {amt} ريال، سدد قبل {day} لتجنب ايقاف الخدمة: {url}","telco"),
 ("W5","data_update","موعدك في {service} يوم {day} الساعة {time}. لتأكيد الحضور او الالغاء: {url}","gov:absher"),
]
for tid,cat,txt,key in twins:
    add(tid,S,cat,txt,("bad",key)); add(tid,L,"legit_service",txt,("good",key))

# ---- legitimate: OTP / bank notifications (no link)
add("L01",L,"legit_otp","رمز التحقق {otp}. لا تشاركه مع أي شخص حتى موظفي {bank}.")
add("L02",L,"legit_otp","{otp} هو رمز الدخول لتطبيق {bank}. صالح لمدة ٥ دقائق، لا تعطيه لأحد.")
add("L03",L,"legit_otp","استخدم الرمز {otp} لتأكيد عملية الشراء بمبلغ {amt} ريال لدى {merchant}.")
add("L04",L,"legit_bank","شراء انترنت بمبلغ {amt} ريال لدى {merchant} بالبطاقة المنتهية بـ{card}. الرصيد المتاح {bal} ريال.")
add("L05",L,"legit_bank","تم ايداع مبلغ {amt} ريال في حسابك المنتهي بـ{card}. {bank}")
add("L06",L,"legit_bank","حوالة واردة بمبلغ {amt} ريال من {name} الى حسابك. الرصيد {bal} ريال")
# ---- legitimate: bank awareness / services with official links (urgent tone on purpose)
add("L07",L,"legit_bank","تنبيه أمني من {bank}: لا نطلب منك ابداً تحديث بياناتك عبر الرسائل او الروابط. اذا وصلتك رسالة مشبوهة بلغ عنها {url}",("good","bank"))
add("L08",L,"legit_bank","عزيزي العميل، تم تحديث بياناتك بنجاح في {bank}. لعرض التفاصيل زر موقعنا {url}",("good","bank"))
# ---- legitimate: government / education
add("L09",L,"legit_gov","أبشر: تم تجديد رخصة القيادة بنجاح. يمكنك الاطلاع على التفاصيل عبر {url}",("good","gov:absher"))
add("L10",L,"legit_gov","أبشر: نفيدكم بانتهاء صلاحية اقامة التابع {name} بعد ٣٠ يوم، للتجديد عبر {url}",("good","gov:absher"))
add("L11",L,"legit_gov","الموارد البشرية: تم تسجيل طلبك في برنامج دعم البحث عن عمل. لمتابعة حالة الطلب {url}",("good","gov:hrsd"))
add("L12",L,"legit_gov","جدارة: تم ترشيحك لوظيفة {job}، يرجى الدخول لحسابك لاستكمال بياناتك خلال ٧ ايام {url}",("good","gov:jadarat"))
add("L13",L,"legit_gov","وزارة الصحة: تم حجز موعدك في مركز {city} الصحي يوم {day} الساعة {time}. لتعديل الموعد افتح تطبيق صحتي")
add("L14",L,"legit_gov","هيئة الزكاة: تم استلام اقرارك الضريبي بنجاح، رقم المرجع {ref}. للتفاصيل {url}",("good","gov:zatca"))
add("L15",L,"legit_gov","ناجز: تم تحديد موعد جلستك يوم {day} الساعة {time}. للتفاصيل {url}",("good","gov:najiz"))
add("L16",L,"legit_gov","عاجل: تم تغيير موعد المحاضرة الى {day} الساعة {time}، التفاصيل على منصة الجامعة {url}",("good","gov:uob"))
# ---- legitimate: telecom (including promos that look like prizes)
add("L17",L,"legit_telecom","{telco}: استهلكت ٨٠٪ من باقتك. للتجديد افتح التطبيق او زر {url}",("good","telco"))
add("L18",L,"legit_telecom","{telco}: تم تفعيل باقة {pkg} بنجاح وصلاحيتها ٣٠ يوم.")
add("L19",L,"legit_telecom","{telco}: اشحن {amt} ريال واحصل على ٥٠ جيجا هدية! العرض ساري لين نهاية الاسبوع {url}",("good","telco"))
add("L20",L,"legit_telecom","عزيزي العميل، فاتورتك لشهر {month} بمبلغ {amt} ريال، تاريخ الاستحقاق {day}. للسداد {url}",("good","telco"))
# ---- legitimate: delivery / e-commerce
add("L21",L,"legit_delivery","{courier}: شحنتك رقم {track} وصلت مركز التوزيع في {city}، وبيوصلك المندوب خلال يومين.")
add("L22",L,"legit_delivery","مندوب {courier} بيوصل طلبك اليوم بين ٤ و٨ مساءً، جهز جوالك للتواصل.")
add("L23",L,"legit_delivery","{merchant}: تم شحن طلبك رقم {ref}. تتبع شحنتك من {url}",("good","merchant"))
add("L24",L,"legit_promo","{merchant}: خصم {pct}٪ على جميع المنتجات بمناسبة اليوم الوطني. العرض لين نهاية الاسبوع {url}",("good","merchant"))
add("L25",L,"legit_promo","فاتك العرض؟ {merchant} يعطيك كود خصم {code} على اول طلب. {url}",("good","merchant"))
add("L26",L,"legit_promo","مبروك! تم دخولك تلقائياً في سحب {bank} الشهري على جوائز نقدية بمجرد ايداع راتبك. الشروط والأحكام على {url}",("good","bank"))
add("L27",L,"legit_promo","هنيئاً لك! تم اضافة {pts} نقطة الى حسابك في برنامج {merchant}. استخدمها في المتجر")
# ---- legitimate: job-related
add("L28",L,"legit_job","شكراً لتقديمك على وظيفة {job} في {company}. استلمنا طلبك وبنتواصل معك اذا تم اختيارك.")
add("L29",L,"legit_job","{company}: نود دعوتك لمقابلة شخصية يوم {day} الساعة {time} في فرعنا بـ{city}. الرجاء تأكيد الحضور بالرد على هذه الرسالة.")
add("L30",L,"legit_job","حياك الله، تم قبولك في {company}، بيتواصل معك قسم الموارد البشرية لتوقيع العقد في المقر. لا يوجد أي رسوم.")
# ---- legitimate: personal / dialect-heavy chat
add("L31",L,"legit_personal","السلام عليكم يا {name}، وش اخبارك؟ ابغى اسألك عن الموضوع اللي قلت لك عنه {day}")
add("L32",L,"legit_personal","وصلت؟ انا برا البيت تكفى لا تتأخر يا {name}")
add("L33",L,"legit_personal","ذكرني {day} اذا شفتني ابي اعطيك الكتاب، يعطيك العافية يا {name}")
add("L34",L,"legit_personal","اجتماع الفريق {day} الساعة {time} على الرابط {url}",("meet",))
add("L35",L,"legit_personal","يا هلا والله يا {name}، ابشر بسعدك، ارسل لي الموقع وانا اجيك الحين")
add("L36",L,"legit_personal","الله يعطيك العافية يا {name} على الهدية، مرة حلوة وذوقك عالي")
add("L37",L,"legit_personal","مبروك النجاح يا {name}! الله يوفقك دايم وتجيب {pct} بعد ان شاء الله")
add("L38",L,"legit_personal","حياك الله في عزيمتنا يوم {day} بعد العشاء، الموقع {url}",("meet",))

TEMPLATES = {}
for t in T: TEMPLATES.setdefault((t[0], t[1]), t)

# ---------------------------------------------------------------- slot filling
def ctx_for(text, url_spec):
    c = {}
    f = {n for _, n, _, _ in Formatter().parse(text) if n}
    b = random.choice(BANKS); tl = random.choice(TELCOS); m = random.choice(MERCHANTS); co = random.choice(COURIERS)
    br = random.choice(BRANDS)
    c.update(name=random.choice(NAMES), bank=b[0], telco=tl[0], merchant=m[0], courier=co[0], brand=br[0],
             company=random.choice(COMPANIES), city=random.choice(CITIES), day=random.choice(DAYS), month=random.choice(MONTHS),
             job=random.choice(JOBS), prize=random.choice(PRIZES), car=random.choice(CARS), pkg=random.choice(PKGS),
             service=random.choice(SERVICES),
             salary=random.choice([4500,5000,6000,7500,8000,9000,10000,12000]), daily=random.choice([300,500,800,1000,1500]),
             fee=random.choice([50,99,150,199,250,300]), amt=random.choice([35,89,120,250,399,850,1500,2500,5000,10000,50000,100000]),
             bal=random.randint(100,25000), card=rd(4), otp=rd(random.choice([4,6])), track=random.choice(["SA","AR","NQ","JT"])+rd(9),
             ref=rd(8), phone="05"+rd(8), pct=random.choice([10,15,20,25,30,40,50]), pts=random.choice([100,250,500,1000,2500]),
             code=rs(6,string.ascii_uppercase+string.digits), time=random.choice(["٩ صباحاً","10:30 صباحاً","١١ صباحاً","١٢ ظهراً","٤ عصراً","5:30 مساءً","٨ مساءً"]))
    # URL
    if url_spec:
        kind = url_spec[0]
        if kind == "meet": c["url"] = meet_url()
        else:
            key = url_spec[1]
            slug, dom = "service", None
            if key == "bank": slug, dom = b[1], b[2]
            elif key == "telco": slug, dom = tl[1], tl[2]
            elif key == "merchant": slug, dom = m[1], m[2]
            elif key == "courier": slug, dom = co[1], co[2]
            elif key == "brand": slug, dom = br[1], br[1]+".com"
            elif key.startswith("gov:"): slug = key[4:]; dom = GOV[slug]
            else: slug = random.choice(["jobs","careers","hire","work","job"]); dom = None
            c["url"] = bad_url(slug) if kind == "bad" else good_url(dom)
    return c

# ---------------------------------------------------------------- noise
AR_DIG = str.maketrans("0123456789","٠١٢٣٤٥٦٧٨٩")
EMO_S = ["🎁","🔥","✅","⚠️","🎉","💰","📢"]; EMO_L = ["✅","📦","🙏","😊","👍"]
def noise(text, label):
    t = text
    if random.random() < .30: t = re.sub("[أإآ]", "ا", t)
    if random.random() < .20: t = re.sub(r"ة\b", "ه", t)
    if random.random() < .15: t = t.replace("ى", "ي")
    if random.random() < .20: t = re.sub(r"\d+", lambda m: m.group().translate(AR_DIG), t)
    if random.random() < (.30 if label else .12): t += " " + random.choice(EMO_S if label else EMO_L)
    if random.random() < (.20 if label else .06): t = random.choice(["عاجل: ","تنبيه: ","هام: "]) + t
    if random.random() < .06:
        words = t.split(" "); i = random.randrange(len(words)); w = words[i]
        if len(w) > 3 and "§" not in w: words[i] = w[:2] + w[3:]
        t = " ".join(words)
    if random.random() < (.15 if label else .05): t = t.replace("،", " ,").replace(".", "..",1)
    return t

def make(tmpl):
    tid, lab, cat, text, url_spec = tmpl
    c = ctx_for(text, url_spec)
    url = c.pop("url", None)
    body = text.replace("{url}", "§U§")
    body = body.format(**{k: v for k, v in c.items()})
    body = noise(body, lab)
    if url: body = body.replace("§U§", url)
    return body, url

def build(target_scam=1200, target_legit=1800):
    rows, seen = [], set()
    for lab, target in ((S, target_scam), (L, target_legit)):
        tmpls = [t for t in TEMPLATES.values() if t[1] == lab]
        per = target // len(tmpls); rem = target - per*len(tmpls)
        for i, tm in enumerate(tmpls):
            quota = per + (1 if i < rem else 0); got = tries = 0
            while got < quota and tries < quota*30:
                tries += 1
                text, url = make(tm)
                if text in seen: continue
                seen.add(text); got += 1
                rows.append(dict(text=text, label=lab, category=tm[2], template_id=tm[0], has_url=int(bool(url))))
    random.shuffle(rows)
    for i, r in enumerate(rows, 1): r["id"] = i
    return rows

if __name__ == "__main__":
    rows = build()
    with open("saudi_smishing_dataset.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=["id","text","label","category","template_id","has_url"])
        w.writeheader(); w.writerows(rows)
    from collections import Counter
    print(len(rows), Counter(r["label"] for r in rows)); print(Counter(r["category"] for r in rows))
