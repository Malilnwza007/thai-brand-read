import json
import pandas as pd
import streamlit as st
from google import genai
from pydantic import BaseModel

st.set_page_config(page_title="Thai Brand Reader", page_icon="🔤", layout="wide")

st.title("🔤 Thai Brand Reader")
st.caption("ถอดชื่อแบรนด์ไทยที่เขียนด้วยอักษรโรมัน กลับเป็นอักษรไทยและคำอ่านที่ถูกต้อง | จัดทำโดย สรัลชนา ฉัตรกังวาลชัย 6840239522")

MODEL = "gemini-3.5-flash-lite"
MAX_BRANDS = 30


class BrandResult(BaseModel):
    brand: str
    thai_spelling: str
    reading: str
    syllables: str
    romanization_system: str
    origin: str
    meaning: str
    note: str
    confidence: str


PROMPT = """คุณเป็นนักภาษาศาสตร์ภาษาไทยที่เชี่ยวชาญการถอดอักษรโรมันกลับเป็นอักษรไทย (reverse transliteration)
ด้านล่างคือรายชื่อแบรนด์สัญชาติไทยที่เขียนด้วยอักษรโรมัน

สำหรับแต่ละแบรนด์ ให้วิเคราะห์ดังนี้
1. thai_spelling: ตัวสะกดไทยที่น่าจะเป็นที่สุด (ถ้ามีหลายแบบ ให้คั่นด้วย " / " เรียงตามความน่าจะเป็น สูงสุด 3 แบบ)
2. reading: คำอ่านออกเสียงแบบไทย ระบุวรรณยุกต์ให้ชัดเจนถ้าจำเป็น
3. syllables: แยกพยางค์ของคำอ่าน คั่นด้วยขีด เช่น "ศรี-จัน"
4. romanization_system: ระบบการเขียนโรมันที่แบรนด์ใช้ ได้แก่ "RTGS", "ไม่เป็นทางการ" หรือ "ผสม"
5. origin: ที่มาของคำ เช่น บาลีสันสกฤต / จีน / คำไทยแท้ / อังกฤษ / คำเล่น (ถ้าไม่ทราบให้ตอบ "ไม่ทราบ")
6. meaning: ความหมายของชื่อ (ถ้าไม่ทราบให้ตอบ "ไม่ทราบ")
7. note: อธิบายสั้นๆ ว่าทำไมจึงถอดแบบนี้ เช่น ตัวสะกดโรมันที่ไม่ตรง RTGS หรือจุดที่กำกวม
8. confidence: "high", "medium" หรือ "low"

กฎสำคัญ
- ถ้าไม่แน่ใจหรือไม่รู้จักแบรนด์นี้ ให้ตอบ confidence เป็น "low" และบอกในช่อง note ห้ามแต่งที่มาหรือความหมายขึ้นเอง
- ถ้าชื่อที่ให้มาไม่ใช่แบรนด์ไทย ให้ใส่ note ว่า "ไม่น่าใช่แบรนด์ไทย" และ confidence เป็น "low"
- ห้ามใช้เครื่องหมายคำพูดคู่ภายในข้อความของแต่ละช่อง ให้ใช้เครื่องหมายคำพูดเดี่ยวแทน
- ตอบเป็น JSON array เท่านั้น ไม่มีข้อความอื่น ลำดับเท่ากับ input

รายชื่อแบรนด์:
{brands}
"""

COLUMN_NAMES = {
    "brand": "แบรนด์",
    "thai_spelling": "ตัวสะกดไทย",
    "reading": "คำอ่าน",
    "syllables": "แยกพยางค์",
    "romanization_system": "ระบบโรมัน",
    "origin": "ที่มาของคำ",
    "meaning": "ความหมาย",
    "note": "หมายเหตุ",
    "confidence": "ความมั่นใจ",
}
CONF_ORDER = {"high": 0, "medium": 1, "low": 2}


def analyze(brands):
    client = genai.Client(api_key=st.secrets["GEMINI_API_KEY"])
    prompt = PROMPT.replace("{brands}", json.dumps(brands, ensure_ascii=False))
    last_error = None
    for _ in range(3):  # ลองใหม่ได้ 3 ครั้ง ถ้า AI ตอบ JSON เพี้ยน
        try:
            resp = client.models.generate_content(
                model=MODEL,
                contents=prompt,
                config={
                    "response_mime_type": "application/json",
                    "response_schema": list[BrandResult],
                    "temperature": 0.2,
                },
            )
            text = resp.text.strip().removeprefix("```json").removesuffix("```").strip()
            return pd.DataFrame(json.loads(text))
        except json.JSONDecodeError as e:
            last_error = e
    raise last_error


with st.sidebar:
    st.header("วิธีใช้")
    st.write("1. พิมพ์ชื่อแบรนด์ (บรรทัดละ 1 แบรนด์) หรืออัปโหลดไฟล์ CSV/Excel")
    st.write("2. กดปุ่ม 'ถอดคำอ่าน'")
    st.write("3. ดูผลในตาราง เลือกเรียงลำดับได้ และดาวน์โหลดเป็น CSV")
    st.write(f"จำกัด {MAX_BRANDS} แบรนด์ต่อครั้ง")
    st.divider()
    st.caption("ตัวอย่าง: Singha, Srichand, Tao Kae Noi")

col1, col2 = st.columns(2)
with col1:
    text_input = st.text_area("พิมพ์ชื่อแบรนด์ (บรรทัดละ 1 แบรนด์)", height=200,
                              placeholder="Singha\nSrichand\nTao Kae Noi")
with col2:
    file = st.file_uploader("หรืออัปโหลดไฟล์ (คอลัมน์แรกคือชื่อแบรนด์)", type=["csv", "xlsx"])

brands = [b.strip() for b in text_input.splitlines() if b.strip()]
if file is not None:
    try:
        df_in = pd.read_csv(file) if file.name.endswith(".csv") else pd.read_excel(file)
        brands += df_in.iloc[:, 0].dropna().astype(str).str.strip().tolist()
    except Exception as e:
        st.error(f"อ่านไฟล์ไม่ได้: {e}")

brands = list(dict.fromkeys(brands))  # ตัดชื่อซ้ำ คงลำดับเดิม

if brands:
    st.info(f"พบ {len(brands)} แบรนด์")

if st.button("ถอดคำอ่าน", type="primary", disabled=not brands):
    if len(brands) > MAX_BRANDS:
        st.warning(f"ใส่ได้ไม่เกิน {MAX_BRANDS} แบรนด์ จะใช้ {MAX_BRANDS} แบรนด์แรก")
        brands = brands[:MAX_BRANDS]
    try:
        with st.spinner("กำลังวิเคราะห์..."):
            st.session_state["result"] = analyze(brands)
    except Exception as e:
        st.error(f"เกิดข้อผิดพลาด: {e}")

if "result" in st.session_state:
    df = st.session_state["result"].copy()
    st.subheader("ผลลัพธ์")

    sort_choice = st.radio(
        "เรียงลำดับ", ["ตามที่ใส่มา", "ความมั่นใจสูง → ต่ำ"], horizontal=True
    )
    if sort_choice == "ความมั่นใจสูง → ต่ำ" and "confidence" in df.columns:
        df = df.sort_values(
            "confidence", key=lambda s: s.str.lower().map(CONF_ORDER).fillna(3)
        )

    df = df.rename(columns=COLUMN_NAMES)
    st.dataframe(df, width="stretch", hide_index=True)
    st.download_button(
        "⬇️ ดาวน์โหลดผล (CSV)",
        df.to_csv(index=False).encode("utf-8-sig"),  # utf-8-sig ให้ Excel เปิดภาษาไทยไม่เพี้ยน
        file_name="thai_brand_readings.csv",
        mime="text/csv",
    )
    st.caption("⚠️ ผลจาก AI อาจคลาดเคลื่อน โดยเฉพาะแบรนด์ที่ความมั่นใจต่ำ ควรตรวจสอบกับแหล่งทางการ")