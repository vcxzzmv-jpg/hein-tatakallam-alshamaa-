
# -*- coding: utf-8 -*-

# قائمة أولية قابلة للتوسيع والتحقق من رموز EGX.
# لا تمثل هذه القائمة جميع الشركات المدرجة.

EGX_STOCKS = {
    "COMI": "البنك التجاري الدولي",
    "TMGH": "مجموعة طلعت مصطفى",
    "EFID": "إيديتا للصناعات الغذائية",
    "FWRY": "فوري",
    "HRHO": "المجموعة المالية هيرميس",
    "SWDY": "السويدي إليكتريك",
    "ETEL": "المصرية للاتصالات",
    "ESRS": "حديد عز",
    "ABUK": "أبو قير للأسمدة",
    "MFPC": "مصر لإنتاج الأسمدة",
    "SKPC": "سيدي كرير للبتروكيماويات",
}


def search_stocks(query):
    query = str(query).strip().lower()

    if not query:
        return EGX_STOCKS

    return {
        symbol: name
        for symbol, name in EGX_STOCKS.items()
        if query in symbol.lower()
        or query in name.lower()
    }


def get_all_symbols():
    return list(EGX_STOCKS.keys())
