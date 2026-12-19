
# -*- coding: utf-8 -*-
import streamlit as st
import pandas as pd
import numpy as np
import plotly.graph_objects as go
from datetime import datetime

st.set_page_config(
    page_title="حين تتكلم الشمعة",
    page_icon="🕯️",
    layout="wide"
)

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Cairo:wght@400;600;700;800&display=swap');

html, body, [class*="css"] {
    font-family: 'Cairo', sans-serif;
    direction: rtl;
}
.stApp {
    background: #0B132B;
    color: #FFFFFF;
}
[data-testid="stSidebar"] {
    background: #1C2541;
}
div[data-testid="stMetric"] {
    background: #1C2541;
    border: 1px solid #34446b;
    border-radius: 12px;
    padding: 12px;
}
</style>
""", unsafe_allow_html=True)

st.title("🕯️ حين تتكلم الشمعة")
st.caption("منصة التحليل الذكي ومراقبة البورصة المصرية")

menu = st.sidebar.radio(
    "القائمة الرئيسية",
    [
        "الرئيسية",
        "الشارت الاحترافي",
        "ماسح الأسهم",
        "العقل المركزي",
        "التنبيهات",
        "المفضلة",
        "مختبر الاستراتيجيات",
        "الإعدادات"
    ]
)

st.sidebar.markdown("---")
st.sidebar.caption("الإصدار التأسيسي — 0.1")

if menu == "الرئيسية":
    st.header("لوحة القيادة")
    a, b, c = st.columns(3)
    a.metric("حالة المنصة", "جاهزة للتطوير")
    b.metric("السوق", "البورصة المصرية")
    c.metric("تاريخ اليوم", datetime.now().strftime("%Y-%m-%d"))

    st.info("اختر سهمًا من الشريط الجانبي لبدء التحليل.")

elif menu == "الشارت الاحترافي":
    st.header("الشارت والتحليل الفني")

    symbol = st.text_input("رمز السهم", "COMI")
    timeframe = st.selectbox(
        "الإطار الزمني",
        ["شهري", "أسبوعي", "يومي", "4 ساعات", "ساعة", "30 دقيقة", "15 دقيقة", "5 دقائق"]
    )

    st.warning(
        "الشارت في هذه المرحلة ينتظر ربط مزود بيانات موثوق. "
        "لن نعرض أسعارًا تجريبية على أنها أسعار حقيقية."
    )

    st.write("السهم:", symbol.upper())
    st.write("الإطار الزمني:", timeframe)

elif menu == "ماسح الأسهم":
    st.header("ماسح أسهم البورصة المصرية")
    st.info("سيتم ربط قائمة أسهم EGX ومصدر الأسعار الحقيقي في المرحلة التالية.")
    search = st.text_input("ابحث عن سهم بالاسم أو الرمز")
    if search:
        st.write("بحث عن:", search)

elif menu == "العقل المركزي":
    st.header("عقل الشمعة الاستباقي")
    st.write("وحدات التحليل المستقلة:")
    modules = [
        "تحليل الشموع وسلوك المشترين والبائعين",
        "الاتجاه وبنية القمم والقيعان",
        "الزخم",
        "RSI",
        "MACD",
        "الحجم والسيولة",
        "العرض والطلب",
        "توافق الأطر الزمنية",
        "إدارة المخاطر"
    ]
    for module in modules:
        st.write("•", module)
    st.info("سيتم توصيل الوحدات بمحرك التحليل المركزي تدريجيًا.")

elif menu == "التنبيهات":
    st.header("مركز التنبيهات")
    st.write("مراقبة — إشارة قوية — اكتمال الشروط")
    st.info("التنبيهات الفعلية تحتاج بيانات سوق ومحرك متابعة يعمل باستمرار.")

elif menu == "المفضلة":
    st.header("الأسهم المفضلة")
    st.info("سيتم إضافة التخزين الدائم للأسهم المفضلة.")

elif menu == "مختبر الاستراتيجيات":
    st.header("مختبر الذكاء الاصطناعي للتداول")
    st.write("إنشاء الاستراتيجيات واختبارها وتقييم أدائها.")
    st.info("لم يتم تشغيل الاختبارات التاريخية بعد.")

elif menu == "الإعدادات":
    st.header("إعدادات المنصة")
    st.write("اللغة: العربية")
    st.write("الواجهة: داكنة")
    st.write("السوق الأساسي: البورصة المصرية")
    st.write("مصدر البيانات: يحتاج إلى إعداد وربط")
    st.caption("هذه النسخة واجهة تأسيسية وليست نظام تداول مكتملًا.")
