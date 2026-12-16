from flask import Flask, request, jsonify
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.common.action_chains import ActionChains
import time
import threading
import os
import socket
import random

app = Flask(__name__)

lock = threading.Lock()

# ================== صفحة HTML مدمجة ==================
INDEX_HTML = r"""
<!DOCTYPE html>
<html lang="ar" dir="rtl">
<head>
    <meta charset="UTF-8">
    <title>Instagram Login Checker</title>
    <style>
        * { box-sizing: border-box; }
        body {
            font-family: 'Segoe UI', Tahoma, sans-serif;
            background: #0f1419;
            color: #e7e9ea;
            display: flex;
            justify-content: center;
            align-items: center;
            min-height: 100vh;
            margin: 0;
        }
        .card {
            background: #16181c;
            padding: 32px;
            border-radius: 16px;
            width: 380px;
            box-shadow: 0 8px 32px rgba(0,0,0,0.4);
            border: 1px solid #2f3336;
        }
        h1 {
            font-size: 20px;
            margin: 0 0 24px;
            text-align: center;
            color: #1d9bf0;
        }
        label {
            display: block;
            font-size: 13px;
            margin-bottom: 6px;
            color: #8b98a5;
        }
        input {
            width: 100%;
            padding: 12px;
            margin-bottom: 16px;
            border-radius: 8px;
            border: 1px solid #2f3336;
            background: #000;
            color: #e7e9ea;
            font-size: 14px;
            outline: none;
        }
        input:focus { border-color: #1d9bf0; }
        button {
            width: 100%;
            padding: 12px;
            border: none;
            border-radius: 8px;
            background: #1d9bf0;
            color: #fff;
            font-size: 15px;
            font-weight: 600;
            cursor: pointer;
            transition: 0.2s;
        }
        button:hover { background: #1a8cd8; }
        button:disabled { background: #2f3336; cursor: not-allowed; }
        #result {
            margin-top: 20px;
            padding: 12px;
            border-radius: 8px;
            font-size: 14px;
            text-align: center;
            display: none;
        }
        #result.success { background: #00ba7c22; color: #00ba7c; border: 1px solid #00ba7c55; display: block; }
        #result.fail { background: #f4212e22; color: #f4212e; border: 1px solid #f4212e55; display: block; }
        #result.challenge { background: #ffd40022; color: #ffd400; border: 1px solid #ffd40055; display: block; }
        #result.captcha { background: #ff7a0022; color: #ff7a00; border: 1px solid #ff7a0055; display: block; }
        #result.otp { background: #a855f722; color: #a855f7; border: 1px solid #a855f755; display: block; }
        #result.error { background: #ff7a0022; color: #ff7a00; border: 1px solid #ff7a0055; display: block; }
        .spinner {
            display: inline-block;
            width: 14px; height: 14px;
            border: 2px solid #ffffff55;
            border-top-color: #fff;
            border-radius: 50%;
            animation: spin 0.7s linear infinite;
            margin-left: 8px;
            vertical-align: middle;
        }
        @keyframes spin { to { transform: rotate(360deg); } }
    </style>
</head>
<body>
    <div class="card">
        <h1>🔍 Instagram Checker</h1>

        <label for="username">اسم المستخدم / البريد / الهاتف</label>
        <input type="text" id="username" placeholder="username or email" autocomplete="off">

        <label for="password">كلمة المرور</label>
        <input type="password" id="password" placeholder="password" autocomplete="off">

        <button id="checkBtn" onclick="check()">تحقق</button>

        <div id="result"></div>
    </div>

    <script>
        async function check() {
            const username = document.getElementById('username').value.trim();
            const password = document.getElementById('password').value;
            const btn = document.getElementById('checkBtn');
            const result = document.getElementById('result');

            if (!username || !password) {
                result.className = 'error';
                result.textContent = 'أدخل اسم المستخدم وكلمة المرور';
                return;
            }

            btn.disabled = true;
            btn.innerHTML = 'جارٍ التحقق... <span class="spinner"></span>';
            result.className = '';
            result.style.display = 'none';

            try {
                const resp = await fetch('/check', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ username, password })
                });
                const data = await resp.json();

                result.className = data.status;
                result.textContent = data.message;
            } catch (e) {
                result.className = 'error';
                result.textContent = 'خطأ في الاتصال بالسيرفر';
            } finally {
                btn.disabled = false;
                btn.textContent = 'تحقق';
            }
        }

        document.getElementById('password').addEventListener('keydown', e => {
            if (e.key === 'Enter') check();
        });
    </script>
</body>
</html>
"""


# ================== دوال بشرية ==================
def human_type(element, text):
    """كتابة حرفاً حرفاً بتأخير عشوائي"""
    for ch in text:
        element.send_keys(ch)
        time.sleep(random.uniform(0.05, 0.25))


def human_click(driver, element):
    """تحريك الماوس ثم النقر"""
    actions = ActionChains(driver)
    actions.move_to_element_with_offset(
        element,
        random.randint(-5, 5),
        random.randint(-5, 5)
    ).pause(random.uniform(0.3, 0.8)).click().perform()


# ================== دالة التحقق ==================
def check_login(username, password):
    options = webdriver.ChromeOptions()
    options.add_argument("--disable-notifications")
    # المتصفح يظهر (headless مُعلّق)
    # إذا أردت إخفاءه على سيرفر بدون شاشة، أزل التعليق:
    # options.add_argument("--headless=new")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    options.add_argument("--disable-blink-features=AutomationControlled")
    options.add_argument("--disable-infobars")
    options.add_argument("--window-size=1366,768")
    options.add_argument("--lang=ar-DZ")
    options.add_experimental_option("excludeSwitches", ["enable-automation"])
    options.add_experimental_option("useAutomationExtension", False)

    driver = webdriver.Chrome(options=options)

    # إخفاء webdriver قبل تحميل أي صفحة
    driver.execute_cdp_cmd("Page.addScriptToEvaluateOnNewDocument", {
        "source": """
            Object.defineProperty(navigator, 'webdriver', {get: () => undefined});
            Object.defineProperty(navigator, 'languages', {get: () => ['ar-DZ', 'ar', 'fr', 'en']});
            Object.defineProperty(navigator, 'plugins', {get: () => [1, 2, 3, 4, 5]});
            Object.defineProperty(navigator, 'platform', {get: () => 'Win32'});
            window.chrome = {runtime: {}};
        """
    })

    try:
        driver.get("https://www.instagram.com/accounts/login/")
        time.sleep(random.uniform(2, 4))

        # حقل اسم المستخدم (name="email")
        user_input = WebDriverWait(driver, 15).until(
            EC.presence_of_element_located((By.NAME, "email"))
        )
        human_click(driver, user_input)
        human_type(user_input, username)

        # حقل كلمة المرور (name="pass")
        pass_input = WebDriverWait(driver, 15).until(
            EC.presence_of_element_located((By.NAME, "pass"))
        )
        human_click(driver, pass_input)
        human_type(pass_input, password)

        time.sleep(random.uniform(0.5, 1.5))

        # زر تسجيل الدخول
        login_btn = WebDriverWait(driver, 15).until(
            EC.element_to_be_clickable(
                (By.XPATH, "//div[@role='button'][.//span[normalize-space()='Log in']]")
            )
        )
        human_click(driver, login_btn)

        time.sleep(random.uniform(5, 8))

        url = driver.current_url
        page_text = driver.find_element(By.TAG_NAME, "body").text

        # ===== 1) اكتشاف OTP أولاً =====
        otp_keywords = [
            "Enter the code",
            "Enter confirmation code",
            "Check your email",
            "Check your phone",
            "We sent a code",
            "sent you a code",
            "security code",
            "confirmation code",
            "Verify your account",
            "Enter the 6-digit",
            "code we sent",
        ]
        otp_found = any(kw.lower() in page_text.lower() for kw in otp_keywords)

        otp_inputs = driver.find_elements(
            By.CSS_SELECTOR,
            "input[maxlength='6'], input[placeholder*='code' i], input[aria-label*='code' i], input[name*='code' i]"
        )
        if otp_inputs:
            otp_found = True

        if otp_found:
            return {"status": "otp", "message": "Instagram يطلب رمز OTP (رمز التحقق) 📩"}

        # ===== 2) اكتشاف captcha =====
        captcha_iframes = driver.find_elements(
            By.CSS_SELECTOR, "iframe[src*='recaptcha'], iframe[id*='captcha']"
        )
        if captcha_iframes:
            return {"status": "captcha", "message": "تم اكتشاف captcha، يتطلب تحققاً بصرياً ⚠️"}

        # ===== 3) اكتشاف challenge عام =====
        if "challenge" in url:
            return {"status": "challenge", "message": "تم تفعيل التحقق الأمني (challenge) ⚠️"}

        # ===== 4) نجاح =====
        if "accounts/login" not in url:
            return {"status": "success", "message": "تسجيل الدخول ناجح ✅"}

        # ===== 5) كلمة مرور خاطئة =====
        if "The login information you entered is incorrect" in page_text:
            return {"status": "fail", "message": "اسم المستخدم أو كلمة المرور خاطئة ❌"}

        # ===== 6) رسائل أخرى =====
        for msg in [
            "Sorry, your password was incorrect",
            "Your password was incorrect",
            "Please wait a few minutes",
            "We restrict certain activity",
        ]:
            if msg in page_text:
                return {"status": "fail", "message": msg}

        return {"status": "fail", "message": "فشل تسجيل الدخول (سبب غير معروف)"}

    except Exception as e:
        return {"status": "error", "message": f"خطأ: {str(e)}"}
    finally:
        driver.quit()


# ================== المسارات ==================
@app.route("/")
def index():
    return INDEX_HTML


@app.route("/check", methods=["POST"])
def check():
    data = request.get_json()
    username = (data.get("username") or "").strip()
    password = data.get("password") or ""

    if not username or not password:
        return jsonify({"status": "error", "message": "أدخل اسم المستخدم وكلمة المرور"}), 400

    with lock:
        result = check_login(username, password)

    return jsonify(result)


# ================== اختيار المنفذ ==================
def find_free_port(start=5000):
    """ابحث عن منفذ حر بدءاً من start"""
    port = start
    while port < start + 100:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            try:
                s.bind(("0.0.0.0", port))
                return port
            except OSError:
                port += 1
    raise RuntimeError("لا يوجد منفذ حر")


if __name__ == "__main__":
    env_port = os.environ.get("PORT")
    if env_port:
        port = int(env_port)
    else:
        port = find_free_port(5000)

    print(f"🚀 السيرفر يعمل على http://localhost:{port}")
    app.run(host="0.0.0.0", port=port, debug=False)