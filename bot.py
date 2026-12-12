"""Tanishuv: anonim tanishuv kanali uchun bot.

- Foydalanuvchi botda anketa to'ldiradi (jins, yosh, shahar, nima izlayapti, qiziqishlar).
- Anketa kanalga DARHOL chiqadi: ism, familiya va akkaunt ko'rsatilmaydi.
- "Yozish" tugmasi botga olib boradi: ikkala tomon ham anonim yozishadi (matn, rasm, video).
- Bloklash va shikoyat tugmalari bor. Joylashuv ixtiyoriy va faqat taxminan (~2 km katak).
- Butun holat (state.json) bot tokenidan olingan kalit bilan SHIFRLANGAN holda saqlanadi.
"""
import os, re, json, time, html, base64, hashlib, math, requests
from cryptography.fernet import Fernet

TOKEN = os.environ["TELEGRAM_BOT_TOKEN"]
CHANNEL = os.environ.get("CHANNEL_ID") or "@tanishuv_chennel"
CHANNEL_LINK = "https://t.me/" + CHANNEL.lstrip("@") if CHANNEL.startswith("@") else ""
RUN_SECONDS = int(os.environ.get("RUN_SECONDS") or 55 * 60)
STATE = os.environ.get("STATE_FILE") or "state.json"
TG = f"https://api.telegram.org/bot{TOKEN}/"
FERNET = Fernet(base64.urlsafe_b64encode(hashlib.sha256(("tanishuv:" + TOKEN).encode()).digest()))
CELL = float(os.environ.get("CELL_DEG") or 0.018)          # ~3.3 km: aniq joy hech qachon saqlanmaydi
HOURLY_LIMIT = 40    # bir soatda ko'pi bilan shuncha xabar

T = {
    "uz": {
        "lang_prompt": "Tilni tanlang / Выберите язык",
        "welcome": "Assalomu alaykum! 👋\nBu yerda anonim tanishishingiz mumkin. Ismingiz va akkauntingiz hech kimga ko'rsatilmaydi.\n\n📢 Yangi anketalarni ko'rish uchun kanalga obuna bo'ling:\nhttps://t.me/tanishuv_chennel",
        "btn_new": "📝 Anketa berish", "btn_my": "📋 Mening anketam", "btn_lang": "🌐 Til / Язык", "btn_cancel": "❌ Bekor qilish",
        "ask_gender": "Jinsingiz?", "g_m": "👨 Erkak", "g_f": "👩 Ayol",
        "ask_age": "Yoshingiz? (faqat 18 va undan katta, raqam bilan)",
        "bad_age": "Yoshni raqam bilan yozing (18 dan 99 gacha).",
        "ask_city": "Qaysi shahar yoki tumandansiz? Tugmani bosing yoki yozing.",
        "ask_looking": "Nima izlayapsiz?",
        "l_serious": "💍 Jiddiy munosabat", "l_family": "👨‍👩‍👧 Oila qurish", "l_chat": "💬 Muloqot", "l_friends": "🤝 Do'stlik",
        "ask_interests": "Qiziqishlaringiz? (masalan: futbol, sayohat). O'tkazib yuborish uchun «-» yozing.",
        "ask_about": "O'zingiz haqingizda 1-2 gap yozing.\n⚠️ Ism, familiya, telefon, havola va @akkaunt yozmang!",
        "bad_text": "Ism, telefon, havola yoki @akkaunt yozish mumkin emas. Iltimos, ularsiz yozing.",
        "ask_loc": "📍 Yaqin odamlarni ko'rsatish uchun joylashuvingizni yuborishingiz mumkin.\nAniq joyingiz hech kimga ko'rsatilmaydi, faqat taxminan (1 km atrofida). Ixtiyoriy.",
        "btn_loc": "📍 Joylashuvni yuborish", "btn_skip": "⏭ O'tkazib yuborish",
        "pending": "⏳ Anketangiz tekshiruvga yuborildi. Tasdiqlangach kanalga chiqadi va sizga xabar beramiz.",
        "approved": "✅ Anketangiz tasdiqlandi va kanalga chiqdi! Kimdir yozsa, xabar shu bot orqali keladi.",
        "rejected": "❌ Afsuski, anketangiz tasdiqlanmadi. Qoidalarga mos ravishda qayta to'ldirib yuboring.",
        "published": "✅ Anketangiz kanalga chiqdi!\nKimdir yozsa, xabar shu bot orqali keladi. Ismingiz hech kimga ko'rinmaydi.",
        "my_none": "Sizda hali anketa yo'q.", "btn_del": "🗑 O'chirish", "btn_redo": "✏️ Qayta to'ldirish", "deleted": "🗑 Anketa o'chirildi.",
        "write_hint": "✍️ Xabaringizni yozing (matn, rasm yoki video). Ism va telefon raqamingizni yozmang.\nSiz ham, u ham anonim qolasiz.",
        "not_found": "Bu anketa topilmadi yoki o'chirilgan.", "own_ad": "Bu sizning anketangiz 🙂", "closed": "Bu suhbatga yozib bo'lmaydi.",
        "sent_fail": "Xabar yetkazilmadi.", "limit": "Juda ko'p xabar. Birozdan keyin urinib ko'ring.",
        "hdr_owner": "💬 <b>Yangi xabar</b> sizning anketangizga\n{prox}{who}",
        "hdr_reply": "💬 <b>Javob</b> — anketa: {lab}\n{prox}",
        "who": "👤 Yozuvchi anketasi: {lab}\n",
        "b_reply": "↩️ Javob", "b_block": "🚫 Bloklash", "b_report": "⚠️ Shikoyat",
        "blocked_ok": "🚫 Bloklandi. U sizga boshqa yoza olmaydi.", "reported_ok": "⚠️ Shikoyat yuborildi, rahmat. Suhbat bloklandi.",
        "reply_ready": "✍️ Javobingizni yozing.", "menu": "Asosiy menyu 👇",
        "prox_near": "📍 Yaqin (1 km atrofida)\n", "prox_city": "📍 Bir shaharda\n", "prox_far": "📍 Uzoqda\n",
        "unsupported": "Faqat matn, rasm, video va ovozli xabar yuborish mumkin.",
        "post_btn": "💬 Yozish / Написать", "yo": "yosh",
        "m": "Erkak", "f": "Ayol",
    },
    "ru": {
        "lang_prompt": "Tilni tanlang / Выберите язык",
        "welcome": "Здравствуйте! 👋\nЗдесь можно знакомиться анонимно. Ваше имя и аккаунт никому не показываются.\n\n📢 Подпишитесь на канал, чтобы видеть новые анкеты:\nhttps://t.me/tanishuv_chennel",
        "btn_new": "📝 Подать анкету", "btn_my": "📋 Моя анкета", "btn_lang": "🌐 Til / Язык", "btn_cancel": "❌ Отмена",
        "ask_gender": "Ваш пол?", "g_m": "👨 Мужчина", "g_f": "👩 Женщина",
        "ask_age": "Ваш возраст? (только 18+, цифрами)",
        "bad_age": "Напишите возраст цифрами (от 18 до 99).",
        "ask_city": "Из какого вы города или района? Нажмите кнопку или напишите.",
        "ask_looking": "Что ищете?",
        "l_serious": "💍 Серьёзные отношения", "l_family": "👨‍👩‍👧 Создать семью", "l_chat": "💬 Общение", "l_friends": "🤝 Дружба",
        "ask_interests": "Ваши интересы? (например: футбол, путешествия). Чтобы пропустить, напишите «-».",
        "ask_about": "Напишите 1-2 предложения о себе.\n⚠️ Не пишите имя, фамилию, телефон, ссылки и @аккаунт!",
        "bad_text": "Нельзя писать имя, телефон, ссылку или @аккаунт. Напишите без них, пожалуйста.",
        "ask_loc": "📍 Чтобы показывать, кто рядом, можно отправить геолокацию.\nТочное место никому не показывается, только примерно (в районе 1 км). Необязательно.",
        "btn_loc": "📍 Отправить геолокацию", "btn_skip": "⏭ Пропустить",
        "pending": "⏳ Анкета отправлена на проверку. После одобрения она появится в канале, мы сообщим.",
        "approved": "✅ Ваша анкета одобрена и появилась в канале! Если кто-то напишет, сообщение придёт сюда.",
        "rejected": "❌ К сожалению, анкета не прошла проверку. Заполните её заново с соблюдением правил.",
        "published": "✅ Ваша анкета появилась в канале!\nЕсли кто-то напишет, сообщение придёт сюда, в бот. Ваше имя никто не увидит.",
        "my_none": "У вас пока нет анкеты.", "btn_del": "🗑 Удалить", "btn_redo": "✏️ Заполнить заново", "deleted": "🗑 Анкета удалена.",
        "write_hint": "✍️ Напишите сообщение (текст, фото или видео). Не пишите имя и телефон.\nВы оба остаётесь анонимными.",
        "not_found": "Эта анкета не найдена или удалена.", "own_ad": "Это ваша анкета 🙂", "closed": "В этот чат писать нельзя.",
        "sent_fail": "Сообщение не доставлено.", "limit": "Слишком много сообщений. Попробуйте позже.",
        "hdr_owner": "💬 <b>Новое сообщение</b> к вашей анкете\n{prox}{who}",
        "hdr_reply": "💬 <b>Ответ</b> — анкета: {lab}\n{prox}",
        "who": "👤 Анкета написавшего: {lab}\n",
        "b_reply": "↩️ Ответить", "b_block": "🚫 Заблокировать", "b_report": "⚠️ Пожаловаться",
        "blocked_ok": "🚫 Заблокирован. Он больше не сможет вам писать.", "reported_ok": "⚠️ Жалоба отправлена, спасибо. Чат заблокирован.",
        "reply_ready": "✍️ Напишите ответ.", "menu": "Главное меню 👇",
        "prox_near": "📍 Рядом (в пределах 1 км)\n", "prox_city": "📍 В одном городе\n", "prox_far": "📍 Далеко\n",
        "unsupported": "Можно отправлять только текст, фото, видео и голосовые.",
        "post_btn": "💬 Yozish / Написать", "yo": "лет",
        "m": "Мужчина", "f": "Женщина",
    },
}
LOOK = {"serious": ("l_serious", "Jiddiy munosabat / Серьёзные отношения"), "family": ("l_family", "Oila qurish / Создать семью"),
        "chat": ("l_chat", "Muloqot / Общение"), "friends": ("l_friends", "Do'stlik / Дружба")}
CITIES = ["Toshkent", "Samarqand", "Buxoro", "Andijon", "Farg'ona", "Namangan", "Qarshi", "Nukus", "Xorazm", "Navoiy"]
PRIVATE = re.compile(r"(@\w|t\.me|https?://|www\.|\.com|\.uz|\d[\d\s\-()+]{6,}\d)", re.I)


# ---------------------------------------------------------------- Telegram API
def api(method, **params):
    for _ in range(3):
        try:
            r = requests.post(TG + method, json=params, timeout=60)
            d = r.json()
        except Exception as ex:
            print("tarmoq xato", method, ex)
            time.sleep(2)
            continue
        if d.get("ok"):
            return d["result"]
        if d.get("error_code") == 429:
            time.sleep(int(d.get("parameters", {}).get("retry_after", 3)) + 1)
            continue
        if d.get("error_code") == 409:
            time.sleep(5)
            continue
        print("API xato", method, d.get("description"))
        return None
    return None


# ---------------------------------------------------------------- holat (shifrlangan)
def new_state():
    return {"offset": 0, "next_ad": 1, "admin": None, "users": {}, "ads": {}, "convs": {}, "blocks": {}, "banned": [], "reports": []}


def load():
    try:
        raw = json.load(open(STATE, encoding="utf-8"))
        data = json.loads(FERNET.decrypt(raw["enc"].encode()).decode())
    except Exception:
        data = {}
    base = new_state()
    base.update(data)
    return base


def save():
    enc = FERNET.encrypt(json.dumps(S, ensure_ascii=False).encode()).decode()
    tmp = STATE + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump({"enc": enc}, f)
    os.replace(tmp, STATE)


S = load()


def user(uid):
    return S["users"].setdefault(str(uid), {"lang": None, "step": None, "draft": {}, "conv": None, "ad": None, "msgs": [], "pending": None})


def tr(uid, key, **kw):
    s = T[user(uid).get("lang") or "uz"][key]
    return s.format(**kw) if kw else s


def e(x):
    return html.escape(str(x), quote=False)


def is_admin(uid):
    return S.get("admin") and str(uid) == str(S["admin"])


def ensure_admin():
    env = os.environ.get("ADMIN_CHAT_ID")
    if env:
        S["admin"] = str(env)
        return
    for a in api("getChatAdministrators", chat_id=CHANNEL) or []:
        if a.get("status") == "creator":
            S["admin"] = str(a["user"]["id"])
            return


def say(uid, key, kb=None, **kw):
    p = {"chat_id": int(uid), "text": tr(uid, key, **kw), "parse_mode": "HTML", "disable_web_page_preview": True}
    if kb is not None:
        p["reply_markup"] = kb
    return api("sendMessage", **p)


# ---------------------------------------------------------------- klaviaturalar
def menu_kb(uid):
    return {"keyboard": [[{"text": tr(uid, "btn_new")}], [{"text": tr(uid, "btn_my")}, {"text": tr(uid, "btn_lang")}]], "resize_keyboard": True}


def rows(items, n=2):
    return [[{"text": x} for x in items[i:i + n]] for i in range(0, len(items), n)]


def kb_with_cancel(uid, items=None, n=2, extra=None):
    r = rows(items, n) if items else []
    if extra:
        r += extra
    r.append([{"text": tr(uid, "btn_cancel")}])
    return {"keyboard": r, "resize_keyboard": True}


def all_texts(key):
    return {T["uz"][key], T["ru"][key]}


# ---------------------------------------------------------------- yordamchilar
def gender_word(ad, lang):
    return T[lang]["m" if ad["gender"] == "m" else "f"]


def label(ad, lang):
    return f"{gender_word(ad, lang)}, {ad['age']} · {ad['city']}"


ACC_M = min(1500, int(CELL * 111000 / 2))   # circle radius on the map (m)


def dist_km(a, b):
    la1, lo1, la2, lo2 = map(math.radians, (a[0], a[1], b[0], b[1]))
    x = math.sin((la2 - la1) / 2) ** 2 + math.cos(la1) * math.cos(la2) * math.sin((lo2 - lo1) / 2) ** 2
    return 6371 * 2 * math.asin(math.sqrt(x))


def coarse(lat, lng):
    return [round((math.floor(lat / CELL) + 0.5) * CELL, 5), round((math.floor(lng / CELL) + 0.5) * CELL, 5)]


def prox_text(uid, c1, c2):
    if not c1 or not c2:
        return ""
    km = dist_km(c1, c2)
    return tr(uid, "prox_near") if km <= 2.5 else tr(uid, "prox_city") if km <= 30 else tr(uid, "prox_far")


def post_text(ad):
    look = LOOK[ad["looking"]][1]
    g = "Erkak / Мужчина" if ad["gender"] == "m" else "Ayol / Женщина"
    lines = [f"{'👨' if ad['gender'] == 'm' else '👩'} <b>{g}, {ad['age']}</b>", f"📍 {e(ad['city'])}" + (" · 📡 ≈1 km" if ad.get("coarse") else ""), f"🔎 {look}"]
    if ad.get("interests"):
        lines.append(f"🎯 {e(ad['interests'])}")
    if ad.get("about"):
        lines.append(f"💬 {e(ad['about'])}")
    lines.append(f"\n👉 <a href=\"{CHANNEL_LINK}\">TANISHUV</a> 👈" if CHANNEL_LINK else "")
    return "\n".join(l for l in lines if l is not None)


def bot_name():
    return (api("getMe") or {}).get("username") or "Tanishuv_chennel_bot"


def delete_ad(uid):
    u = user(uid)
    aid = u.get("ad")
    if aid and str(aid) in S["ads"]:
        ad = S["ads"].pop(str(aid))
        if ad.get("post"):
            api("deleteMessage", chat_id=CHANNEL, message_id=ad["post"])
    u["ad"] = None


# ---------------------------------------------------------------- anketa shakli
def start_form(uid):
    u = user(uid)
    u["conv"] = None
    u["step"] = "gender"
    u["draft"] = {}
    say(uid, "ask_gender", kb=kb_with_cancel(uid, [tr(uid, "g_m"), tr(uid, "g_f")]))


def go_menu(uid, text_key="menu"):
    u = user(uid)
    u["step"], u["draft"], u["conv"] = None, {}, None
    say(uid, text_key, kb=menu_kb(uid))


def post_ad(aid):
    """Publish ad `aid` to the channel. Returns True on success."""
    ad = S["ads"].get(str(aid))
    if not ad:
        return False
    rows = [[{"text": T["uz"]["post_btn"], "url": f"https://t.me/{bot_name()}?start=w{aid}"}]]
    if ad.get("coarse"):
        rows.append([{"text": "🗺 Xaritada / На карте", "url": f"https://t.me/{bot_name()}?start=m{aid}"}])
    r = api("sendMessage", chat_id=CHANNEL, text=post_text(ad), parse_mode="HTML", disable_web_page_preview=True,
            reply_markup={"inline_keyboard": rows})
    if r:
        ad["post"] = r["message_id"]
        ad["status"] = "live"
        return True
    if S.get("admin"):
        api("sendMessage", chat_id=int(S["admin"]), text="⚠️ Kanalga post chiqmadi / Пост не вышел в канал. Botni kanalga administrator qiling (post yozish huquqi bilan).")
    return False


def publish(uid):
    u = user(uid)
    d = u["draft"]
    delete_ad(uid)
    aid = S["next_ad"]
    S["next_ad"] += 1
    ad = {"uid": str(uid), "gender": d["gender"], "age": d["age"], "city": d["city"], "looking": d["looking"],
          "interests": d.get("interests", ""), "about": d.get("about", ""), "coarse": d.get("coarse"), "post": None, "ts": int(time.time())}
    S["ads"][str(aid)] = ad
    u["ad"] = aid
    u["step"], u["draft"] = None, {}
    if S.get("admin") and not is_admin(uid):
        # moderation: the admin approves every ad before it goes to the channel
        ad["status"] = "pending"
        say(uid, "pending", kb=menu_kb(uid))
        api("sendMessage", chat_id=int(S["admin"]), text=f"🆕 Yangi anketa / Новая анкета #{aid}\n\n" + re.sub(r"<[^>]+>", "", post_text(ad)),
            reply_markup={"inline_keyboard": [[{"text": "✅ Tasdiqlash / Одобрить", "callback_data": f"ok:{aid}"},
                                                {"text": "❌ Rad etish / Отклонить", "callback_data": f"no:{aid}"}]]})
        return
    post_ad(aid)
    say(uid, "published", kb=menu_kb(uid))


def on_step(uid, m):
    u = user(uid)
    step = u["step"]
    text = (m.get("text") or "").strip()
    d = u["draft"]
    if text == tr(uid, "btn_cancel"):
        return go_menu(uid)
    if step == "gender":
        if text == tr(uid, "g_m"):
            d["gender"] = "m"
        elif text == tr(uid, "g_f"):
            d["gender"] = "f"
        else:
            return say(uid, "ask_gender")
        u["step"] = "age"
        say(uid, "ask_age", kb=kb_with_cancel(uid))
    elif step == "age":
        if not text.isdigit() or not 18 <= int(text) <= 99:
            return say(uid, "bad_age")
        d["age"] = int(text)
        u["step"] = "city"
        say(uid, "ask_city", kb=kb_with_cancel(uid, CITIES, 3))
    elif step == "city":
        if not text or len(text) > 40 or PRIVATE.search(text):
            return say(uid, "ask_city")
        d["city"] = text
        u["step"] = "looking"
        say(uid, "ask_looking", kb=kb_with_cancel(uid, [tr(uid, LOOK[k][0]) for k in LOOK]))
    elif step == "looking":
        key = next((k for k in LOOK if text == tr(uid, LOOK[k][0])), None)
        if not key:
            return say(uid, "ask_looking")
        d["looking"] = key
        u["step"] = "interests"
        say(uid, "ask_interests", kb=kb_with_cancel(uid))
    elif step == "interests":
        if PRIVATE.search(text):
            return say(uid, "bad_text")
        d["interests"] = "" if text in ("-", "") else text[:120]
        u["step"] = "about"
        say(uid, "ask_about", kb=kb_with_cancel(uid))
    elif step == "about":
        if not text or PRIVATE.search(text):
            return say(uid, "bad_text")
        d["about"] = text[:300]
        u["step"] = "loc"
        say(uid, "ask_loc", kb=kb_with_cancel(uid, extra=[[{"text": tr(uid, "btn_loc"), "request_location": True}], [{"text": tr(uid, "btn_skip")}]]))
    elif step == "loc":
        if m.get("location"):
            d["coarse"] = coarse(m["location"]["latitude"], m["location"]["longitude"])
        publish(uid)


# ---------------------------------------------------------------- suhbat (anonim)
def start_chat(uid, aid):
    ad = S["ads"].get(str(aid))
    u = user(uid)
    if not ad or ad.get("status") == "pending":
        return say(uid, "not_found", kb=menu_kb(uid))
    if ad["uid"] == str(uid):
        return say(uid, "own_ad", kb=menu_kb(uid))
    if str(uid) in S["blocks"].get(ad["uid"], []) or ad["uid"] in S["blocks"].get(str(uid), []):
        return say(uid, "closed", kb=menu_kb(uid))
    cid = f"{aid}-{uid}"
    S["convs"].setdefault(cid, {"ad": str(aid), "a": str(uid), "b": ad["uid"]})
    u["conv"], u["step"] = cid, None
    say(uid, "write_hint", kb={"keyboard": [[{"text": tr(uid, "btn_cancel")}]], "resize_keyboard": True})


def relay(uid, m):
    u = user(uid)
    cid = u["conv"]
    conv = S["convs"].get(cid)
    if not conv:
        u["conv"] = None
        return go_menu(uid)
    peer = conv["b"] if conv["a"] == str(uid) else conv["a"]
    if str(uid) in S["blocks"].get(peer, []) or peer in S["blocks"].get(str(uid), []) or peer in S["banned"]:
        return say(uid, "closed")
    if not any(k in m for k in ("text", "photo", "video", "voice", "video_note", "animation")):
        return say(uid, "unsupported")
    now = time.time()
    u["msgs"] = [t for t in u["msgs"] if now - t < 3600]
    if len(u["msgs"]) >= HOURLY_LIMIT:
        return say(uid, "limit")
    u["msgs"].append(now)
    pu = user(peer)
    ad = S["ads"].get(conv["ad"])
    my_ad = S["ads"].get(str(u.get("ad"))) if u.get("ad") else None
    lang = pu.get("lang") or "uz"
    # sarlavha: suhbat almashganda
    if pu.get("conv") != cid or not conv.get("hdr_" + peer):
        conv["hdr_" + peer] = True
        prox = prox_text(peer, ad.get("coarse") if ad else None, my_ad.get("coarse") if my_ad else None)
        if conv["b"] == peer:   # peer = anketa egasi
            who = T[lang]["who"].format(lab=label(my_ad, lang)) if my_ad else ""
            api("sendMessage", chat_id=int(peer), parse_mode="HTML", text=T[lang]["hdr_owner"].format(prox=prox, who=who))
        else:
            api("sendMessage", chat_id=int(peer), parse_mode="HTML",
                text=T[lang]["hdr_reply"].format(lab=label(ad, lang) if ad else "—", prox=prox))
    kb = {"inline_keyboard": [[{"text": T[lang]["b_reply"], "callback_data": f"r:{cid}"}],
                              [{"text": T[lang]["b_block"], "callback_data": f"b:{cid}"}, {"text": T[lang]["b_report"], "callback_data": f"x:{cid}"}]]}
    r = api("copyMessage", chat_id=int(peer), from_chat_id=int(uid), message_id=m["message_id"], reply_markup=kb)
    if r is None:
        return say(uid, "sent_fail")
    pu["conv"] = cid    # keyingi javob shu suhbatga ketadi


def other(conv, uid):
    return conv["b"] if conv["a"] == str(uid) else conv["a"]


WELCOME_IMG = os.path.join(os.path.dirname(os.path.abspath(__file__)), "welcome.jpg")


def send_welcome(uid):
    ru = (user(uid).get("lang") == "ru")
    if ru:
        cap = ("💞 <b>TANISHUV — анонимные знакомства</b>\n\n"
               "🔒 Имя и аккаунт никому не показываются\n"
               "📝 Подайте анкету — она появится в канале\n"
               "💬 Общение анонимно через бота: фото, видео, блокировка\n"
               "📍 Геолокация по желанию, только примерно (до 1 км)\n\n"
               "👇 Нажмите кнопку, чтобы начать")
        btns = [[{"text": "📝 Подать анкету", "url": f"https://t.me/{bot_name()}?start=new"}],
                [{"text": "📢 Наш канал", "url": CHANNEL_LINK}]]
        menu_txt = "👇 Меню"
    else:
        cap = ("💞 <b>TANISHUV — anonim tanishuv</b>\n\n"
               "🔒 Ism va akkaunt hech kimga ko'rsatilmaydi\n"
               "📝 Anketa bering — u kanalda chiqadi\n"
               "💬 Bot orqali anonim yozishma: foto, video, bloklash\n"
               "📍 Joylashuv ixtiyoriy, faqat taxminan (1 km gacha)\n\n"
               "👇 Boshlash uchun tugmani bosing")
        btns = [[{"text": "📝 Anketa berish", "url": f"https://t.me/{bot_name()}?start=new"}],
                [{"text": "📢 Kanalimiz", "url": CHANNEL_LINK}]]
        menu_txt = "👇 Menyu"
    link = CHANNEL_LINK or "https://t.me/tanishuv_chennel"
    btns[1][0]["url"] = link
    markup = {"inline_keyboard": btns}
    h = hashlib.md5(open(WELCOME_IMG, "rb").read()).hexdigest() if os.path.exists(WELCOME_IMG) else ""
    if S.get("welcome_h") != h:
        S["welcome_id"], S["welcome_h"] = None, h
    fid = S.get("welcome_id")
    sent = None
    try:
        if fid:
            sent = api("sendPhoto", chat_id=int(uid), photo=fid, caption=cap, parse_mode="HTML", reply_markup=markup)
        if not sent and os.path.exists(WELCOME_IMG):
            with open(WELCOME_IMG, "rb") as f:
                d = requests.post(TG + "sendPhoto", data={"chat_id": str(uid), "caption": cap, "parse_mode": "HTML",
                                  "reply_markup": json.dumps(markup)}, files={"photo": f}, timeout=90).json()
            if d.get("ok"):
                sent = d["result"]
                S["welcome_id"] = sent["photo"][-1]["file_id"]
    except Exception as ex:
        print("welcome rasm xato", ex)
    if not sent:
        api("sendMessage", chat_id=int(uid), text=cap, parse_mode="HTML", reply_markup=markup)
    api("sendMessage", chat_id=int(uid), text=menu_txt, reply_markup=menu_kb(uid))


def send_map(uid, aid):
    """Send the ad card + approximate area + distance to uid. Returns False if the bot cannot message uid."""
    ad = S["ads"].get(str(aid))
    u = user(uid)
    ru = u.get("lang") == "ru"
    if not ad or not ad.get("coarse") or ad.get("status") == "pending":
        return None
    mine = S["ads"].get(str(u.get("ad"))) if u.get("ad") is not None else None
    my = (mine or {}).get("coarse")
    card = api("sendMessage", chat_id=uid, text=("🗺 <b>Где эта анкета</b>\n\n" if ru else "🗺 <b>Bu anketa qayerda</b>\n\n") + post_text(ad),
               parse_mode="HTML", disable_web_page_preview=True,
               reply_markup={"inline_keyboard": [[{"text": T["ru" if ru else "uz"]["post_btn"], "callback_data": f"wr:{aid}"}]]})
    if not card:
        return False
    lat, lng = ad["coarse"]
    api("sendLocation", chat_id=uid, latitude=lat, longitude=lng, horizontal_accuracy=ACC_M, reply_to_message_id=card["message_id"])
    if ad["uid"] == str(uid):
        d = "Это ваша анкета." if ru else "Bu sizning anketangiz."
    elif my:
        km = dist_km(my, ad["coarse"])
        if km <= 2.5:
            d = "📍 Рядом с вами (до 1 км)" if ru else "📍 Sizga yaqin (1 km ichida)"
        else:
            step = 5 if km < 100 else 10
            n = int(round(km / step) * step)
            d = f"📍 Примерно {n} км от вас" if ru else f"📍 Sizdan taxminan {n} km"
    else:
        d = "Чтобы увидеть расстояние до вас, подайте анкету с геолокацией." if ru else "Sizdan masofani ko'rish uchun anketani joylashuv bilan yuboring."
    R = f"{round(ACC_M / 1000, 1):g}"
    note = (f"⭕ Это примерная зона (~{R} км вокруг точки). Точное место неизвестно никому.\n" if ru else
            f"⭕ Bu taxminiy hudud (nuqta atrofida ~{R} km). Aniq joy hech kimga ma'lum emas.\n")
    api("sendMessage", chat_id=uid, text=note + d)
    return True


def show_map(cq, aid):
    uid = cq["from"]["id"]
    if str(uid) in S["banned"]:
        return api("answerCallbackQuery", callback_query_id=cq["id"], text="—")
    r = send_map(uid, aid)
    if r is False:
        return api("answerCallbackQuery", callback_query_id=cq["id"], show_alert=True,
                   text="Avval botni oching va /start bosing. / Сначала откройте бота и нажмите /start.")
    api("answerCallbackQuery", callback_query_id=cq["id"], text="🗺 ✔" if r else "—")


def on_callback(cq):
    uid = cq["from"]["id"]
    data = cq.get("data", "")
    if data.startswith("map:"):
        return show_map(cq, data[4:])
    api("answerCallbackQuery", callback_query_id=cq["id"])
    u = user(uid)
    if data.startswith("lang:"):
        u["lang"] = data[5:]
        pend, u["pending"] = u.get("pending"), None
        if pend == "new":
            return start_form(uid)
        send_welcome(uid)
        if pend and str(pend).startswith("m"):
            send_map(uid, str(pend)[1:])
        elif pend:
            start_chat(uid, pend)
        return
    if data[:3] in ("ok:", "no:") and is_admin(uid):
        aid = data[3:]
        ad = S["ads"].get(aid)
        mid = cq.get("message", {}).get("message_id")
        if not ad or ad.get("status") != "pending":
            return api("sendMessage", chat_id=uid, text=f"#{aid}: allaqachon ko'rib chiqilgan / уже обработана.")
        if data[:3] == "ok:":
            if post_ad(aid):
                api("sendMessage", chat_id=int(ad["uid"]), text=tr(ad["uid"], "approved"))
                suffix = "✅ Tasdiqlandi / Одобрено"
            else:
                return
        else:
            delete_ad(ad["uid"])
            api("sendMessage", chat_id=int(ad["uid"]), text=tr(ad["uid"], "rejected"), reply_markup=menu_kb(ad["uid"]))
            suffix = "❌ Rad etildi / Отклонено"
        if mid:
            api("editMessageReplyMarkup", chat_id=uid, message_id=mid, reply_markup={"inline_keyboard": [[{"text": suffix, "callback_data": "noop"}]]})
        return
    if data == "noop":
        return
    if data.startswith("wr:"):
        return start_chat(uid, data[3:])
    if data == "del":
        delete_ad(uid)
        return say(uid, "deleted", kb=menu_kb(uid))
    if data == "redo":
        return start_form(uid)
    if data.startswith("ban:") and is_admin(uid):
        bid = data[4:]
        if bid not in S["banned"]:
            S["banned"].append(bid)
        delete_ad(bid)
        return api("sendMessage", chat_id=uid, text=f"🚫 {bid} banned, ad deleted.")
    kind, _, cid = data.partition(":")
    conv = S["convs"].get(cid)
    if not conv or str(uid) not in (conv["a"], conv["b"]):
        return
    peer = other(conv, uid)
    if kind == "r":
        u["conv"], u["step"] = cid, None
        say(uid, "reply_ready")
    elif kind == "b":
        S["blocks"].setdefault(str(uid), [])
        if peer not in S["blocks"][str(uid)]:
            S["blocks"][str(uid)].append(peer)
        u["conv"] = None if u.get("conv") == cid else u.get("conv")
        say(uid, "blocked_ok")
    elif kind == "x":
        S["blocks"].setdefault(str(uid), [])
        if peer not in S["blocks"][str(uid)]:
            S["blocks"][str(uid)].append(peer)
        S["reports"].append({"cid": cid, "by": str(uid), "against": peer, "ts": int(time.time())})
        if S.get("admin"):
            ad = S["ads"].get(conv["ad"])
            api("sendMessage", chat_id=int(S["admin"]), text=f"⚠️ Shikoyat / Жалоба\nSuhbat: {cid}\nKimdan: {uid}\nKimga: {peer}\nAnketa: {label(ad, 'uz') if ad else '—'}",
                reply_markup={"inline_keyboard": [[{"text": f"🚫 Ban {peer}", "callback_data": f"ban:{peer}"}]]})
        say(uid, "reported_ok")


# ---------------------------------------------------------------- xabarlar
def show_my(uid):
    u = user(uid)
    ad = S["ads"].get(str(u.get("ad"))) if u.get("ad") else None
    if not ad:
        return say(uid, "my_none", kb=menu_kb(uid))
    lang = u.get("lang") or "uz"
    txt = f"{label(ad, lang)}\n🔎 {LOOK[ad['looking']][1]}\n🎯 {ad.get('interests', '')}\n💬 {ad.get('about', '')}"
    api("sendMessage", chat_id=uid, text=txt, reply_markup={"inline_keyboard": [[{"text": tr(uid, "btn_redo"), "callback_data": "redo"}, {"text": tr(uid, "btn_del"), "callback_data": "del"}]]})


def lang_prompt(uid):
    api("sendMessage", chat_id=uid, text=T["uz"]["lang_prompt"],
        reply_markup={"inline_keyboard": [[{"text": "🇺🇿 O'zbekcha", "callback_data": "lang:uz"}, {"text": "🇷🇺 Русский", "callback_data": "lang:ru"}]]})


def post_welcome(uid):
    me = bot_name()
    cap = ("💞 <b>TANISHUV — anonim tanishuv kanali</b>\n"
           "🔒 Ism va akkaunt ko'rsatilmaydi\n"
           "📝 Anketa bering — u shu kanalda chiqadi\n"
           "💬 Yozishmalar bot orqali, to'liq anonim\n\n"
           "💞 <b>TANISHUV — канал анонимных знакомств</b>\n"
           "🔒 Имя и аккаунт не показываются\n"
           "📝 Подайте анкету — она появится в этом канале\n"
           "💬 Общение анонимно через бота\n\n"
           "👇 Anketa berish / Подать анкету")
    markup = {"inline_keyboard": [[{"text": "📝 Anketa berish / Подать анкету", "url": f"https://t.me/{me}?start=new"}],
                                  [{"text": "📢 Obuna bo'lish / Подписаться", "url": CHANNEL_LINK or "https://t.me/tanishuv_chennel"}]]}
    r = None
    if os.path.exists(WELCOME_IMG):
        try:
            with open(WELCOME_IMG, "rb") as f:
                d = requests.post(TG + "sendPhoto", data={"chat_id": CHANNEL, "caption": cap, "parse_mode": "HTML",
                                  "reply_markup": json.dumps(markup)}, files={"photo": f}, timeout=90).json()
            r = d.get("result") if d.get("ok") else None
        except Exception as ex:
            print("kanal rasm xato", ex)
    if not r:
        r = api("sendMessage", chat_id=CHANNEL, text=cap, parse_mode="HTML", reply_markup=markup)
    if r:
        old = S.get("welcome_post")
        if old:
            api("deleteMessage", chat_id=CHANNEL, message_id=old)
        S["welcome_post"] = r["message_id"]
        api("pinChatMessage", chat_id=CHANNEL, message_id=r["message_id"], disable_notification=True)
        api("sendMessage", chat_id=int(uid), text="✅ Welcome post pinned in the channel.")
    else:
        api("sendMessage", chat_id=int(uid), text="⚠️ Could not post to the channel (check bot admin rights).")


def on_message(m):
    if m.get("chat", {}).get("type") != "private" or not m.get("from"):
        return
    uid = m["from"]["id"]
    if str(uid) in S["banned"]:
        return
    u = user(uid)
    text = (m.get("text") or "").strip()
    if text.startswith("/start"):
        payload = text[6:].strip()
        u["step"], u["conv"] = None, None
        aid = payload[1:] if payload[:1] in ("w", "m") and payload[1:].isdigit() else None
        want_map = payload.startswith("m")
        if payload == "new":
            if not u.get("lang"):
                u["pending"] = "new"
                return lang_prompt(uid)
            return start_form(uid)
        if not u.get("lang"):
            u["pending"] = ("m" if want_map else "") + aid if aid else None
            return lang_prompt(uid)
        if want_map and aid:
            return send_map(uid, aid)
        send_welcome(uid)
        return start_chat(uid, aid) if aid else None
    if is_admin(uid):
        if text == "/welcome":
            return post_welcome(uid)
        if text == "/stats":
            return api("sendMessage", chat_id=uid, text=f"users {len(S['users'])}, ads {len(S['ads'])}, chats {len(S['convs'])}, reports {len(S['reports'])}, banned {len(S['banned'])}")
        if text.startswith("/ban "):
            bid = text[5:].strip()
            S["banned"].append(bid)
            delete_ad(bid)
            return api("sendMessage", chat_id=uid, text="banned " + bid)
        if text.startswith("/unban "):
            bid = text[7:].strip()
            S["banned"] = [x for x in S["banned"] if x != bid]
            return api("sendMessage", chat_id=uid, text="unbanned " + bid)
    if not u.get("lang"):
        return lang_prompt(uid)
    if text in all_texts("btn_lang"):
        return lang_prompt(uid)
    if text in all_texts("btn_new"):
        return start_form(uid)
    if text in all_texts("btn_my"):
        u["conv"] = None
        return show_my(uid)
    if text in all_texts("btn_cancel"):
        return go_menu(uid)
    if text == "/menu":
        return go_menu(uid)
    if u.get("step"):
        return on_step(uid, m)
    if u.get("conv"):
        return relay(uid, m)
    say(uid, "menu", kb=menu_kb(uid))


def handle(upd):
    if "message" in upd:
        on_message(upd["message"])
    elif "callback_query" in upd:
        on_callback(upd["callback_query"])


def main():
    api("deleteWebhook")
    ensure_admin()
    save()
    print("Tanishuv bot ishga tushdi. Admin:", S.get("admin"))
    end = time.time() + RUN_SECONDS
    while time.time() < end:
        wait = int(min(25, max(1, end - time.time())))
        ups = api("getUpdates", offset=S["offset"], timeout=wait, allowed_updates=["message", "callback_query"])
        if ups is None:
            time.sleep(3)
            continue
        for upd in ups:
            try:
                handle(upd)
            except Exception as ex:
                print("xato:", ex)
            S["offset"] = upd["update_id"] + 1
        if ups:
            save()
    save()


if __name__ == "__main__":
    main()
