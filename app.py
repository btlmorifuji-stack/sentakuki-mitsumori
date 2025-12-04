from flask import Flask, request, render_template_string

# ==============================
# 料金テーブル
# ==============================
COURSE_PRICES = {
    "vertical": {  # 縦型
        "simple": 7700,
        "basic": 19800,
        "premium": 38500,
    },
    "drum": {      # ドラム式
        "simple": 14300,
        "basic": 29700,
        "premium": 57200,
    }
}

ADDITIONAL_FEES = {
    "has_dryer": 2200,  # 縦型のみ加算、ドラムは0円扱い
    "over_8kg": 2200,
    "hitachi": 3300,
}

OPTION_FEES = {
    "pan_clean":     {"label": "洗濯パン清掃",       "price": 2200,  "included_in_premium": True},
    "mold_coating":  {"label": "防カビコーティング", "price": 3300,  "included_in_premium": True},
    "hose_inside":   {"label": "排水ホース内部清掃", "price": 6600,  "included_in_premium": True},
    "trap_clean":    {"label": "排水溝清掃(1箇所)",   "price": 6600,  "included_in_premium": True},
    "dryer_clean":   {"label": "乾燥機清掃",         "price": 8800,  "included_in_premium": False},
    "pipe_clean":    {"label": "排水管洗浄(1箇所)",   "price": 11000, "included_in_premium": False},
    "stand_install": {"label": "カサ上げ台設置",     "price": 8800,  "included_in_premium": False},
}

MACHINE_LABELS = {"vertical": "縦型", "drum": "ドラム式"}
COURSE_LABELS = {
    "simple": "カンタン洗浄",
    "basic": "ベーシック洗浄",
    "premium": "プレミアム洗浄",
}

# ==============================
# 計算ロジック
# ==============================
def calc_base_price(machine_type: str, course: str) -> int:
    return COURSE_PRICES[machine_type][course]

def calc_additional_fees(machine_type: str, flags: dict) -> int:
    total = 0
    for key, enabled in flags.items():
        if not enabled:
            continue
        # ドラム式のときは乾燥機能付きは加算しない
        if machine_type == "drum" and key == "has_dryer":
            continue
        total += ADDITIONAL_FEES[key]
    return total

def calc_option_fees(course: str, options: list[str]) -> int:
    total = 0
    for opt in options:
        info = OPTION_FEES[opt]
        # プレミアムに含まれるオプションは0円
        if course == "premium" and info["included_in_premium"]:
            continue
        total += info["price"]
    return total

def calc_total_price(machine_type, course, additional_flags, options):
    base = calc_base_price(machine_type, course)
    add = calc_additional_fees(machine_type, additional_flags)
    opt = calc_option_fees(course, options)
    return base + add + opt

# ==============================
# Flask アプリ
# ==============================
app = Flask(__name__)

TEMPLATE = """
<!doctype html>
<html lang="ja">
<head>
  <meta charset="utf-8">
  <title>洗濯機クリーニング かんたん見積もり</title>
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <style>
    body {
      font-family: -apple-system, BlinkMacSystemFont, "Helvetica Neue", Arial,
                   "ヒラギノ角ゴ ProN W3", "メイリオ", sans-serif;
      background: #f3f4f6;
      margin: 0;
      padding: 16px;
    }
    .container {
      max-width: 480px;
      margin: 0 auto;
      background: #ffffff;
      padding: 20px 18px 24px;
      border-radius: 14px;
      box-shadow: 0 4px 12px rgba(0,0,0,0.06);
    }
    h1 {
      font-size: 20px;
      text-align: center;
      margin: 8px 0 4px;
    }
    .tagline {
      font-size: 12px;
      color: #6b7280;
      text-align: center;
    }
    .step-title {
      font-size: 14px;
      font-weight: bold;
      margin: 16px 0 8px;
    }
    .radio-row label,
    .checkbox-row label {
      display: block;
      padding: 6px 8px;
      border-radius: 999px;
      border: 1px solid #e5e7eb;
      margin-bottom: 6px;
      font-size: 14px;
    }
    button {
      width: 100%;
      padding: 12px;
      font-size: 16px;
      border: none;
      border-radius: 999px;
      background: #0ea5e9;
      color: #fff;
      font-weight: bold;
      margin-top: 10px;
    }
    .result {
      margin-top: 18px;
      padding: 12px;
      background: #ecfdf3;
      border-radius: 10px;
      font-size: 15px;
    }
    .cta {
      display: block;
      margin-top: 12px;
      text-align: center;
      text-decoration: none;
      background: #06c755; /* LINEっぽい色 */
      color: #fff;
      padding: 10px;
      border-radius: 999px;
      font-size: 15px;
      font-weight: bold;
    }
    small { color:#6b7280; font-size:11px; }
    textarea {
      width: 100%;
      box-sizing: border-box;
      margin-top: 8px;
      font-size: 12px;
      padding: 8px;
      border-radius: 8px;
      border: 1px solid #d1d5db;
      resize: vertical;
    }
  </style>
</head>
<body>
  <div class="container">
    <div class="tagline">最短30秒でおおよその料金がわかります</div>
    <h1>洗濯機クリーニング<br>かんたん見積もり</h1>

    <form method="post">
      <div class="step-title">① 洗濯機の種類</div>
      <div class="radio-row">
        <label>
          <input type="radio" name="machine_type" value="vertical"
                 {{ 'checked' if machine_type=='vertical' else '' }}>
          縦型
        </label>
        <label>
          <input type="radio" name="machine_type" value="drum"
                 {{ 'checked' if machine_type=='drum' else '' }}>
          ドラム式
        </label>
      </div>

      <div class="step-title">② コース</div>
      <div class="radio-row">
        <label>
          <input type="radio" name="course" value="simple"
                 {{ 'checked' if course=='simple' else '' }}>
          カンタン洗浄
        </label>
        <label>
          <input type="radio" name="course" value="basic"
                 {{ 'checked' if course=='basic' else '' }}>
          ベーシック洗浄
        </label>
        <label>
          <input type="radio" name="course" value="premium"
                 {{ 'checked' if course=='premium' else '' }}>
          プレミアム洗浄
        </label>
      </div>

      <div class="step-title">③ 洗濯機の条件</div>
      <div class="checkbox-row">
        <label>
          <input type="checkbox" name="has_dryer"
                 {{ 'checked' if flags.get('has_dryer') else '' }}>
          乾燥機能付き
        </label>
        <label>
          <input type="checkbox" name="over_8kg"
                 {{ 'checked' if flags.get('over_8kg') else '' }}>
          8kg以上
        </label>
        <label>
          <input type="checkbox" name="hitachi"
                 {{ 'checked' if flags.get('hitachi') else '' }}>
          日立製
        </label>
      </div>

      <div class="step-title">④ オプション（任意）</div>
      <div class="checkbox-row">
        {% for key, info in option_fees.items() %}
          <label>
            <input type="checkbox" name="options" value="{{ key }}"
                   {% if key in options %}checked{% endif %}>
            {{ info.label }}（{{ info.price }}円{% if course=='premium' and info.included_in_premium %} / プレミアムに含む{% endif %}）
          </label>
        {% endfor %}
      </div>

      <button type="submit">この条件で見積もる</button>
    </form>

    {% if total is not none %}
      <div class="result">
        <div>概算お見積もり：<strong>{{ total }} 円（税込）</strong></div>
        <small>※実際の設置状況により前後する場合があります。</small>

        <div style="margin-top:10px;">
          <p style="margin-bottom:4px;font-size:12px;color:#4b5563;">
            LINEで貼り付ける用のテキストです。長押しして「すべて選択→コピー」してください。
          </p>
          <textarea rows="8" readonly>{{ copy_text }}</textarea>
        </div>

        <!-- ★ここをあなたの公式LINEのURLに変える★ -->
        <a class="cta" href="https://line.me/R/ti/p/@347gusbp" target="_blank">
          この内容で公式LINEに相談する
        </a>
      </div>
    {% endif %}
  </div>
</body>
</html>
"""

@app.route("/", methods=["GET", "POST"])
def index():
    # 初期値
    machine_type = "vertical"
    course = "basic"
    flags = {"has_dryer": False, "over_8kg": False, "hitachi": False}
    options = []
    total = None
    copy_text = ""

    if request.method == "POST":
        machine_type = request.form.get("machine_type", "vertical")
        course = request.form.get("course", "basic")

        flags["has_dryer"] = request.form.get("has_dryer") is not None
        flags["over_8kg"] = request.form.get("over_8kg") is not None
        flags["hitachi"] = request.form.get("hitachi") is not None

        options = request.form.getlist("options")

        total = calc_total_price(
            machine_type=machine_type,
            course=course,
            additional_flags=flags,
            options=options,
        )

        if options:
            opt_label = ", ".join(OPTION_FEES[o]["label"] for o in options)
        else:
            opt_label = "なし"

        copy_lines = [
            "【洗濯機クリーニング 概算見積もり】",
            "",
            "■ 洗濯機の情報",
            f"・種類：{MACHINE_LABELS[machine_type]}",
            f"・コース：{COURSE_LABELS[course]}",
            "",
            "■ 条件",
            f"・乾燥機能付き：{'あり' if flags['has_dryer'] else 'なし'}",
            f"・8kg以上：{'はい' if flags['over_8kg'] else 'いいえ'}",
            f"・日立製：{'はい' if flags['hitachi'] else 'いいえ'}",
            "",
            f"■ オプション：{opt_label}",
            "",
            f"■ 概算金額：{total}円（税込）",
            "",
            "お得なクーポンコード: 『E215706』",
            "",
            "この内容で相談したいです。",
        ]
        copy_text = "\n".join(copy_lines)

    return render_template_string(
        TEMPLATE,
        machine_type=machine_type,
        course=course,
        flags=flags,
        options=options,
        total=total,
        option_fees=OPTION_FEES,
        copy_text=copy_text,
    )

if __name__ == "__main__":
    import os
    port = int(os.environ.get("PORT", 8000))
    app.run(host="0.0.0.0", port=port)
